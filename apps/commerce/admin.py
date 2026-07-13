import csv

from django import forms
from django.contrib import admin, messages
from django.http import HttpRequest, HttpResponse
from unfold.admin import ModelAdmin

from .models import (
    Cart,
    CartItem,
    CheckoutBatch,
    LogisticsEvent,
    Order,
    OrderItem,
    OrderStatusLog,
    Payment,
    PaymentCallback,
    Shipment,
    TradeReview,
)
from .services import add_logistics_event, correct_order_status


class OrderAdminForm(forms.ModelForm):
    correction_reason = forms.CharField(
        label="状态修正原因",
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    class Meta:
        model = Order
        fields = ("status",)

    def clean(self):
        cleaned = super().clean() or {}
        if self.instance.pk:
            previous = Order.objects.get(pk=self.instance.pk)
            if (
                cleaned.get("status") != previous.status
                and not cleaned.get("correction_reason", "").strip()
            ):
                self.add_error("correction_reason", "修改订单状态必须填写修正原因。")
        return cleaned


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = (
        "product",
        "title",
        "image",
        "price",
        "original_price",
        "transfer_count",
        "defect_level",
        "defect_description",
    )


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    form = OrderAdminForm
    inlines = (OrderItemInline,)
    list_display = (
        "number",
        "buyer",
        "seller",
        "status",
        "total_amount",
        "created_at",
    )
    list_filter = ("status", "created_at", "paid_at")
    search_fields = ("number", "buyer__username", "seller__username")
    readonly_fields = (
        "number",
        "batch",
        "buyer",
        "seller",
        "product_amount",
        "shipping_amount",
        "total_amount",
        "address_snapshot",
        "shipping_method",
        "expires_at",
        "paid_at",
        "cancelled_at",
        "auto_receive_at",
        "received_at",
        "completed_at",
        "stats_applied",
        "created_at",
        "updated_at",
    )
    actions = ("export_selected",)

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change) -> None:
        previous = Order.objects.get(pk=obj.pk)
        target_status = obj.status
        obj.status = previous.status
        super().save_model(request, obj, form, change)
        if target_status != previous.status:
            corrected = correct_order_status(
                order=obj,
                new_status=target_status,
                reason=form.cleaned_data["correction_reason"],
                actor=request.user,
            )
            obj.status = corrected.status
            self.message_user(
                request, "订单状态已修正并记录审计流水。", messages.SUCCESS
            )

    @admin.action(description="导出所选订单 CSV")
    def export_selected(self, request: HttpRequest, queryset) -> HttpResponse:
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="orders.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(("订单号", "买家", "卖家", "状态", "商品金额", "运费", "总额"))
        for order in queryset.select_related("buyer", "seller").order_by("pk"):
            writer.writerow(
                (
                    order.number,
                    order.buyer.display_name,
                    order.seller.display_name,
                    order.get_status_display(),
                    order.product_amount,
                    order.shipping_amount,
                    order.total_amount,
                )
            )
        return response


@admin.register(CheckoutBatch)
class CheckoutBatchAdmin(ModelAdmin):
    list_display = (
        "number",
        "buyer",
        "status",
        "total_amount",
        "expires_at",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("number", "buyer__username")
    readonly_fields = (
        "number",
        "buyer",
        "status",
        "product_amount",
        "shipping_amount",
        "total_amount",
        "address_snapshot",
        "notice_version",
        "notice_content",
        "notice_confirmed_at",
        "expires_at",
        "paid_at",
        "cancelled_at",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = (
        "number",
        "batch",
        "provider",
        "status",
        "amount",
        "provider_transaction_id",
        "created_at",
    )
    list_filter = ("provider", "status", "created_at")
    search_fields = ("number", "provider_transaction_id", "batch__number")
    readonly_fields = (
        "number",
        "batch",
        "provider",
        "status",
        "amount",
        "provider_transaction_id",
        "created_at",
        "succeeded_at",
        "refunded_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderStatusLog)
class OrderStatusLogAdmin(ModelAdmin):
    list_display = (
        "order",
        "from_status",
        "to_status",
        "reason",
        "actor",
        "created_at",
    )
    list_filter = ("to_status", "created_at")
    search_fields = ("order__number", "reason", "actor__username")
    readonly_fields = (
        "order",
        "from_status",
        "to_status",
        "reason",
        "actor",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentCallback)
class PaymentCallbackAdmin(ModelAdmin):
    list_display = ("event_id", "payment", "accepted", "created_at")
    search_fields = ("event_id", "payment__number", "payload_hash")
    readonly_fields = ("payment", "event_id", "payload_hash", "accepted", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "created_at")


@admin.register(Cart)
class CartAdmin(ModelAdmin):
    inlines = (CartItemInline,)
    list_display = ("user", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "updated_at")

    def has_add_permission(self, request):
        return False


@admin.register(Shipment)
class ShipmentAdmin(ModelAdmin):
    list_display = (
        "order",
        "carrier",
        "tracking_number",
        "status",
        "shipped_at",
        "delivered_at",
    )
    list_filter = ("status", "carrier", "shipped_at")
    search_fields = ("order__number", "tracking_number", "carrier")
    readonly_fields = (
        "order",
        "carrier",
        "tracking_number",
        "status",
        "shipped_at",
        "delivered_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LogisticsEvent)
class LogisticsEventAdmin(ModelAdmin):
    list_display = (
        "shipment",
        "status",
        "description",
        "location",
        "occurred_at",
    )
    list_filter = ("status", "occurred_at")
    search_fields = (
        "shipment__order__number",
        "shipment__tracking_number",
        "description",
    )
    fields = ("shipment", "status", "description", "location", "occurred_at")

    def has_change_permission(self, request, obj=None):
        return obj is None and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change) -> None:
        if change:
            return
        event = add_logistics_event(
            shipment=obj.shipment,
            status=obj.status,
            description=obj.description,
            location=obj.location,
            occurred_at=obj.occurred_at,
        )
        obj.pk = event.pk
        obj.created_at = event.created_at


@admin.register(TradeReview)
class TradeReviewAdmin(ModelAdmin):
    list_display = (
        "order",
        "reviewer",
        "reviewee",
        "direction",
        "rating",
        "credit_delta",
        "created_at",
    )
    list_filter = ("direction", "rating", "created_at")
    search_fields = (
        "order__number",
        "reviewer__username",
        "reviewee__username",
        "content",
    )
    readonly_fields = (
        "order",
        "reviewer",
        "reviewee",
        "direction",
        "rating",
        "content",
        "credit_delta",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
