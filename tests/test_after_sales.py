from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ShippingAddress, UserTradeStat
from apps.after_sales.models import Appeal, RefundRequest, RefundTransaction
from apps.after_sales.services import (
    appeal_refund,
    apply_refund,
    execute_refund,
    platform_decide,
    refund_statistics,
    seller_decide,
)
from apps.catalog.models import Category, DefectLevel, Region
from apps.commerce.models import CheckoutBatch, Order, Payment
from apps.commerce.services import (
    complete_order,
    create_checkout,
    create_payment,
    handle_payment_callback,
)
from apps.platform_settings.models import PlatformSetting, PurchaseNotice
from apps.products.models import Product

User = get_user_model()
PASSWORD = "After-sale-test-password-2026"


@pytest.fixture
def after_sale_data(db):
    buyer = User.objects.create_user(
        username="refund-buyer", email="refund-buyer@example.com", password=PASSWORD
    )
    seller = User.objects.create_user(
        username="refund-seller", email="refund-seller@example.com", password=PASSWORD
    )
    root = Category.objects.create(name="售后数码", slug="after-sale-digital")
    category = Category.objects.create(
        name="售后旧手机", slug="after-sale-phone", parent=root
    )
    defect = DefectLevel.objects.create(
        code="after-sale-obvious", name="售后明显瑕疵", description="明显划痕"
    )
    region = Region.objects.create(code="440300", name="深圳市")
    address = ShippingAddress.objects.create(
        user=buyer,
        recipient_name="退款买家",
        phone="13800138000",
        region=region,
        detail="售后测试路 1 号",
        is_default=True,
    )
    PlatformSetting.objects.create(
        site_name="叠鱼", default_shipping_fee=Decimal("5"), after_sale_days=7
    )
    PurchaseNotice.objects.create(
        version="after-sale-v1",
        title="测试须知",
        content="支持时限内仅退款。",
        is_active=True,
    )
    product = Product.objects.create(
        seller=seller,
        category=category,
        defect_level=defect,
        region=region,
        title="售后测试旧手机",
        description="用于退款测试",
        defect_description="边框划痕",
        functional_status="功能正常",
        usage_history="多人使用",
        transfer_count=3,
        price=Decimal("10"),
        original_price=Decimal("100"),
        purchase_channel="测试",
        status=Product.Status.ON_SALE,
        published_at=timezone.now(),
    )
    batch = create_checkout(
        buyer=buyer,
        product_ids=[product.pk],
        address=address,
        notice_confirmed=True,
    )
    payment, _ = create_payment(
        batch=batch, buyer=buyer, provider=Payment.Provider.MOCK_ALIPAY
    )
    handle_payment_callback(
        provider=payment.provider,
        payload={
            "token": settings.MOCK_PAYMENT_CALLBACK_TOKEN,
            "event_id": "after-sale-paid-event",
            "payment_number": payment.number,
            "transaction_id": "after-sale-transaction",
            "amount": str(payment.amount),
            "status": "succeeded",
        },
    )
    order = batch.orders.get()
    return {
        "buyer": buyer,
        "seller": seller,
        "product": product,
        "batch": batch,
        "payment": payment,
        "order": order,
    }


def evidence(name="evidence.jpg"):
    return SimpleUploadedFile(name, b"fake-image", content_type="image/jpeg")


@patch("apps.after_sales.services.send_notification")
@pytest.mark.django_db
def test_buyer_applies_and_seller_rejects_then_buyer_appeals(
    send_notification, after_sale_data
):
    order = after_sale_data["order"]
    refund = apply_refund(
        order=order,
        buyer=after_sale_data["buyer"],
        reason="商品实际瑕疵与描述不符",
        evidence_files=[evidence()],
    )
    order.refresh_from_db()
    assert order.status == Order.Status.AFTER_SALE
    assert refund.evidence.count() == 1

    seller_decide(
        refund=refund,
        seller=after_sale_data["seller"],
        approve=False,
        response="实物图已展示该划痕",
    )
    order.refresh_from_db()
    refund.refresh_from_db()
    assert refund.status == RefundRequest.Status.SELLER_REJECTED
    assert order.status == Order.Status.PENDING_SHIPMENT

    appeal_refund(
        refund=refund,
        buyer=after_sale_data["buyer"],
        reason="申请平台核对图片和描述",
    )
    order.refresh_from_db()
    refund.refresh_from_db()
    assert refund.status == RefundRequest.Status.PLATFORM_REVIEW
    assert order.status == Order.Status.AFTER_SALE
    assert Appeal.objects.filter(refund_request=refund).exists()
    assert send_notification.call_count == 3


@patch("apps.after_sales.services.send_notification")
@pytest.mark.django_db
def test_seller_approval_refunds_idempotently_and_keeps_product_sold(
    send_notification, after_sale_data
):
    refund = apply_refund(
        order=after_sale_data["order"],
        buyer=after_sale_data["buyer"],
        reason="无法正常开机",
        evidence_files=[evidence()],
    )
    seller_decide(
        refund=refund,
        seller=after_sale_data["seller"],
        approve=True,
        response="确认问题，同意退款",
    )
    execute_refund(
        refund=refund,
        actor=after_sale_data["seller"],
        decision_note="重复调用",
    )

    refund.refresh_from_db()
    after_sale_data["order"].refresh_from_db()
    after_sale_data["payment"].refresh_from_db()
    after_sale_data["batch"].refresh_from_db()
    after_sale_data["product"].refresh_from_db()
    assert refund.status == RefundRequest.Status.REFUNDED
    assert after_sale_data["order"].status == Order.Status.REFUNDED
    assert after_sale_data["payment"].status == Payment.Status.REFUNDED
    assert after_sale_data["payment"].refunded_amount == Decimal("15")
    assert after_sale_data["batch"].status == CheckoutBatch.Status.REFUNDED
    assert after_sale_data["product"].status == Product.Status.SOLD
    assert RefundTransaction.objects.filter(refund_request=refund).count() == 1


@patch("apps.after_sales.services.send_notification")
@pytest.mark.django_db
def test_refund_reverses_completed_trade_statistics(send_notification, after_sale_data):
    order = after_sale_data["order"]
    order.status = Order.Status.PENDING_RECEIPT
    order.save(update_fields=("status",))
    complete_order(order=order, actor=after_sale_data["buyer"])
    buyer_stat = UserTradeStat.objects.get(user=after_sale_data["buyer"])
    assert buyer_stat.bought_count == 1

    refund = apply_refund(
        order=order,
        buyer=after_sale_data["buyer"],
        reason="签收后发现隐藏故障",
        evidence_files=[evidence()],
    )
    seller_decide(
        refund=refund,
        seller=after_sale_data["seller"],
        approve=True,
        response="确认隐藏故障",
    )
    buyer_stat.refresh_from_db()
    seller_stat = UserTradeStat.objects.get(user=after_sale_data["seller"])
    refund.refresh_from_db()
    assert buyer_stat.bought_count == 0
    assert seller_stat.sold_count == 0
    assert refund.stats_reversed is True


@patch("apps.after_sales.services.send_notification")
@pytest.mark.django_db
def test_platform_can_reject_appealed_refund(send_notification, after_sale_data):
    refund = apply_refund(
        order=after_sale_data["order"],
        buyer=after_sale_data["buyer"],
        reason="争议退款",
        evidence_files=[evidence()],
    )
    seller_decide(
        refund=refund,
        seller=after_sale_data["seller"],
        approve=False,
        response="不同意",
    )
    appeal_refund(
        refund=refund,
        buyer=after_sale_data["buyer"],
        reason="请平台介入",
    )
    operator = User.objects.create_user(
        username="after-sale-operator",
        email="after-sale-operator@example.com",
        password=PASSWORD,
        is_staff=True,
    )
    operator.user_permissions.add(
        Permission.objects.get(
            content_type__app_label="after_sales", codename="change_refundrequest"
        )
    )
    platform_decide(
        refund=refund,
        operator=operator,
        approve=False,
        reason="证据不足，维持卖家处理结果",
    )
    refund.refresh_from_db()
    after_sale_data["order"].refresh_from_db()
    assert refund.status == RefundRequest.Status.CLOSED
    assert after_sale_data["order"].status == Order.Status.PENDING_SHIPMENT
    assert refund_statistics()["total"] == 1


@pytest.mark.django_db
def test_after_sale_web_is_user_isolated(client, after_sale_data):
    client.force_login(after_sale_data["buyer"])
    response = client.post(
        reverse(
            "after_sales:refund_apply",
            kwargs={"order_number": after_sale_data["order"].number},
        ),
        {
            "reason": "网页提交退款",
            "evidence": evidence(),
        },
    )
    assert response.status_code == 302
    refund = RefundRequest.objects.get(order=after_sale_data["order"])
    assert (
        client.get(
            reverse("after_sales:refund_detail", kwargs={"number": refund.number})
        ).status_code
        == 200
    )

    stranger = User.objects.create_user(
        username="refund-stranger",
        email="refund-stranger@example.com",
        password=PASSWORD,
    )
    client.force_login(stranger)
    assert (
        client.get(
            reverse("after_sales:refund_detail", kwargs={"number": refund.number})
        ).status_code
        == 404
    )


@pytest.mark.django_db
def test_refund_rejects_wrong_user_and_expired_window(after_sale_data):
    with pytest.raises(ValidationError, match="只有订单买家"):
        apply_refund(
            order=after_sale_data["order"],
            buyer=after_sale_data["seller"],
            reason="越权申请",
            evidence_files=[evidence()],
        )
    order = after_sale_data["order"]
    order.paid_at = timezone.now() - timedelta(days=8)
    order.save(update_fields=("paid_at",))
    with pytest.raises(ValidationError, match="超过售后申请期限"):
        apply_refund(
            order=order,
            buyer=after_sale_data["buyer"],
            reason="超期申请",
            evidence_files=[evidence()],
        )
