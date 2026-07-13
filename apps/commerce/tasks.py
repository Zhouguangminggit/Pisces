from celery import shared_task
from django.utils import timezone
from loguru import logger

from .models import CheckoutBatch, Order
from .services import cancel_checkout, complete_order


@shared_task
def cancel_expired_checkouts() -> int:
    batch_ids = list(
        CheckoutBatch.objects.filter(
            status=CheckoutBatch.Status.PENDING,
            expires_at__lte=timezone.now(),
        ).values_list("pk", flat=True)[:500]
    )
    cancelled = 0
    for batch_id in batch_ids:
        batch = CheckoutBatch.objects.filter(pk=batch_id).first()
        if batch and cancel_checkout(batch=batch, expired=True).status == (
            CheckoutBatch.Status.EXPIRED
        ):
            cancelled += 1
    logger.info("超时结算批次处理完成 cancelled={}", cancelled)
    return cancelled


@shared_task
def auto_receive_orders() -> int:
    order_ids = list(
        Order.objects.filter(
            status=Order.Status.PENDING_RECEIPT,
            auto_receive_at__lte=timezone.now(),
        ).values_list("pk", flat=True)[:500]
    )
    completed = 0
    for order_id in order_ids:
        order = Order.objects.filter(pk=order_id).first()
        if (
            order
            and complete_order(order=order, automatic=True).status
            == Order.Status.COMPLETED
        ):
            completed += 1
    logger.info("自动确认收货处理完成 completed={}", completed)
    return completed
