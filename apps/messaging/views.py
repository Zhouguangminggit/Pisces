from typing import Any, cast

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from apps.commerce.models import Order
from apps.products.models import Product

from .forms import MessageForm, ReportForm
from .models import Conversation, Message, UserBlock
from .services import (
    can_access_conversation,
    conversation_unread_count,
    mark_conversation_read,
    send_message,
    start_order_conversation,
    start_product_conversation,
    submit_report,
    toggle_block,
    user_unread_count,
)


def _conversation_for_user(number: str, user) -> Conversation:
    conversation = get_object_or_404(
        Conversation.objects.select_related(
            "product", "order", "order__buyer", "order__seller"
        ).prefetch_related("members__user"),
        number=number,
    )
    if not can_access_conversation(conversation=conversation, user=user):
        raise Http404
    return conversation


@login_required
def conversation_list(request: HttpRequest) -> HttpResponse:
    user = cast(Any, request.user)
    conversations = (
        Conversation.objects.filter(members__user=user)
        .select_related("product", "order")
        .prefetch_related("members__user", "messages")
        .distinct()
    )
    items = []
    for conversation in conversations:
        other = next(
            (
                member.user
                for member in conversation.members.all()
                if member.user_id != user.pk
            ),
            None,
        )
        items.append(
            {
                "conversation": conversation,
                "other": other,
                "latest": conversation.messages.all().last(),
                "unread": conversation_unread_count(
                    conversation=conversation, user=user
                ),
            }
        )
    return render(
        request,
        "messaging/conversation_list.html",
        {"items": items, "private_unread_count": user_unread_count(user)},
    )


@require_POST
@login_required
def start_product(request: HttpRequest, product_id: int) -> HttpResponse:
    product = get_object_or_404(Product.objects.select_related("seller"), pk=product_id)
    try:
        conversation = start_product_conversation(
            product=product, initiator=cast(Any, request.user)
        )
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
        return redirect("products:product_detail", pk=product.pk)
    return redirect("messaging:conversation_detail", number=conversation.number)


@require_POST
@login_required
def start_order(request: HttpRequest, order_number: str) -> HttpResponse:
    order = get_object_or_404(
        Order.objects.select_related("buyer", "seller"), number=order_number
    )
    try:
        conversation = start_order_conversation(
            order=order, initiator=cast(Any, request.user)
        )
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
        return redirect("commerce:order_detail", number=order.number)
    return redirect("messaging:conversation_detail", number=conversation.number)


@login_required
def conversation_detail(request: HttpRequest, number: str) -> HttpResponse:
    user = cast(Any, request.user)
    conversation = _conversation_for_user(number, user)
    is_member = conversation.members.filter(user=user).exists()
    other = (
        conversation.members.select_related("user").exclude(user=user).first()
        if is_member
        else None
    )
    blocked = bool(
        other and UserBlock.objects.filter(blocker=user, blocked=other.user).exists()
    )
    message_items = conversation.messages.select_related("sender").order_by(
        "created_at", "id"
    )
    if is_member:
        latest = message_items.last()
        mark_conversation_read(
            conversation=conversation,
            user=user,
            through_message_id=latest.pk if latest else None,
        )
    return render(
        request,
        "messaging/conversation_detail.html",
        {
            "conversation": conversation,
            "message_items": message_items,
            "message_form": MessageForm(),
            "report_form": ReportForm(),
            "other": other.user if other else None,
            "blocked": blocked,
            "is_member": is_member,
        },
    )


@require_POST
@login_required
def message_send(request: HttpRequest, number: str) -> HttpResponse:
    conversation = _conversation_for_user(number, request.user)
    form = MessageForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            send_message(
                conversation=conversation,
                sender=cast(Any, request.user),
                text=form.cleaned_data["text"],
                image=form.cleaned_data["image"],
            )
            messages.success(request, "消息已发送。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    else:
        error_text = "; ".join(str(item) for item in form.non_field_errors())
        messages.error(request, error_text or "消息格式无效。")
    return redirect("messaging:conversation_detail", number=number)


@require_GET
@login_required
def message_poll(request: HttpRequest, number: str) -> JsonResponse:
    conversation = _conversation_for_user(number, request.user)
    try:
        after_id = max(0, int(request.GET.get("after", "0")))
    except ValueError:
        return JsonResponse({"error": "after 参数无效。"}, status=400)
    message_items = conversation.messages.select_related("sender").filter(
        pk__gt=after_id
    )[:100]
    return JsonResponse(
        {
            "messages": [
                {
                    "id": item.pk,
                    "sender_id": item.sender_id,
                    "sender": item.sender.display_name,
                    "kind": item.kind,
                    "text": item.text,
                    "image_url": item.image.url if item.image else "",
                    "created_at": item.created_at.isoformat(),
                }
                for item in message_items
            ]
        }
    )


@require_POST
@login_required
def conversation_read(request: HttpRequest, number: str) -> JsonResponse:
    conversation = _conversation_for_user(number, request.user)
    try:
        through_id = int(request.POST.get("through", "0")) or None
        mark_conversation_read(
            conversation=conversation,
            user=cast(Any, request.user),
            through_message_id=through_id,
        )
    except (ValueError, ValidationError):
        return JsonResponse({"error": "已读参数无效。"}, status=400)
    return JsonResponse({"ok": True})


@require_POST
@login_required
def conversation_block(request: HttpRequest, number: str) -> HttpResponse:
    user = cast(Any, request.user)
    conversation = _conversation_for_user(number, user)
    member = conversation.members.select_related("user").exclude(user=user).first()
    if member is None:
        raise Http404
    try:
        enabled = toggle_block(blocker=user, blocked=member.user)
        messages.success(request, "已拉黑该用户。" if enabled else "已解除拉黑。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("messaging:conversation_detail", number=number)


@require_POST
@login_required
def conversation_report(request: HttpRequest, number: str) -> HttpResponse:
    conversation = _conversation_for_user(number, request.user)
    form = ReportForm(request.POST)
    if form.is_valid():
        message = None
        if form.cleaned_data["message_id"]:
            message = get_object_or_404(
                Message,
                pk=form.cleaned_data["message_id"],
                conversation=conversation,
            )
        try:
            submit_report(
                conversation=conversation,
                reporter=cast(Any, request.user),
                reason=form.cleaned_data["reason"],
                details=form.cleaned_data["details"],
                message=message,
            )
            messages.success(request, "举报已提交，平台会核查相关记录。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    else:
        messages.error(request, "请完整填写举报原因和说明。")
    return redirect("messaging:conversation_detail", number=number)
