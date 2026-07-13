from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.utils import timezone

from apps.catalog.models import Category
from apps.platform_settings.models import RecommendationSlot

from .models import Product


def product_cards(queryset=None):
    queryset = queryset if queryset is not None else Product.objects.all()
    return queryset.select_related(
        "seller", "category", "defect_level", "region"
    ).prefetch_related("images")


def marketplace_metrics() -> dict[str, Any]:
    from apps.commerce.models import Order, OrderItem

    completed_statuses = (
        Order.Status.PENDING_SHIPMENT,
        Order.Status.PENDING_RECEIPT,
        Order.Status.COMPLETED,
        Order.Status.AFTER_SALE,
        Order.Status.REFUNDED,
    )
    completed_orders = Order.objects.filter(status__in=completed_statuses)
    savings = OrderItem.objects.filter(order__status__in=completed_statuses).aggregate(
        total=Sum(
            ExpressionWrapper(
                F("original_price") - F("price"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
    )["total"] or Decimal("0")
    return {
        "completed_trade_count": completed_orders.count(),
        "saved_amount": savings,
        "on_sale_count": Product.objects.filter(status=Product.Status.ON_SALE).count(),
    }


def _personalized_products(user, limit: int) -> list[Product]:
    category_ids: list[int] = []
    if user and user.is_authenticated:
        viewed = user.product_views.order_by("-last_viewed_at").values_list(
            "product__category_id", flat=True
        )[:20]
        favorites = user.product_favorites.order_by("-created_at").values_list(
            "product__category_id", flat=True
        )[:20]
        category_ids = list(dict.fromkeys([*viewed, *favorites]))
    base = product_cards(Product.objects.filter(status=Product.Status.ON_SALE))
    selected = list(
        base.filter(category_id__in=category_ids).order_by(
            "-view_count", "-published_at"
        )[:limit]
    )
    if len(selected) < limit:
        selected_ids = [product.pk for product in selected]
        selected.extend(
            base.exclude(pk__in=selected_ids).order_by("-view_count", "-published_at")[
                : limit - len(selected)
            ]
        )
    return selected


def products_for_slot(slot: RecommendationSlot, user=None) -> list[Product]:
    base = product_cards(Product.objects.filter(status=Product.Status.ON_SALE))
    limit = slot.max_items
    if slot.strategy == RecommendationSlot.Strategy.MANUAL:
        return list(
            product_cards(slot.products.filter(status=Product.Status.ON_SALE))[:limit]
        )
    if slot.strategy == RecommendationSlot.Strategy.LOWEST_PRICE:
        return list(base.order_by("price", "-published_at")[:limit])
    if slot.strategy == RecommendationSlot.Strategy.NEWEST:
        return list(base.order_by("-published_at")[:limit])
    if slot.strategy == RecommendationSlot.Strategy.POPULAR:
        return list(base.order_by("-view_count", "-published_at")[:limit])
    return _personalized_products(user, limit)


def homepage_slots(user=None) -> list[dict[str, Any]]:
    configured = list(
        RecommendationSlot.objects.filter(is_enabled=True).prefetch_related("products")
    )
    if not configured:
        configured = [
            RecommendationSlot(
                code=RecommendationSlot.Code.ULTRA_LOW,
                title="超低价专区",
                strategy=RecommendationSlot.Strategy.LOWEST_PRICE,
                max_items=8,
            ),
            RecommendationSlot(
                code=RecommendationSlot.Code.NEWEST,
                title="新上架",
                strategy=RecommendationSlot.Strategy.NEWEST,
                max_items=8,
            ),
            RecommendationSlot(
                code=RecommendationSlot.Code.FOR_YOU,
                title="猜你喜欢",
                strategy=RecommendationSlot.Strategy.PERSONALIZED,
                max_items=8,
            ),
        ]
    return [
        {"slot": slot, "products": products_for_slot(slot, user)} for slot in configured
    ]


def enabled_root_categories():
    return Category.objects.filter(
        parent__isnull=True, is_enabled=True
    ).prefetch_related("children")


def filter_products(cleaned_data: dict[str, Any]):
    queryset = Product.objects.filter(status=Product.Status.ON_SALE)
    keyword = cleaned_data.get("q")
    if keyword:
        queryset = queryset.filter(
            Q(title__icontains=keyword) | Q(description__icontains=keyword)
        )
    category = cleaned_data.get("category")
    if category:
        category_ids = [category.pk]
        if category.parent_id is None:
            category_ids.extend(
                category.children.filter(is_enabled=True).values_list("pk", flat=True)
            )
        queryset = queryset.filter(category_id__in=category_ids)
    if cleaned_data.get("min_price") is not None:
        queryset = queryset.filter(price__gte=cleaned_data["min_price"])
    if cleaned_data.get("max_price") is not None:
        queryset = queryset.filter(price__lte=cleaned_data["max_price"])
    if cleaned_data.get("transfer_count"):
        transfer = int(cleaned_data["transfer_count"])
        queryset = (
            queryset.filter(transfer_count__gte=6)
            if transfer == 6
            else queryset.filter(transfer_count=transfer)
        )
    if cleaned_data.get("defect_level"):
        queryset = queryset.filter(defect_level=cleaned_data["defect_level"])
    if cleaned_data.get("region"):
        queryset = queryset.filter(region=cleaned_data["region"])
    if cleaned_data.get("published_within"):
        threshold = timezone.now() - timedelta(
            days=int(cleaned_data["published_within"])
        )
        queryset = queryset.filter(published_at__gte=threshold)
    ordering = {
        "price_asc": ("price", "-published_at"),
        "price_desc": ("-price", "-published_at"),
        "transfer_asc": ("transfer_count", "-published_at"),
        "newest": ("-published_at", "-created_at"),
    }[cleaned_data.get("sort", "newest")]
    return product_cards(queryset.order_by(*ordering))
