from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ShippingAddress
from apps.catalog.models import Category, DefectLevel, Region
from apps.commerce.models import (
    CartItem,
    CheckoutBatch,
    Order,
    Payment,
    PaymentCallback,
    Shipment,
    TradeReview,
)
from apps.commerce.services import (
    add_logistics_event,
    add_product_to_cart,
    cancel_checkout,
    complete_order,
    create_checkout,
    create_payment,
    handle_payment_callback,
    review_trade,
    ship_order,
)
from apps.commerce.tasks import auto_receive_orders, cancel_expired_checkouts
from apps.platform_settings.models import PlatformSetting, PurchaseNotice
from apps.products.discovery import marketplace_metrics
from apps.products.models import Product

User = get_user_model()
PASSWORD = "Harness-test-password-2026"


@pytest.fixture
def commerce_data(db):
    buyer = User.objects.create_user(
        username="checkout-buyer", email="buyer@checkout.test", password=PASSWORD
    )
    seller_one = User.objects.create_user(
        username="seller-one", email="seller1@checkout.test", password=PASSWORD
    )
    seller_two = User.objects.create_user(
        username="seller-two", email="seller2@checkout.test", password=PASSWORD
    )
    root = Category.objects.create(name="数码", slug="commerce-digital")
    category = Category.objects.create(
        name="旧手机", slug="commerce-phones", parent=root
    )
    defect = DefectLevel.objects.create(
        code="commerce-obvious", name="交易明显瑕疵", description="影响美观"
    )
    region = Region.objects.create(code="310100", name="上海市")
    address = ShippingAddress.objects.create(
        user=buyer,
        recipient_name="测试买家",
        phone="13800138000",
        region=region,
        detail="测试路 1 号",
        is_default=True,
    )
    PlatformSetting.objects.create(
        site_name="叠鱼",
        default_shipping_fee=Decimal("5.00"),
        order_payment_timeout_minutes=30,
    )
    PurchaseNotice.objects.create(
        version="commerce-v1",
        title="残次品购买须知",
        content="商品不退不换，支持仅退款。",
        is_active=True,
    )

    def create_product(seller, title, price):
        return Product.objects.create(
            seller=seller,
            category=category,
            defect_level=defect,
            region=region,
            title=title,
            description="交易测试商品",
            defect_description="外观有明显划痕",
            functional_status="基础功能正常",
            usage_history="多人使用",
            transfer_count=3,
            price=Decimal(price),
            original_price=Decimal("100.00"),
            purchase_channel="测试渠道",
            status=Product.Status.ON_SALE,
            published_at=timezone.now(),
        )

    first = create_product(seller_one, "卖家一的旧手机", "10.00")
    second = create_product(seller_two, "卖家二的旧手机", "20.00")
    return {
        "buyer": buyer,
        "seller_one": seller_one,
        "seller_two": seller_two,
        "address": address,
        "first": first,
        "second": second,
        "create_product": create_product,
    }


@pytest.mark.django_db
def test_cart_is_single_quantity_and_rejects_own_product(commerce_data):
    buyer = commerce_data["buyer"]
    product = commerce_data["first"]

    first = add_product_to_cart(user=buyer, product=product)
    second = add_product_to_cart(user=buyer, product=product)

    assert first.pk == second.pk
    assert CartItem.objects.filter(cart__user=buyer, product=product).count() == 1
    with pytest.raises(ValidationError, match="自己"):
        add_product_to_cart(
            user=commerce_data["seller_one"],
            product=product,
        )


@pytest.mark.django_db
def test_cross_seller_checkout_creates_snapshots_and_locks_stock(commerce_data):
    batch = create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk, commerce_data["second"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )

    assert batch.orders.count() == 2
    assert batch.product_amount == Decimal("30.00")
    assert batch.shipping_amount == Decimal("10.00")
    assert batch.total_amount == Decimal("40.00")
    assert batch.notice_version == "commerce-v1"
    assert batch.address_snapshot["phone"] == "13800138000"
    for product in (commerce_data["first"], commerce_data["second"]):
        product.refresh_from_db()
        assert product.status == Product.Status.LOCKED
    assert batch.orders.filter(status=Order.Status.PENDING_PAYMENT).count() == 2
    order = batch.orders.get(seller=commerce_data["seller_one"])
    assert order.items.get().title == "卖家一的旧手机"


@pytest.mark.django_db
def test_locked_product_cannot_be_ordered_again(commerce_data):
    create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )
    second_buyer = User.objects.create_user(
        username="second-buyer",
        email="second-buyer@example.com",
        password=PASSWORD,
    )
    second_address = ShippingAddress.objects.create(
        user=second_buyer,
        recipient_name="第二买家",
        phone="13900139000",
        region=commerce_data["address"].region,
        detail="第二地址",
        is_default=True,
    )

    with pytest.raises(ValidationError, match="不可购买"):
        create_checkout(
            buyer=second_buyer,
            product_ids=[commerce_data["first"].pk],
            address=second_address,
            notice_confirmed=True,
        )
    assert CheckoutBatch.objects.filter(buyer=second_buyer).count() == 0


@patch("apps.commerce.services.send_notification")
@pytest.mark.django_db
def test_payment_callback_is_idempotent_and_completes_all_orders(
    send_notification, commerce_data
):
    batch = create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk, commerce_data["second"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )
    payment, _ = create_payment(
        batch=batch,
        buyer=commerce_data["buyer"],
        provider=Payment.Provider.MOCK_ALIPAY,
    )
    payload = {
        "token": settings.MOCK_PAYMENT_CALLBACK_TOKEN,
        "event_id": "event-idempotent-1",
        "payment_number": payment.number,
        "transaction_id": "mock-transaction-1",
        "amount": str(payment.amount),
        "status": "succeeded",
    }

    handle_payment_callback(provider=payment.provider, payload=payload)
    handle_payment_callback(provider=payment.provider, payload=payload)

    payment.refresh_from_db()
    batch.refresh_from_db()
    assert payment.status == Payment.Status.SUCCEEDED
    assert batch.status == CheckoutBatch.Status.PAID
    assert PaymentCallback.objects.filter(event_id="event-idempotent-1").count() == 1
    assert batch.orders.filter(status=Order.Status.PENDING_SHIPMENT).count() == 2
    assert marketplace_metrics() == {
        "completed_trade_count": 2,
        "saved_amount": Decimal("170"),
        "on_sale_count": 0,
    }
    assert send_notification.call_count == 2
    for product in (commerce_data["first"], commerce_data["second"]):
        product.refresh_from_db()
        assert product.status == Product.Status.SOLD


@pytest.mark.django_db
def test_cancel_and_timeout_release_locked_product(commerce_data):
    batch = create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )
    cancel_checkout(batch=batch, actor=commerce_data["buyer"])
    commerce_data["first"].refresh_from_db()
    assert commerce_data["first"].status == Product.Status.ON_SALE

    second_batch = create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )
    second_batch.expires_at = timezone.now() - timedelta(seconds=1)
    second_batch.save(update_fields=("expires_at",))
    second_batch.orders.update(expires_at=second_batch.expires_at)

    assert cancel_expired_checkouts.run() == 1
    second_batch.refresh_from_db()
    commerce_data["first"].refresh_from_db()
    assert second_batch.status == CheckoutBatch.Status.EXPIRED
    assert commerce_data["first"].status == Product.Status.ON_SALE


@pytest.mark.django_db
def test_web_checkout_and_mock_payment_flow(commerce_data, client):
    buyer = commerce_data["buyer"]
    client.force_login(buyer)
    client.post(reverse("commerce:cart_add", args=(commerce_data["first"].pk,)))
    checkout_response = client.post(
        reverse("commerce:checkout"),
        {
            "address": commerce_data["address"].pk,
            "payment_provider": Payment.Provider.MOCK_WECHAT,
            "notice_confirmed": "on",
        },
    )

    assert checkout_response.status_code == 302
    payment = Payment.objects.get(batch__buyer=buyer)
    paid = client.post(reverse("commerce:mock_payment_confirm", args=(payment.number,)))
    payment.refresh_from_db()
    assert paid.status_code == 302
    assert payment.status == Payment.Status.SUCCEEDED
    assert client.get(reverse("commerce:order_list")).status_code == 200


def paid_order(commerce_data):
    batch = create_checkout(
        buyer=commerce_data["buyer"],
        product_ids=[commerce_data["first"].pk],
        address=commerce_data["address"],
        notice_confirmed=True,
    )
    payment, _ = create_payment(
        batch=batch,
        buyer=commerce_data["buyer"],
        provider=Payment.Provider.MOCK_ALIPAY,
    )
    payload = {
        "token": settings.MOCK_PAYMENT_CALLBACK_TOKEN,
        "event_id": f"paid-{payment.number}",
        "payment_number": payment.number,
        "transaction_id": f"txn-{payment.number}",
        "amount": str(payment.amount),
        "status": "succeeded",
    }
    with patch("apps.commerce.services.send_notification"):
        handle_payment_callback(provider=payment.provider, payload=payload)
    return batch.orders.get()


@patch("apps.commerce.services.send_notification")
@pytest.mark.django_db
def test_shipping_receipt_updates_timeline_and_trade_stats(
    send_notification, commerce_data
):
    order = paid_order(commerce_data)
    shipment = ship_order(
        order=order,
        seller=commerce_data["seller_one"],
        carrier="叠鱼快递",
        tracking_number="DY10001",
    )
    add_logistics_event(
        shipment=shipment,
        status=Shipment.Status.DELIVERED,
        description="快件已签收",
        location="上海",
    )
    completed = complete_order(
        order=order,
        actor=commerce_data["buyer"],
    )
    complete_order(order=completed, actor=commerce_data["buyer"])

    assert completed.status == Order.Status.COMPLETED
    assert shipment.events.count() == 2
    assert completed.status_logs.filter(to_status=Order.Status.COMPLETED).count() == 1
    commerce_data["buyer"].trade_stat.refresh_from_db()
    commerce_data["seller_one"].trade_stat.refresh_from_db()
    assert commerce_data["buyer"].trade_stat.bought_count == 1
    assert commerce_data["seller_one"].trade_stat.sold_count == 1
    assert commerce_data["seller_one"].trade_stat.sold_amount == Decimal("10.00")
    assert send_notification.call_count == 2


@patch("apps.commerce.services.send_notification")
@pytest.mark.django_db
def test_both_parties_review_once_and_credit_is_linked(
    send_notification, commerce_data
):
    order = paid_order(commerce_data)
    ship_order(
        order=order,
        seller=commerce_data["seller_one"],
        carrier="叠鱼快递",
        tracking_number="DY10002",
    )
    complete_order(order=order, actor=commerce_data["buyer"])

    buyer_review = review_trade(
        order=order,
        reviewer=commerce_data["buyer"],
        rating=5,
        content="描述真实",
    )
    seller_review = review_trade(
        order=order,
        reviewer=commerce_data["seller_one"],
        rating=1,
        content="沟通较差",
    )

    assert buyer_review.direction == TradeReview.Direction.BUYER_TO_SELLER
    assert seller_review.direction == TradeReview.Direction.SELLER_TO_BUYER
    assert commerce_data["seller_one"].credit_account.score == 102
    assert commerce_data["buyer"].credit_account.score == 98
    with pytest.raises(ValidationError, match="已经评价"):
        review_trade(order=order, reviewer=commerce_data["buyer"], rating=5)


@patch("apps.commerce.services.send_notification")
@pytest.mark.django_db
def test_auto_receive_and_web_fulfillment_actions(
    send_notification, commerce_data, client
):
    order = paid_order(commerce_data)
    client.force_login(commerce_data["seller_one"])
    shipped = client.post(
        reverse("commerce:order_ship", args=(order.number,)),
        {"carrier": "模拟物流", "tracking_number": "AUTO10001"},
    )
    assert shipped.status_code == 302
    order.refresh_from_db()
    order.auto_receive_at = timezone.now() - timedelta(seconds=1)
    order.save(update_fields=("auto_receive_at",))

    assert auto_receive_orders.run() == 1
    order.refresh_from_db()
    assert order.status == Order.Status.COMPLETED
