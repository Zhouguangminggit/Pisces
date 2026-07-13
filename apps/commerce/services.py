import hashlib
import json
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import ShippingAddress
from apps.accounts.services import adjust_credit, ensure_user_trade_profile
from apps.notifications_center.services import send_notification
from apps.platform_settings.models import PlatformSetting, PurchaseNotice
from apps.products.models import Product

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
from .providers import PaymentIntent, get_payment_provider


@transaction.atomic
def add_product_to_cart(*, user, product: Product) -> CartItem:
    product = (
        Product.objects.select_for_update().select_related("seller").get(pk=product.pk)
    )
    if user.account_status != user.AccountStatus.NORMAL:
        raise ValidationError("当前账号状态不能加入购物车。")
    if product.status != Product.Status.ON_SALE:
        raise ValidationError("商品当前不可购买。")
    if product.seller_id == user.pk:
        raise ValidationError("不能购买自己发布的商品。")
    cart, _ = Cart.objects.get_or_create(user=user)
    item, _ = CartItem.objects.get_or_create(cart=cart, product=product)
    return item


@transaction.atomic
def remove_cart_item(*, user, item_id: int) -> None:
    deleted, _ = CartItem.objects.filter(pk=item_id, cart__user=user).delete()
    if not deleted:
        raise ValidationError("购物车商品不存在。")


def address_snapshot(address: ShippingAddress) -> dict[str, str]:
    return {
        "recipient_name": address.recipient_name,
        "phone": address.phone,
        "region_code": address.region.code,
        "region_name": str(address.region),
        "detail": address.detail,
        "postal_code": address.postal_code,
    }


def _order_log(
    order: Order, *, from_status: str, to_status: str, reason: str, actor=None
) -> None:
    OrderStatusLog.objects.create(
        order=order,
        from_status=from_status,
        to_status=to_status,
        reason=reason,
        actor=actor,
    )


@transaction.atomic
def create_checkout(
    *,
    buyer,
    product_ids: list[int],
    address: ShippingAddress,
    notice_confirmed: bool,
) -> CheckoutBatch:
    if buyer.account_status != buyer.AccountStatus.NORMAL:
        raise ValidationError("当前账号状态不能下单。")
    if address.user_id != buyer.pk:
        raise ValidationError("收货地址不属于当前用户。")
    if not notice_confirmed:
        raise ValidationError("请先阅读并确认残次品购买须知。")
    notice = PurchaseNotice.objects.filter(is_active=True).first()
    if not notice:
        raise ValidationError("平台尚未配置生效的购买须知。")
    unique_ids = sorted(set(product_ids))
    if not unique_ids:
        raise ValidationError("请选择需要结算的商品。")
    products = list(
        Product.objects.select_for_update()
        .select_related("seller", "defect_level")
        .prefetch_related("images")
        .filter(pk__in=unique_ids)
        .order_by("pk")
    )
    if len(products) != len(unique_ids):
        raise ValidationError("部分商品不存在。")
    for product in products:
        if product.status != Product.Status.ON_SALE:
            raise ValidationError(f"商品“{product.title}”已不可购买。")
        if product.seller_id == buyer.pk:
            raise ValidationError("不能购买自己发布的商品。")
        if product.seller.account_status != product.seller.AccountStatus.NORMAL:
            raise ValidationError(f"商品“{product.title}”的卖家当前不可交易。")

    platform = PlatformSetting.objects.first()
    shipping_fee = platform.default_shipping_fee if platform else Decimal("0")
    timeout_minutes = platform.order_payment_timeout_minutes if platform else 30
    expires_at = timezone.now() + timedelta(minutes=timeout_minutes)
    snapshot = address_snapshot(address)
    batch = CheckoutBatch.objects.create(
        buyer=buyer,
        address_snapshot=snapshot,
        notice_version=notice.version,
        notice_content=notice.content,
        notice_confirmed_at=timezone.now(),
        expires_at=expires_at,
    )
    grouped: dict[int, list[Product]] = defaultdict(list)
    for product in products:
        grouped[product.seller_id].append(product)

    batch_product_amount = Decimal("0")
    batch_shipping_amount = Decimal("0")
    for seller_id, seller_products in grouped.items():
        product_amount = sum(
            (product.price for product in seller_products), Decimal("0")
        )
        needs_delivery = any(
            product.shipping_method != Product.ShippingMethod.FACE_TO_FACE
            for product in seller_products
        )
        order_shipping = shipping_fee if needs_delivery else Decimal("0")
        order = Order.objects.create(
            batch=batch,
            buyer=buyer,
            seller_id=seller_id,
            product_amount=product_amount,
            shipping_amount=order_shipping,
            total_amount=product_amount + order_shipping,
            address_snapshot=snapshot,
            shipping_method=(
                Product.ShippingMethod.DELIVERY
                if needs_delivery
                else Product.ShippingMethod.FACE_TO_FACE
            ),
            expires_at=expires_at,
        )
        _order_log(
            order,
            from_status="",
            to_status=Order.Status.PENDING_PAYMENT,
            reason="买家提交订单",
            actor=buyer,
        )
        for product in seller_products:
            first_image = product.images.first()
            OrderItem.objects.create(
                order=order,
                product=product,
                title=product.title,
                image=first_image.image.url if first_image else "",
                price=product.price,
                original_price=product.original_price or product.price,
                transfer_count=product.transfer_count,
                defect_level=product.defect_level.name,
                defect_description=product.defect_description,
            )
            product.status = Product.Status.LOCKED
            product.locked_at = timezone.now()
            product.save(update_fields=("status", "locked_at", "updated_at"))
        batch_product_amount += product_amount
        batch_shipping_amount += order_shipping
    batch.product_amount = batch_product_amount
    batch.shipping_amount = batch_shipping_amount
    batch.total_amount = batch_product_amount + batch_shipping_amount
    batch.save(update_fields=("product_amount", "shipping_amount", "total_amount"))
    CartItem.objects.filter(cart__user=buyer, product_id__in=unique_ids).delete()
    return batch


def create_payment(
    *, batch: CheckoutBatch, buyer, provider: str
) -> tuple[Payment, PaymentIntent]:
    with transaction.atomic():
        batch = CheckoutBatch.objects.select_for_update().get(pk=batch.pk)
        if batch.buyer_id != buyer.pk:
            raise ValidationError("结算批次不属于当前用户。")
        if batch.status != CheckoutBatch.Status.PENDING:
            raise ValidationError("当前结算批次不能支付。")
        expired = batch.expires_at <= timezone.now()
        if not expired:
            payment, created = Payment.objects.get_or_create(
                batch=batch,
                defaults={"provider": provider, "amount": batch.total_amount},
            )
            if not created and payment.provider != provider:
                payment.provider = provider
                payment.save(update_fields=("provider",))
    if expired:
        cancel_checkout(batch=batch, actor=buyer, expired=True)
        raise ValidationError("订单已超过支付期限。")
    intent = get_payment_provider(provider).create_payment(
        payment_number=payment.number, amount=payment.amount
    )
    return payment, intent


@transaction.atomic
def handle_payment_callback(*, provider: str, payload: dict[str, str]) -> Payment:
    verified = get_payment_provider(provider).verify_callback(payload)
    payment = (
        Payment.objects.select_for_update()
        .select_related("batch", "batch__buyer")
        .get(number=verified.payment_number, provider=provider)
    )
    payload_hash = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode()
    ).hexdigest()
    callback, created = PaymentCallback.objects.get_or_create(
        event_id=verified.event_id,
        defaults={"payment": payment, "payload_hash": payload_hash},
    )
    if not created:
        if callback.payment_id != payment.pk or callback.payload_hash != payload_hash:
            raise ValidationError("支付回调事件重复且内容不一致。")
        return payment
    if verified.amount != payment.amount:
        raise ValidationError("支付回调金额不一致。")
    if not verified.succeeded:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=("status",))
        callback.accepted = True
        callback.save(update_fields=("accepted",))
        return payment
    if payment.status == Payment.Status.SUCCEEDED:
        callback.accepted = True
        callback.save(update_fields=("accepted",))
        return payment
    batch = CheckoutBatch.objects.select_for_update().get(pk=payment.batch_id)
    if batch.status != CheckoutBatch.Status.PENDING:
        raise ValidationError("结算批次状态不允许支付。")
    now = timezone.now()
    payment.status = Payment.Status.SUCCEEDED
    payment.provider_transaction_id = verified.provider_transaction_id
    payment.succeeded_at = now
    payment.save(update_fields=("status", "provider_transaction_id", "succeeded_at"))
    batch.status = CheckoutBatch.Status.PAID
    batch.paid_at = now
    batch.save(update_fields=("status", "paid_at"))
    for order in batch.orders.select_for_update().all():
        previous = order.status
        order.status = Order.Status.PENDING_SHIPMENT
        order.paid_at = now
        order.save(update_fields=("status", "paid_at", "updated_at"))
        _order_log(
            order,
            from_status=previous,
            to_status=order.status,
            reason="支付成功",
            actor=batch.buyer,
        )
        for item in order.items.select_related("product"):
            product = item.product
            product.status = Product.Status.SOLD
            product.sold_at = now
            product.save(update_fields=("status", "sold_at", "updated_at"))
        send_notification(
            actor=batch.buyer,
            recipients=order.seller,
            title="订单已支付，请及时发货",
            target_path=f"/commerce/orders/{order.number}/",
            action_object=order,
        )
    callback.accepted = True
    callback.save(update_fields=("accepted",))
    return payment


@transaction.atomic
def cancel_checkout(
    *, batch: CheckoutBatch, actor=None, expired: bool = False
) -> CheckoutBatch:
    batch = CheckoutBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status != CheckoutBatch.Status.PENDING:
        return batch
    now = timezone.now()
    batch.status = (
        CheckoutBatch.Status.EXPIRED if expired else CheckoutBatch.Status.CANCELLED
    )
    batch.cancelled_at = now
    batch.save(update_fields=("status", "cancelled_at"))
    Payment.objects.filter(batch=batch, status=Payment.Status.PENDING).update(
        status=Payment.Status.FAILED
    )
    for order in batch.orders.select_for_update().all():
        previous = order.status
        order.status = Order.Status.CANCELLED
        order.cancelled_at = now
        order.save(update_fields=("status", "cancelled_at", "updated_at"))
        _order_log(
            order,
            from_status=previous,
            to_status=order.status,
            reason="支付超时自动取消" if expired else "买家取消订单",
            actor=actor,
        )
        for item in order.items.select_related("product"):
            product = item.product
            if product.status == Product.Status.LOCKED:
                product.status = Product.Status.ON_SALE
                product.locked_at = None
                product.save(update_fields=("status", "locked_at", "updated_at"))
    return batch


@transaction.atomic
def correct_order_status(*, order: Order, new_status: str, reason: str, actor) -> Order:
    if not reason.strip():
        raise ValidationError("手工修改订单状态必须填写原因。")
    if new_status not in Order.Status.values:
        raise ValidationError("无效的订单状态。")
    order = Order.objects.select_for_update().get(pk=order.pk)
    previous = order.status
    if previous == new_status:
        return order
    order.status = new_status
    order.save(update_fields=("status", "updated_at"))
    _order_log(
        order,
        from_status=previous,
        to_status=new_status,
        reason=f"后台异常修正：{reason.strip()}",
        actor=actor,
    )
    return order


@transaction.atomic
def ship_order(*, order: Order, seller, carrier: str, tracking_number: str) -> Shipment:
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.seller_id != seller.pk:
        raise ValidationError("只能为自己的订单发货。")
    if order.status != Order.Status.PENDING_SHIPMENT:
        raise ValidationError("当前订单状态不能发货。")
    if not carrier.strip() or not tracking_number.strip():
        raise ValidationError("承运商和运单号不能为空。")
    now = timezone.now()
    platform = PlatformSetting.objects.first()
    auto_days = platform.auto_receive_days if platform else 7
    shipment = Shipment.objects.create(
        order=order,
        carrier=carrier.strip(),
        tracking_number=tracking_number.strip(),
        shipped_at=now,
    )
    LogisticsEvent.objects.create(
        shipment=shipment,
        status=Shipment.Status.SHIPPED,
        description="卖家已发货",
        occurred_at=now,
    )
    previous = order.status
    order.status = Order.Status.PENDING_RECEIPT
    order.auto_receive_at = now + timedelta(days=auto_days)
    order.save(update_fields=("status", "auto_receive_at", "updated_at"))
    _order_log(
        order,
        from_status=previous,
        to_status=order.status,
        reason="卖家已发货",
        actor=seller,
    )
    send_notification(
        actor=seller,
        recipients=order.buyer,
        title="订单已发货",
        body=f"{shipment.carrier} {shipment.tracking_number}",
        target_path=f"/commerce/orders/{order.number}/",
        action_object=order,
    )
    return shipment


@transaction.atomic
def add_logistics_event(
    *,
    shipment: Shipment,
    status: str,
    description: str,
    location: str = "",
    occurred_at=None,
) -> LogisticsEvent:
    if status not in Shipment.Status.values or not description.strip():
        raise ValidationError("物流状态或轨迹说明无效。")
    shipment = Shipment.objects.select_for_update().get(pk=shipment.pk)
    event = LogisticsEvent.objects.create(
        shipment=shipment,
        status=status,
        description=description.strip(),
        location=location.strip(),
        occurred_at=occurred_at or timezone.now(),
    )
    shipment.status = status
    if status == Shipment.Status.DELIVERED:
        shipment.delivered_at = event.occurred_at
        shipment.save(update_fields=("status", "delivered_at", "updated_at"))
    else:
        shipment.save(update_fields=("status", "updated_at"))
    return event


@transaction.atomic
def complete_order(*, order: Order, actor=None, automatic: bool = False) -> Order:
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .get(pk=order.pk)
    )
    if order.status == Order.Status.COMPLETED:
        return order
    if order.status != Order.Status.PENDING_RECEIPT:
        raise ValidationError("当前订单状态不能确认收货。")
    if not automatic and (actor is None or actor.pk != order.buyer_id):
        raise ValidationError("只有买家可以确认收货。")
    now = timezone.now()
    previous = order.status
    order.status = Order.Status.COMPLETED
    order.received_at = now
    order.completed_at = now
    if not order.stats_applied:
        _, buyer_stat = ensure_user_trade_profile(order.buyer)
        _, seller_stat = ensure_user_trade_profile(order.seller)
        buyer_stat = type(buyer_stat).objects.select_for_update().get(pk=buyer_stat.pk)
        seller_stat = (
            type(seller_stat).objects.select_for_update().get(pk=seller_stat.pk)
        )
        item_count = order.items.count()
        buyer_stat.bought_count += item_count
        buyer_stat.bought_amount += order.product_amount
        buyer_stat.save(update_fields=("bought_count", "bought_amount", "updated_at"))
        seller_stat.sold_count += item_count
        seller_stat.sold_amount += order.product_amount
        seller_stat.save(update_fields=("sold_count", "sold_amount", "updated_at"))
        order.stats_applied = True
    order.save(
        update_fields=(
            "status",
            "received_at",
            "completed_at",
            "stats_applied",
            "updated_at",
        )
    )
    _order_log(
        order,
        from_status=previous,
        to_status=order.status,
        reason="超时自动确认收货" if automatic else "买家确认收货",
        actor=actor,
    )
    send_notification(
        actor=actor or order.buyer,
        recipients=(order.buyer, order.seller),
        title="订单交易已完成",
        target_path=f"/commerce/orders/{order.number}/",
        action_object=order,
    )
    return order


RATING_CREDIT_DELTA = {1: -2, 2: -1, 3: 0, 4: 1, 5: 2}


@transaction.atomic
def review_trade(
    *, order: Order, reviewer, rating: int, content: str = ""
) -> TradeReview:
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .get(pk=order.pk)
    )
    if order.status != Order.Status.COMPLETED:
        raise ValidationError("只有已完成订单可以评价。")
    if reviewer.pk == order.buyer_id:
        reviewee, direction = order.seller, TradeReview.Direction.BUYER_TO_SELLER
    elif reviewer.pk == order.seller_id:
        reviewee, direction = order.buyer, TradeReview.Direction.SELLER_TO_BUYER
    else:
        raise ValidationError("只有交易双方可以评价。")
    if rating not in RATING_CREDIT_DELTA:
        raise ValidationError("评分必须为 1 至 5 星。")
    if TradeReview.objects.filter(order=order, reviewer=reviewer).exists():
        raise ValidationError("该订单已经评价过。")
    delta = RATING_CREDIT_DELTA[rating]
    review = TradeReview.objects.create(
        order=order,
        reviewer=reviewer,
        reviewee=reviewee,
        direction=direction,
        rating=rating,
        content=content.strip(),
        credit_delta=delta,
    )
    if delta:
        adjust_credit(
            user=reviewee,
            delta=delta,
            source="review",
            reason=f"订单 {order.number} 获得 {rating} 星评价",
            created_by=reviewer,
            reference=order.number,
        )
    _, stat = ensure_user_trade_profile(reviewee)
    stat = type(stat).objects.select_for_update().get(pk=stat.pk)
    stat.review_count += 1
    if rating >= 4:
        stat.positive_reviews += 1
    stat.save(update_fields=("review_count", "positive_reviews", "updated_at"))
    send_notification(
        actor=reviewer,
        recipients=reviewee,
        title="收到新的交易评价",
        body=f"{rating} 星评价",
        target_path=f"/commerce/orders/{order.number}/",
        action_object=order,
    )
    return review
