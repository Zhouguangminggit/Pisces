from collections import Counter
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import CreditEntry, UserTradeStat
from apps.accounts.services import adjust_credit
from apps.commerce.models import (
    CheckoutBatch,
    Order,
    OrderStatusLog,
    Payment,
)
from apps.commerce.providers import get_payment_provider
from apps.notifications_center.services import send_notification
from apps.platform_settings.models import PlatformSetting

from .models import (
    AfterSaleLog,
    Appeal,
    RefundEvidence,
    RefundRequest,
    RefundTransaction,
)


def _after_sale_log(
    refund: RefundRequest,
    *,
    previous: str,
    action: str,
    note: str,
    actor,
) -> None:
    AfterSaleLog.objects.create(
        refund_request=refund,
        from_status=previous,
        to_status=refund.status,
        action=action,
        note=note,
        actor=actor,
    )


def _order_transition(order: Order, *, status: str, reason: str, actor) -> None:
    previous = order.status
    order.status = status
    order.save(update_fields=("status", "updated_at"))
    OrderStatusLog.objects.create(
        order=order,
        from_status=previous,
        to_status=status,
        reason=reason,
        actor=actor,
    )


def _notify(refund: RefundRequest, *, actor, recipient, title: str) -> None:
    send_notification(
        actor=actor,
        recipients=recipient,
        title=title,
        target_path=f"/after-sales/{refund.number}/",
        action_object=refund,
    )


def _eligible_deadline(order: Order):
    setting = PlatformSetting.objects.filter(pk=1).first()
    days = setting.after_sale_days if setting else 7
    started_at = order.completed_at or order.paid_at
    return started_at + timedelta(days=days) if started_at else None


@transaction.atomic
def apply_refund(*, order: Order, buyer, reason: str, evidence_files) -> RefundRequest:
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .get(pk=order.pk)
    )
    if buyer.pk != order.buyer_id:
        raise ValidationError("只有订单买家可以申请退款。")
    if order.status not in {
        Order.Status.PENDING_SHIPMENT,
        Order.Status.PENDING_RECEIPT,
        Order.Status.COMPLETED,
    }:
        raise ValidationError("当前订单状态不能申请退款。")
    if hasattr(order, "refund_request"):
        raise ValidationError("该订单已存在售后申请。")
    deadline = _eligible_deadline(order)
    if deadline is None or timezone.now() > deadline:
        raise ValidationError("订单已超过售后申请期限。")
    files = list(evidence_files)
    if not 1 <= len(files) <= 5:
        raise ValidationError("请上传 1 至 5 个证据文件。")

    refund = RefundRequest.objects.create(
        order=order,
        buyer=order.buyer,
        seller=order.seller,
        previous_order_status=order.status,
        reason=reason.strip(),
        refund_amount=order.total_amount,
    )
    for evidence_file in files:
        RefundEvidence.objects.create(refund_request=refund, file=evidence_file)
    _order_transition(
        order, status=Order.Status.AFTER_SALE, reason="买家申请仅退款", actor=buyer
    )
    _after_sale_log(
        refund,
        previous="",
        action="买家申请退款",
        note=refund.reason,
        actor=buyer,
    )
    _notify(refund, actor=buyer, recipient=order.seller, title="收到新的仅退款申请")
    return refund


def _reverse_completed_statistics(refund: RefundRequest) -> None:
    order = refund.order
    if not order.stats_applied or refund.stats_reversed:
        return
    item_count = order.items.count()
    buyer_stat = UserTradeStat.objects.select_for_update().get(user=order.buyer)
    seller_stat = UserTradeStat.objects.select_for_update().get(user=order.seller)
    buyer_stat.bought_count = max(0, buyer_stat.bought_count - item_count)
    buyer_stat.bought_amount = max(
        Decimal("0"), buyer_stat.bought_amount - order.product_amount
    )
    buyer_stat.save(update_fields=("bought_count", "bought_amount", "updated_at"))
    seller_stat.sold_count = max(0, seller_stat.sold_count - item_count)
    seller_stat.sold_amount = max(
        Decimal("0"), seller_stat.sold_amount - order.product_amount
    )
    seller_stat.save(update_fields=("sold_count", "sold_amount", "updated_at"))
    refund.stats_reversed = True


@transaction.atomic
def execute_refund(
    *, refund: RefundRequest, actor, decision_note: str
) -> RefundRequest:
    refund = (
        RefundRequest.objects.select_for_update()
        .select_related("order__batch__payment", "buyer", "seller")
        .get(pk=refund.pk)
    )
    if refund.status == RefundRequest.Status.REFUNDED:
        return refund
    if refund.status not in {
        RefundRequest.Status.PENDING_SELLER,
        RefundRequest.Status.PLATFORM_REVIEW,
        RefundRequest.Status.APPROVED,
    }:
        raise ValidationError("当前售后状态不能执行退款。")
    payment = Payment.objects.select_for_update().get(batch=refund.order.batch)
    existing = RefundTransaction.objects.filter(refund_request=refund).first()
    if existing:
        if existing.status == RefundTransaction.Status.SUCCEEDED:
            refund.refresh_from_db()
            return refund
        raise ValidationError("退款流水已存在异常，请由平台核查。")
    provider_refund_id = get_payment_provider(payment.provider).refund(
        transaction_id=payment.provider_transaction_id or "",
        amount=refund.refund_amount,
        idempotency_key=refund.number,
    )
    RefundTransaction.objects.create(
        refund_request=refund,
        payment=payment,
        amount=refund.refund_amount,
        provider_refund_id=provider_refund_id,
        status=RefundTransaction.Status.SUCCEEDED,
    )
    payment.refunded_amount += refund.refund_amount
    payment.refunded_at = timezone.now()
    payment.status = (
        Payment.Status.REFUNDED
        if payment.refunded_amount >= payment.amount
        else Payment.Status.PARTIALLY_REFUNDED
    )
    payment.save(update_fields=("refunded_amount", "refunded_at", "status"))

    order = refund.order
    _reverse_completed_statistics(refund)
    _order_transition(
        order, status=Order.Status.REFUNDED, reason="仅退款处理完成", actor=actor
    )
    if not order.batch.orders.exclude(status=Order.Status.REFUNDED).exists():
        order.batch.status = CheckoutBatch.Status.REFUNDED
        order.batch.save(update_fields=("status",))
    previous = refund.status
    refund.status = RefundRequest.Status.REFUNDED
    refund.completed_at = timezone.now()
    refund.save(update_fields=("status", "completed_at", "stats_reversed"))
    _after_sale_log(
        refund,
        previous=previous,
        action="执行原路退款",
        note=decision_note,
        actor=actor,
    )
    _notify(refund, actor=actor, recipient=refund.buyer, title="仅退款已完成")
    return refund


@transaction.atomic
def seller_decide(
    *, refund: RefundRequest, seller, approve: bool, response: str
) -> RefundRequest:
    refund = (
        RefundRequest.objects.select_for_update()
        .select_related("order", "buyer", "seller")
        .get(pk=refund.pk)
    )
    if seller.pk != refund.seller_id:
        raise ValidationError("只有订单卖家可以处理该申请。")
    if refund.status != RefundRequest.Status.PENDING_SELLER:
        raise ValidationError("该申请已处理。")
    refund.seller_response = response.strip()
    refund.seller_processed_at = timezone.now()
    if approve:
        refund.status = RefundRequest.Status.APPROVED
        refund.save(update_fields=("status", "seller_response", "seller_processed_at"))
        _after_sale_log(
            refund,
            previous=RefundRequest.Status.PENDING_SELLER,
            action="卖家同意退款",
            note=refund.seller_response,
            actor=seller,
        )
        return execute_refund(
            refund=refund, actor=seller, decision_note=refund.seller_response
        )
    refund.status = RefundRequest.Status.SELLER_REJECTED
    refund.save(update_fields=("status", "seller_response", "seller_processed_at"))
    _order_transition(
        refund.order,
        status=refund.previous_order_status,
        reason="卖家拒绝仅退款，恢复订单状态",
        actor=seller,
    )
    _after_sale_log(
        refund,
        previous=RefundRequest.Status.PENDING_SELLER,
        action="卖家拒绝退款",
        note=refund.seller_response,
        actor=seller,
    )
    _notify(refund, actor=seller, recipient=refund.buyer, title="卖家已拒绝仅退款")
    return refund


@transaction.atomic
def appeal_refund(*, refund: RefundRequest, buyer, reason: str) -> RefundRequest:
    refund = (
        RefundRequest.objects.select_for_update()
        .select_related("order", "buyer", "seller")
        .get(pk=refund.pk)
    )
    if buyer.pk != refund.buyer_id:
        raise ValidationError("只有申请人可以发起平台介入。")
    if refund.status != RefundRequest.Status.SELLER_REJECTED:
        raise ValidationError("当前售后状态不能申请平台介入。")
    Appeal.objects.create(refund_request=refund, applicant=buyer, reason=reason.strip())
    previous = refund.status
    refund.status = RefundRequest.Status.PLATFORM_REVIEW
    refund.save(update_fields=("status",))
    _order_transition(
        refund.order,
        status=Order.Status.AFTER_SALE,
        reason="买家申请平台介入",
        actor=buyer,
    )
    _after_sale_log(
        refund,
        previous=previous,
        action="申请平台介入",
        note=reason.strip(),
        actor=buyer,
    )
    _notify(refund, actor=buyer, recipient=refund.seller, title="买家已申请平台介入")
    return refund


@transaction.atomic
def platform_decide(
    *, refund: RefundRequest, operator, approve: bool, reason: str
) -> RefundRequest:
    refund = (
        RefundRequest.objects.select_for_update()
        .select_related("order", "buyer", "seller")
        .get(pk=refund.pk)
    )
    if not operator.has_perm("after_sales.change_refundrequest"):
        raise ValidationError("无权执行平台售后裁决。")
    if refund.status != RefundRequest.Status.PLATFORM_REVIEW:
        raise ValidationError("只有平台介入中的申请可以裁决。")
    refund.platform_decision = reason.strip()
    refund.platform_processed_at = timezone.now()
    if approve:
        refund.status = RefundRequest.Status.APPROVED
        refund.save(
            update_fields=("status", "platform_decision", "platform_processed_at")
        )
        _after_sale_log(
            refund,
            previous=RefundRequest.Status.PLATFORM_REVIEW,
            action="平台同意退款",
            note=reason.strip(),
            actor=operator,
        )
        adjust_credit(
            user=refund.seller,
            delta=-2,
            source=CreditEntry.Source.DISPUTE,
            reason="平台介入判定卖家承担退款责任",
            created_by=operator,
            reference=refund.number,
        )
        return execute_refund(refund=refund, actor=operator, decision_note=reason)
    refund.status = RefundRequest.Status.CLOSED
    refund.completed_at = timezone.now()
    refund.save(
        update_fields=(
            "status",
            "platform_decision",
            "platform_processed_at",
            "completed_at",
        )
    )
    _order_transition(
        refund.order,
        status=refund.previous_order_status,
        reason="平台驳回退款申请，恢复订单状态",
        actor=operator,
    )
    _after_sale_log(
        refund,
        previous=RefundRequest.Status.PLATFORM_REVIEW,
        action="平台驳回退款",
        note=reason.strip(),
        actor=operator,
    )
    adjust_credit(
        user=refund.buyer,
        delta=-1,
        source=CreditEntry.Source.DISPUTE,
        reason="平台介入驳回无充分依据的退款申诉",
        created_by=operator,
        reference=refund.number,
    )
    _notify(refund, actor=operator, recipient=refund.buyer, title="平台已驳回退款申请")
    return refund


def refund_statistics() -> dict:
    total = RefundRequest.objects.count()
    refunded = RefundRequest.objects.filter(
        status=RefundRequest.Status.REFUNDED
    ).count()
    reasons = Counter(
        RefundRequest.objects.values_list("reason", flat=True).iterator()
    ).most_common(10)
    pending = RefundRequest.objects.filter(
        status__in=(
            RefundRequest.Status.PENDING_SELLER,
            RefundRequest.Status.PLATFORM_REVIEW,
        )
    ).count()
    return {
        "total": total,
        "refunded": refunded,
        "refund_rate": round(refunded * 100 / total, 2) if total else 0,
        "pending": pending,
        "reason_distribution": reasons,
    }
