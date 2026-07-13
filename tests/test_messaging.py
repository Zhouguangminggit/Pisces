import base64
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CreditAccount
from apps.after_sales.models import RefundRequest
from apps.catalog.models import Category, DefectLevel, Region
from apps.commerce.models import CheckoutBatch, Order
from apps.messaging.models import Message, Report, UserBlock
from apps.messaging.services import (
    can_access_conversation,
    conversation_unread_count,
    handle_report,
    mark_conversation_read,
    send_message,
    start_order_conversation,
    start_product_conversation,
    submit_report,
    toggle_block,
)
from apps.products.models import Product

User = get_user_model()
PASSWORD = "Messaging-test-password-2026"


@pytest.fixture
def messaging_data(db):
    buyer = User.objects.create_user(
        username="message-buyer",
        email="message-buyer@example.com",
        password=PASSWORD,
    )
    seller = User.objects.create_user(
        username="message-seller",
        email="message-seller@example.com",
        password=PASSWORD,
    )
    stranger = User.objects.create_user(
        username="message-stranger",
        email="message-stranger@example.com",
        password=PASSWORD,
    )
    root = Category.objects.create(name="私信数码", slug="messaging-digital")
    category = Category.objects.create(
        name="私信旧手机", slug="messaging-phone", parent=root
    )
    defect = DefectLevel.objects.create(
        code="messaging-defect", name="私信瑕疵", description="边框磨损"
    )
    region = Region.objects.create(code="110100", name="北京市")
    product = Product.objects.create(
        seller=seller,
        category=category,
        defect_level=defect,
        region=region,
        title="可咨询的旧手机",
        description="私信测试商品",
        defect_description="边框磨损",
        functional_status="功能正常",
        usage_history="多人使用",
        transfer_count=3,
        price=Decimal("8"),
        original_price=Decimal("100"),
        purchase_channel="测试",
        status=Product.Status.ON_SALE,
        published_at=timezone.now(),
    )
    batch = CheckoutBatch.objects.create(
        buyer=buyer,
        status=CheckoutBatch.Status.PAID,
        product_amount=Decimal("8"),
        shipping_amount=Decimal("5"),
        total_amount=Decimal("13"),
        address_snapshot={},
        notice_version="message-v1",
        notice_content="测试须知",
        notice_confirmed_at=timezone.now(),
        expires_at=timezone.now() + timedelta(minutes=30),
        paid_at=timezone.now(),
    )
    order = Order.objects.create(
        batch=batch,
        buyer=buyer,
        seller=seller,
        status=Order.Status.PENDING_SHIPMENT,
        product_amount=Decimal("8"),
        shipping_amount=Decimal("5"),
        total_amount=Decimal("13"),
        address_snapshot={},
        shipping_method=Product.ShippingMethod.DELIVERY,
        expires_at=batch.expires_at,
        paid_at=batch.paid_at,
    )
    return {
        "buyer": buyer,
        "seller": seller,
        "stranger": stranger,
        "product": product,
        "order": order,
    }


@pytest.mark.django_db
def test_product_conversation_is_unique_and_rejects_self_or_frozen(messaging_data):
    first = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    second = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    assert first.pk == second.pk
    assert first.members.count() == 2

    with pytest.raises(ValidationError, match="自己"):
        start_product_conversation(
            product=messaging_data["product"], initiator=messaging_data["seller"]
        )
    messaging_data["buyer"].account_status = User.AccountStatus.FROZEN
    messaging_data["buyer"].save(update_fields=("account_status",))
    with pytest.raises(ValidationError, match="账号状态"):
        start_product_conversation(
            product=messaging_data["product"], initiator=messaging_data["buyer"]
        )


@pytest.mark.django_db
def test_text_message_unread_and_read_cursor(messaging_data):
    conversation = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    message = send_message(
        conversation=conversation,
        sender=messaging_data["buyer"],
        text="请问电池健康度是多少？",
    )
    assert message.kind == Message.Kind.TEXT
    assert (
        conversation_unread_count(
            conversation=conversation, user=messaging_data["seller"]
        )
        == 1
    )
    mark_conversation_read(
        conversation=conversation,
        user=messaging_data["seller"],
        through_message_id=message.pk,
    )
    assert (
        conversation_unread_count(
            conversation=conversation, user=messaging_data["seller"]
        )
        == 0
    )


@pytest.mark.django_db
def test_block_stops_both_sides_from_sending(messaging_data):
    conversation = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    assert (
        toggle_block(blocker=messaging_data["buyer"], blocked=messaging_data["seller"])
        is True
    )
    assert UserBlock.objects.count() == 1
    with pytest.raises(ValidationError, match="拉黑"):
        send_message(
            conversation=conversation,
            sender=messaging_data["seller"],
            text="这条消息不能发送",
        )


@pytest.mark.django_db
def test_report_resolution_can_take_down_product_and_penalize_credit(messaging_data):
    conversation = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    offending = send_message(
        conversation=conversation,
        sender=messaging_data["seller"],
        text="请加外部联系方式付款",
    )
    report = submit_report(
        conversation=conversation,
        reporter=messaging_data["buyer"],
        reason="off_platform",
        details="卖家诱导站外付款",
        message=offending,
    )
    operator = User.objects.create_user(
        username="message-operator",
        email="message-operator@example.com",
        password=PASSWORD,
        is_staff=True,
    )
    operator.user_permissions.add(
        Permission.objects.get(
            content_type__app_label="messaging", codename="change_report"
        )
    )
    handle_report(
        report=report,
        operator=operator,
        upheld=True,
        resolution="核实存在诱导站外交易",
        take_down_product=True,
        credit_penalty=5,
    )
    report.refresh_from_db()
    messaging_data["product"].refresh_from_db()
    assert report.status == Report.Status.UPHELD
    assert messaging_data["product"].status == Product.Status.VIOLATION
    assert CreditAccount.objects.get(user=messaging_data["seller"]).score == 95


@pytest.mark.django_db
def test_after_sale_staff_can_read_order_conversation_evidence(messaging_data):
    conversation = start_order_conversation(
        order=messaging_data["order"], initiator=messaging_data["buyer"]
    )
    RefundRequest.objects.create(
        order=messaging_data["order"],
        buyer=messaging_data["buyer"],
        seller=messaging_data["seller"],
        previous_order_status=Order.Status.PENDING_SHIPMENT,
        reason="沟通证据测试",
        refund_amount=messaging_data["order"].total_amount,
    )
    staff = User.objects.create_user(
        username="after-sale-evidence-staff",
        email="after-sale-evidence@example.com",
        password=PASSWORD,
        is_staff=True,
    )
    staff.user_permissions.add(
        Permission.objects.get(
            content_type__app_label="after_sales",
            codename="view_refundrequest",
        )
    )
    assert can_access_conversation(conversation=conversation, user=staff) is True
    assert (
        can_access_conversation(
            conversation=conversation, user=messaging_data["stranger"]
        )
        is False
    )


@pytest.mark.django_db
def test_web_start_poll_and_cross_user_isolation(client, messaging_data):
    client.force_login(messaging_data["buyer"])
    response = client.post(
        reverse(
            "messaging:start_product",
            kwargs={"product_id": messaging_data["product"].pk},
        )
    )
    assert response.status_code == 302
    conversation = messaging_data["buyer"].conversation_memberships.get().conversation
    send_response = client.post(
        reverse("messaging:message_send", kwargs={"number": conversation.number}),
        {"text": "网页私信测试"},
    )
    assert send_response.status_code == 302
    poll = client.get(
        reverse("messaging:message_poll", kwargs={"number": conversation.number}),
        {"after": 0},
    )
    assert poll.status_code == 200
    assert poll.json()["messages"][0]["text"] == "网页私信测试"

    client.force_login(messaging_data["stranger"])
    assert (
        client.get(
            reverse(
                "messaging:conversation_detail",
                kwargs={"number": conversation.number},
            )
        ).status_code
        == 404
    )


@pytest.mark.django_db
def test_web_accepts_valid_image_and_rejects_oversize(client, messaging_data):
    client.force_login(messaging_data["buyer"])
    conversation = start_product_conversation(
        product=messaging_data["product"], initiator=messaging_data["buyer"]
    )
    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
        "YAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    )
    response = client.post(
        reverse("messaging:message_send", kwargs={"number": conversation.number}),
        {"image": SimpleUploadedFile("proof.png", png, content_type="image/png")},
    )
    assert response.status_code == 302
    assert conversation.messages.get().kind == Message.Kind.IMAGE

    response = client.post(
        reverse("messaging:message_send", kwargs={"number": conversation.number}),
        {
            "image": SimpleUploadedFile(
                "large.png",
                png + b"x" * (10 * 1024 * 1024),
                content_type="image/png",
            )
        },
    )
    assert response.status_code == 302
    assert conversation.messages.count() == 1
