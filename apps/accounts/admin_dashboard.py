from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpRequest
from django.utils import timezone

from apps.accounts.models import User
from apps.after_sales.models import RefundRequest
from apps.commerce.models import Order
from apps.messaging.models import Conversation, Message
from apps.products.models import Product


def get_dashboard_data() -> dict[str, object]:
    now = timezone.now()
    month_start = (now.replace(day=1) - timedelta(days=155)).replace(day=1)
    monthly_rows = (
        User.objects.filter(date_joined__gte=month_start)
        .annotate(month=TruncMonth("date_joined"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    monthly = {row["month"].strftime("%Y-%m"): row["total"] for row in monthly_rows}
    order_rows = (
        Order.objects.filter(created_at__gte=month_start)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"), amount=Sum("total_amount"))
        .order_by("month")
    )
    orders_by_month = {
        row["month"].strftime("%Y-%m"): {
            "total": row["total"],
            "amount": float(row["amount"] or Decimal("0")),
        }
        for row in order_rows
    }
    labels: list[str] = []
    cursor = month_start
    for _ in range(6):
        labels.append(cursor.strftime("%Y-%m"))
        cursor = (cursor + timedelta(days=32)).replace(day=1)

    total = User.objects.count()
    active = User.objects.filter(is_active=True).count()
    product_status = dict(
        Product.objects.values_list("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )
    order_status = dict(
        Order.objects.values_list("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )
    completed_statuses = (
        Order.Status.PENDING_SHIPMENT,
        Order.Status.PENDING_RECEIPT,
        Order.Status.COMPLETED,
        Order.Status.AFTER_SALE,
        Order.Status.REFUNDED,
    )
    transaction_amount = Order.objects.filter(status__in=completed_statuses).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0")
    pending_refund_statuses = (
        RefundRequest.Status.PENDING_SELLER,
        RefundRequest.Status.SELLER_REJECTED,
        RefundRequest.Status.PLATFORM_REVIEW,
    )
    return {
        "summary": {
            "total": total,
            "active": active,
            "staff": User.objects.filter(is_staff=True).count(),
            "new_7_days": User.objects.filter(
                date_joined__gte=now - timedelta(days=7)
            ).count(),
            "products": Product.objects.count(),
            "on_sale_products": Product.objects.filter(
                status=Product.Status.ON_SALE
            ).count(),
            "orders": Order.objects.count(),
            "transaction_amount": f"{transaction_amount:.2f}",
        },
        "monthly": {
            "labels": labels,
            "values": [monthly.get(label, 0) for label in labels],
        },
        "status": {"active": active, "inactive": total - active},
        "orders_monthly": {
            "labels": labels,
            "counts": [
                orders_by_month.get(label, {"total": 0})["total"] for label in labels
            ],
            "amounts": [
                orders_by_month.get(label, {"amount": 0})["amount"] for label in labels
            ],
        },
        "product_status": {
            "labels": [label for value, label in Product.Status.choices],
            "values": [
                product_status.get(value, 0) for value, _label in Product.Status.choices
            ],
        },
        "order_status": [
            {
                "name": label,
                "value": order_status.get(value, 0),
            }
            for value, label in Order.Status.choices
        ],
        "operations": {
            "pending_products": Product.objects.filter(
                status=Product.Status.PENDING
            ).count(),
            "pending_orders": Order.objects.filter(
                status__in=(
                    Order.Status.PENDING_PAYMENT,
                    Order.Status.PENDING_SHIPMENT,
                    Order.Status.PENDING_RECEIPT,
                )
            ).count(),
            "pending_refunds": RefundRequest.objects.filter(
                status__in=pending_refund_statuses
            ).count(),
            "active_conversations": Conversation.objects.filter(
                status=Conversation.Status.ACTIVE
            ).count(),
            "messages_7_days": Message.objects.filter(
                created_at__gte=now - timedelta(days=7)
            ).count(),
        },
    }


def dashboard_callback(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    context["dashboard"] = get_dashboard_data()
    return context
