import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def generate_number(prefix: str) -> str:
    from django.utils import timezone

    return f"{prefix}{timezone.now():%Y%m%d%H%M%S}{secrets.token_hex(4).upper()}"


def checkout_number() -> str:
    return generate_number("CO")


def order_number() -> str:
    return generate_number("DD")


def payment_number() -> str:
    return generate_number("PAY")


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="cart",
        on_delete=models.CASCADE,
    )
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "购物车"
        verbose_name_plural = "购物车"

    def __str__(self) -> str:
        return f"{self.user.display_name} 的购物车"


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        verbose_name="购物车",
        related_name="items",
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        "products.Product",
        verbose_name="商品",
        related_name="cart_items",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField("加入时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "购物车商品"
        verbose_name_plural = "购物车商品"
        constraints = [
            models.UniqueConstraint(
                fields=("cart", "product"), name="commerce_cart_product_uniq"
            )
        ]

    def __str__(self) -> str:
        return self.product.title


class CheckoutBatch(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待支付"
        PAID = "paid", "已支付"
        CANCELLED = "cancelled", "已取消"
        EXPIRED = "expired", "已超时"
        REFUNDED = "refunded", "已退款"

    number = models.CharField(
        "结算单号", max_length=40, unique=True, default=checkout_number, editable=False
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="买家",
        related_name="checkout_batches",
        on_delete=models.PROTECT,
    )
    status = models.CharField(
        "状态",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    product_amount = models.DecimalField(
        "商品金额", max_digits=14, decimal_places=2, default=0
    )
    shipping_amount = models.DecimalField(
        "运费", max_digits=14, decimal_places=2, default=0
    )
    total_amount = models.DecimalField(
        "支付金额", max_digits=14, decimal_places=2, default=0
    )
    address_snapshot = models.JSONField("收货地址快照", default=dict)
    notice_version = models.CharField("购买须知版本", max_length=30)
    notice_content = models.TextField("购买须知快照")
    notice_confirmed_at = models.DateTimeField("须知确认时间")
    expires_at = models.DateTimeField("支付截止时间", db_index=True)
    paid_at = models.DateTimeField("支付时间", null=True, blank=True)
    cancelled_at = models.DateTimeField("取消时间", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "结算批次"
        verbose_name_plural = "结算批次"
        indexes = [models.Index(fields=("buyer", "status", "created_at"))]

    def __str__(self) -> str:
        return self.number


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "待付款"
        PENDING_SHIPMENT = "pending_shipment", "待发货"
        PENDING_RECEIPT = "pending_receipt", "待收货"
        COMPLETED = "completed", "已完成"
        CANCELLED = "cancelled", "已取消"
        AFTER_SALE = "after_sale", "售后中"
        REFUNDED = "refunded", "已退款"

    number = models.CharField(
        "订单号", max_length=40, unique=True, default=order_number, editable=False
    )
    batch = models.ForeignKey(
        CheckoutBatch,
        verbose_name="结算批次",
        related_name="orders",
        on_delete=models.PROTECT,
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="买家",
        related_name="purchase_orders",
        on_delete=models.PROTECT,
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="卖家",
        related_name="sale_orders",
        on_delete=models.PROTECT,
    )
    status = models.CharField(
        "订单状态",
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
        db_index=True,
    )
    product_amount = models.DecimalField("商品金额", max_digits=14, decimal_places=2)
    shipping_amount = models.DecimalField("运费", max_digits=14, decimal_places=2)
    total_amount = models.DecimalField("订单金额", max_digits=14, decimal_places=2)
    address_snapshot = models.JSONField("收货地址快照", default=dict)
    shipping_method = models.CharField("物流方式", max_length=20)
    expires_at = models.DateTimeField("支付截止时间", db_index=True)
    paid_at = models.DateTimeField("支付时间", null=True, blank=True)
    cancelled_at = models.DateTimeField("取消时间", null=True, blank=True)
    auto_receive_at = models.DateTimeField("自动收货时间", null=True, blank=True)
    received_at = models.DateTimeField("收货时间", null=True, blank=True)
    completed_at = models.DateTimeField("完成时间", null=True, blank=True)
    stats_applied = models.BooleanField("交易统计已入账", default=False)
    created_at = models.DateTimeField("下单时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "订单"
        verbose_name_plural = "订单"
        indexes = [
            models.Index(fields=("buyer", "status", "created_at")),
            models.Index(fields=("seller", "status", "created_at")),
        ]

    def __str__(self) -> str:
        return self.number


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        verbose_name="订单",
        related_name="items",
        on_delete=models.PROTECT,
    )
    product = models.ForeignKey(
        "products.Product",
        verbose_name="商品",
        related_name="order_items",
        on_delete=models.PROTECT,
    )
    title = models.CharField("商品标题快照", max_length=100)
    image = models.CharField("商品图片快照", max_length=500, blank=True)
    price = models.DecimalField("成交价", max_digits=12, decimal_places=2)
    original_price = models.DecimalField("原价", max_digits=12, decimal_places=2)
    transfer_count = models.PositiveSmallIntegerField("转手次数")
    defect_level = models.CharField("瑕疵等级快照", max_length=50)
    defect_description = models.TextField("瑕疵说明快照")

    class Meta:
        verbose_name = "订单商品"
        verbose_name_plural = "订单商品"
        constraints = [
            models.UniqueConstraint(
                fields=("order", "product"), name="commerce_order_product_uniq"
            )
        ]

    def __str__(self) -> str:
        return self.title


class OrderStatusLog(models.Model):
    order = models.ForeignKey(
        Order,
        verbose_name="订单",
        related_name="status_logs",
        on_delete=models.PROTECT,
    )
    from_status = models.CharField("原状态", max_length=30, blank=True)
    to_status = models.CharField("新状态", max_length=30)
    reason = models.CharField("变更原因", max_length=500)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="操作人",
        related_name="order_status_logs",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("变更时间", auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
        verbose_name = "订单状态流水"
        verbose_name_plural = "订单状态流水"

    def __str__(self) -> str:
        return f"{self.order.number}: {self.from_status} -> {self.to_status}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("订单状态流水不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("订单状态流水不可删除。")


class Payment(models.Model):
    class Provider(models.TextChoices):
        MOCK_ALIPAY = "mock_alipay", "模拟支付宝"
        MOCK_WECHAT = "mock_wechat", "模拟微信支付"

    class Status(models.TextChoices):
        PENDING = "pending", "待支付"
        SUCCEEDED = "succeeded", "支付成功"
        FAILED = "failed", "支付失败"
        PARTIALLY_REFUNDED = "partially_refunded", "部分退款"
        REFUNDED = "refunded", "已退款"

    number = models.CharField(
        "支付单号", max_length=40, unique=True, default=payment_number, editable=False
    )
    batch = models.OneToOneField(
        CheckoutBatch,
        verbose_name="结算批次",
        related_name="payment",
        on_delete=models.PROTECT,
    )
    provider = models.CharField("支付方式", max_length=30, choices=Provider.choices)
    status = models.CharField(
        "支付状态",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    amount = models.DecimalField("支付金额", max_digits=14, decimal_places=2)
    refunded_amount = models.DecimalField(
        "已退款金额", max_digits=14, decimal_places=2, default=0
    )
    provider_transaction_id = models.CharField(
        "渠道流水号", max_length=100, unique=True, null=True, blank=True
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    succeeded_at = models.DateTimeField("成功时间", null=True, blank=True)
    refunded_at = models.DateTimeField("退款时间", null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "支付单"
        verbose_name_plural = "支付单"

    def __str__(self) -> str:
        return self.number


class PaymentCallback(models.Model):
    payment = models.ForeignKey(
        Payment,
        verbose_name="支付单",
        related_name="callbacks",
        on_delete=models.PROTECT,
    )
    event_id = models.CharField("回调事件ID", max_length=100, unique=True)
    payload_hash = models.CharField("回调摘要", max_length=64)
    accepted = models.BooleanField("是否受理", default=False)
    created_at = models.DateTimeField("回调时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "支付回调记录"
        verbose_name_plural = "支付回调记录"

    def __str__(self) -> str:
        return self.event_id


class Shipment(models.Model):
    class Status(models.TextChoices):
        SHIPPED = "shipped", "已发货"
        IN_TRANSIT = "in_transit", "运输中"
        DELIVERED = "delivered", "已签收"

    order = models.OneToOneField(
        Order,
        verbose_name="订单",
        related_name="shipment",
        on_delete=models.PROTECT,
    )
    carrier = models.CharField("承运商", max_length=100)
    tracking_number = models.CharField("运单号", max_length=100)
    status = models.CharField(
        "物流状态",
        max_length=20,
        choices=Status.choices,
        default=Status.SHIPPED,
        db_index=True,
    )
    shipped_at = models.DateTimeField("发货时间")
    delivered_at = models.DateTimeField("签收时间", null=True, blank=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "物流单"
        verbose_name_plural = "物流单"
        constraints = [
            models.UniqueConstraint(
                fields=("carrier", "tracking_number"),
                name="commerce_carrier_tracking_uniq",
            )
        ]

    def __str__(self) -> str:
        return f"{self.carrier} {self.tracking_number}"


class LogisticsEvent(models.Model):
    shipment = models.ForeignKey(
        Shipment,
        verbose_name="物流单",
        related_name="events",
        on_delete=models.PROTECT,
    )
    status = models.CharField(
        "物流状态", max_length=20, choices=Shipment.Status.choices
    )
    description = models.CharField("轨迹说明", max_length=500)
    location = models.CharField("地点", max_length=100, blank=True)
    occurred_at = models.DateTimeField("发生时间")
    created_at = models.DateTimeField("记录时间", auto_now_add=True)

    class Meta:
        ordering = ("occurred_at", "id")
        verbose_name = "物流轨迹"
        verbose_name_plural = "物流轨迹"
        constraints = [
            models.UniqueConstraint(
                fields=("shipment", "status", "occurred_at"),
                name="commerce_logistics_event_uniq",
            )
        ]

    def __str__(self) -> str:
        return f"{self.shipment} - {self.description}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("物流轨迹不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("物流轨迹不可删除。")


class TradeReview(models.Model):
    class Direction(models.TextChoices):
        BUYER_TO_SELLER = "buyer_to_seller", "买家评价卖家"
        SELLER_TO_BUYER = "seller_to_buyer", "卖家评价买家"

    order = models.ForeignKey(
        Order,
        verbose_name="订单",
        related_name="trade_reviews",
        on_delete=models.PROTECT,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="评价人",
        related_name="written_trade_reviews",
        on_delete=models.PROTECT,
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="被评价人",
        related_name="received_trade_reviews",
        on_delete=models.PROTECT,
    )
    direction = models.CharField("评价方向", max_length=30, choices=Direction.choices)
    rating = models.PositiveSmallIntegerField(
        "评分", validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    content = models.CharField("评价内容", max_length=1000, blank=True)
    credit_delta = models.IntegerField("信用分变化", default=0)
    created_at = models.DateTimeField("评价时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "交易评价"
        verbose_name_plural = "交易评价"
        constraints = [
            models.UniqueConstraint(
                fields=("order", "reviewer"),
                name="commerce_order_reviewer_uniq",
            ),
            models.CheckConstraint(
                check=models.Q(rating__gte=1, rating__lte=5),
                name="commerce_review_rating_1_5",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order.number} - {self.rating} 星"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("交易评价不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("交易评价不可删除。")
