from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max, Q
from django.utils import timezone

from apps.accounts.models import CreditEntry, User
from apps.accounts.services import adjust_credit
from apps.notifications_center.services import send_notification
from apps.products.models import Product
from apps.products.services import take_product_off_shelf

from .models import (
    Conversation,
    ConversationMember,
    Message,
    ReadCursor,
    Report,
    UserBlock,
)


def _require_active_user(user) -> None:
    if not user.is_authenticated:
        raise ValidationError("请先登录。")
    if not user.is_active or user.account_status != User.AccountStatus.NORMAL:
        raise ValidationError("当前账号状态不能使用私信功能。")


def _pair(first_id: int, second_id: int) -> tuple[int, int]:
    if first_id < second_id:
        return first_id, second_id
    return second_id, first_id


def _blocked(first, second) -> bool:
    return UserBlock.objects.filter(
        Q(blocker=first, blocked=second) | Q(blocker=second, blocked=first)
    ).exists()


def _create_conversation(
    *,
    context_key: str,
    creator,
    recipient,
    product=None,
    order=None,
) -> Conversation:
    _require_active_user(creator)
    _require_active_user(recipient)
    if creator.pk == recipient.pk:
        raise ValidationError("不能向自己发起会话。")
    if _blocked(creator, recipient):
        raise ValidationError("双方存在拉黑关系，不能发起会话。")
    try:
        with transaction.atomic():
            conversation = Conversation.objects.create(
                context_key=context_key,
                created_by=creator,
                product=product,
                order=order,
            )
            memberships = [
                ConversationMember(conversation=conversation, user=creator),
                ConversationMember(conversation=conversation, user=recipient),
            ]
            ConversationMember.objects.bulk_create(memberships)
            for member in ConversationMember.objects.filter(conversation=conversation):
                ReadCursor.objects.create(member=member)
    except IntegrityError:
        conversation = Conversation.objects.get(context_key=context_key)
        if not conversation.members.filter(user=creator).exists():
            raise ValidationError("无权访问该会话。") from None
    return conversation


def start_product_conversation(*, product: Product, initiator) -> Conversation:
    low, high = _pair(initiator.pk, product.seller_id)
    return _create_conversation(
        context_key=f"product:{product.pk}:{low}:{high}",
        creator=initiator,
        recipient=product.seller,
        product=product,
    )


def start_order_conversation(*, order, initiator) -> Conversation:
    if initiator.pk not in {order.buyer_id, order.seller_id}:
        raise ValidationError("只有订单买卖双方可以发起订单会话。")
    recipient = order.seller if initiator.pk == order.buyer_id else order.buyer
    low, high = _pair(initiator.pk, recipient.pk)
    return _create_conversation(
        context_key=f"order:{order.pk}:{low}:{high}",
        creator=initiator,
        recipient=recipient,
        order=order,
    )


def can_access_conversation(*, conversation: Conversation, user) -> bool:
    if conversation.members.filter(user=user).exists():
        return True
    return bool(
        user.is_staff
        and user.has_perm("after_sales.view_refundrequest")
        and conversation.order_id
        and hasattr(conversation.order, "refund_request")
    )


@transaction.atomic
def send_message(
    *, conversation: Conversation, sender, text: str = "", image=None
) -> Message:
    _require_active_user(sender)
    conversation = Conversation.objects.select_for_update().get(pk=conversation.pk)
    if conversation.status != Conversation.Status.ACTIVE:
        raise ValidationError("该会话已结束。")
    if not conversation.members.filter(user=sender).exists():
        raise ValidationError("你不是该会话成员。")
    recipient_member = (
        conversation.members.select_related("user").exclude(user=sender).first()
    )
    if recipient_member is None:
        raise ValidationError("会话成员异常。")
    _require_active_user(recipient_member.user)
    if _blocked(sender, recipient_member.user):
        raise ValidationError("双方存在拉黑关系，不能发送消息。")
    text = text.strip()
    if bool(text) == bool(image):
        raise ValidationError("文字和图片必须且只能发送一种。")
    message = Message.objects.create(
        conversation=conversation,
        sender=sender,
        kind=Message.Kind.IMAGE if image else Message.Kind.TEXT,
        text=text,
        image=image,
    )
    conversation.last_message_at = message.created_at
    conversation.save(update_fields=("last_message_at", "updated_at"))
    return message


@transaction.atomic
def mark_conversation_read(
    *, conversation: Conversation, user, through_message_id: int | None = None
) -> ReadCursor:
    member = ConversationMember.objects.select_for_update().get(
        conversation=conversation, user=user
    )
    message_items = Message.objects.filter(conversation=conversation)
    if through_message_id is not None:
        message_items = message_items.filter(pk__lte=through_message_id)
    latest = message_items.order_by("-pk").first()
    cursor, _ = ReadCursor.objects.select_for_update().get_or_create(member=member)
    if latest and (
        cursor.last_read_message_id is None or latest.pk > cursor.last_read_message_id
    ):
        cursor.last_read_message = latest
        cursor.save(update_fields=("last_read_message", "updated_at"))
    return cursor


def conversation_unread_count(*, conversation: Conversation, user) -> int:
    member = (
        conversation.members.filter(user=user).select_related("read_cursor").first()
    )
    if member is None:
        return 0
    try:
        cursor_id = member.read_cursor.last_read_message_id or 0
    except ReadCursor.DoesNotExist:
        cursor_id = 0
    return conversation.messages.exclude(sender=user).filter(pk__gt=cursor_id).count()


def user_unread_count(user) -> int:
    if not user.is_authenticated:
        return 0
    memberships = ConversationMember.objects.filter(user=user).annotate(
        latest_other=Max(
            "conversation__messages__id",
            filter=~Q(conversation__messages__sender=user),
        )
    )
    count = 0
    for membership in memberships.select_related("read_cursor"):
        try:
            cursor_id = membership.read_cursor.last_read_message_id or 0
        except ReadCursor.DoesNotExist:
            cursor_id = 0
        if membership.latest_other and membership.latest_other > cursor_id:
            count += (
                membership.conversation.messages.exclude(sender=user)
                .filter(pk__gt=cursor_id)
                .count()
            )
    return count


@transaction.atomic
def toggle_block(*, blocker, blocked) -> bool:
    _require_active_user(blocker)
    if blocker.pk == blocked.pk:
        raise ValidationError("不能拉黑自己。")
    record = UserBlock.objects.filter(blocker=blocker, blocked=blocked).first()
    if record:
        record.delete()
        return False
    UserBlock.objects.create(blocker=blocker, blocked=blocked)
    return True


@transaction.atomic
def submit_report(
    *,
    conversation: Conversation,
    reporter,
    reason: str,
    details: str,
    message: Message | None = None,
) -> Report:
    _require_active_user(reporter)
    if not conversation.members.filter(user=reporter).exists():
        raise ValidationError("你不是该会话成员。")
    reported_member = (
        conversation.members.select_related("user").exclude(user=reporter).first()
    )
    if reported_member is None:
        raise ValidationError("找不到被举报用户。")
    if message and (
        message.conversation_id != conversation.pk
        or message.sender_id != reported_member.user_id
    ):
        raise ValidationError("关联消息不属于被举报用户。")
    if Report.objects.filter(
        conversation=conversation,
        reporter=reporter,
        status=Report.Status.PENDING,
    ).exists():
        raise ValidationError("该会话已有待处理举报。")
    report = Report.objects.create(
        reporter=reporter,
        reported_user=reported_member.user,
        conversation=conversation,
        message=message,
        product=conversation.product,
        reason=reason,
        details=details.strip(),
    )
    send_notification(
        actor=reporter,
        recipients=reporter,
        title="举报已提交",
        body="平台将核查关联会话与商品信息。",
        target_path=f"/messages/conversations/{conversation.number}/",
        action_object=report,
    )
    return report


@transaction.atomic
def handle_report(
    *,
    report: Report,
    operator,
    upheld: bool,
    resolution: str,
    take_down_product: bool = False,
    credit_penalty: int = 0,
) -> Report:
    if not operator.has_perm("messaging.change_report"):
        raise ValidationError("无权处理举报。")
    report = (
        Report.objects.select_for_update()
        .select_related("reporter", "reported_user", "product")
        .get(pk=report.pk)
    )
    if report.status != Report.Status.PENDING:
        raise ValidationError("该举报已处理。")
    if not resolution.strip():
        raise ValidationError("必须填写处理说明。")
    if not upheld and (take_down_product or credit_penalty):
        raise ValidationError("举报驳回时不能执行处罚。")
    if upheld and take_down_product:
        if report.product is None:
            raise ValidationError("举报未关联商品。")
        if report.product.status == Product.Status.ON_SALE:
            take_product_off_shelf(
                product=report.product,
                reviewer=operator,
                reason=f"举报成立：{resolution.strip()}",
                violation=True,
            )
    if upheld and credit_penalty:
        adjust_credit(
            user=report.reported_user,
            delta=-credit_penalty,
            source=CreditEntry.Source.VIOLATION,
            reason=f"会话举报成立：{resolution.strip()}",
            reference=f"report:{report.pk}",
            created_by=operator,
        )
    report.status = Report.Status.UPHELD if upheld else Report.Status.DISMISSED
    report.resolution = resolution.strip()
    report.handled_by = operator
    report.handled_at = timezone.now()
    report.save(update_fields=("status", "resolution", "handled_by", "handled_at"))
    send_notification(
        actor=operator,
        recipients=(report.reporter, report.reported_user),
        title="会话举报处理完成",
        body=report.resolution,
        level="warning" if upheld else "info",
        target_path=f"/messages/conversations/{report.conversation.number}/",
        action_object=report,
    )
    return report
