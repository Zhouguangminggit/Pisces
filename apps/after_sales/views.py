from typing import Any, cast

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.commerce.models import Order

from .forms import AppealForm, RefundApplicationForm, SellerDecisionForm
from .models import RefundRequest
from .services import appeal_refund, apply_refund, seller_decide


@login_required
def refund_list(request: HttpRequest) -> HttpResponse:
    mode = request.GET.get("mode", "applied")
    user = cast(Any, request.user)
    refunds = (
        RefundRequest.objects.filter(seller=user)
        if mode == "received"
        else RefundRequest.objects.filter(buyer=user)
    )
    refunds = refunds.select_related("order", "buyer", "seller").prefetch_related(
        "order__items"
    )
    return render(
        request,
        "after_sales/refund_list.html",
        {"refunds": refunds, "mode": mode},
    )


@login_required
def refund_apply(request: HttpRequest, order_number: str) -> HttpResponse:
    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        number=order_number,
        buyer=request.user,
    )
    form = RefundApplicationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            refund = apply_refund(
                order=order,
                buyer=cast(Any, request.user),
                reason=form.cleaned_data["reason"],
                evidence_files=form.cleaned_data["evidence"],
            )
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, "仅退款申请已提交，等待卖家处理。")
            return redirect("after_sales:refund_detail", number=refund.number)
    return render(
        request,
        "after_sales/refund_apply.html",
        {"order": order, "form": form},
    )


@login_required
def refund_detail(request: HttpRequest, number: str) -> HttpResponse:
    refund = get_object_or_404(
        RefundRequest.objects.select_related(
            "order", "buyer", "seller"
        ).prefetch_related("order__items", "evidence", "logs"),
        number=number,
    )
    if (
        request.user.pk not in {refund.buyer_id, refund.seller_id}
        and not request.user.is_staff
    ):
        raise Http404
    return render(
        request,
        "after_sales/refund_detail.html",
        {
            "refund": refund,
            "seller_form": SellerDecisionForm(),
            "appeal_form": AppealForm(),
        },
    )


@require_POST
@login_required
def seller_decision(request: HttpRequest, number: str) -> HttpResponse:
    refund = get_object_or_404(RefundRequest, number=number, seller=request.user)
    form = SellerDecisionForm(request.POST)
    if form.is_valid():
        try:
            seller_decide(
                refund=refund,
                seller=cast(Any, request.user),
                approve=form.cleaned_data["decision"]
                == SellerDecisionForm.Decision.APPROVE,
                response=form.cleaned_data["response"],
            )
            messages.success(request, "售后处理结果已提交。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    else:
        messages.error(request, "请完整填写处理结果和说明。")
    return redirect("after_sales:refund_detail", number=number)


@require_POST
@login_required
def refund_appeal(request: HttpRequest, number: str) -> HttpResponse:
    refund = get_object_or_404(RefundRequest, number=number, buyer=request.user)
    form = AppealForm(request.POST)
    if form.is_valid():
        try:
            appeal_refund(
                refund=refund,
                buyer=cast(Any, request.user),
                reason=form.cleaned_data["reason"],
            )
            messages.success(request, "平台介入申请已提交。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    else:
        messages.error(request, "请填写平台介入说明。")
    return redirect("after_sales:refund_detail", number=number)
