from unittest.mock import patch

import pytest
from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from django.urls import reverse

from apps.accounts.identity_crypto import decrypt_identity
from apps.accounts.models import (
    CreditEntry,
    IdentityVerification,
    ShippingAddress,
)
from apps.accounts.services import (
    adjust_credit,
    review_identity_verification,
    set_user_account_status,
)
from apps.catalog.models import Region

User = get_user_model()
PASSWORD = "Harness-test-password-2026"


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="market-user",
        email="market@example.com",
        password=PASSWORD,
    )


@pytest.fixture
def region(db):
    return Region.objects.create(code="440300", name="深圳市")


def document(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"identity-document", content_type="image/png")


@pytest.mark.django_db
def test_freezing_user_disables_authentication(user):
    set_user_account_status(user=user, status=User.AccountStatus.FROZEN)

    user.refresh_from_db()
    assert user.is_active is False
    assert authenticate(username=user.email, password=PASSWORD) is None


@pytest.mark.django_db
def test_identity_submission_encrypts_document_number(user, client: Client, tmp_path):
    client.force_login(user)
    with override_settings(MEDIA_ROOT=tmp_path):
        response = client.post(
            reverse("accounts:identity_verification"),
            {
                "real_name": "测试用户",
                "document_type": IdentityVerification.DocumentType.NATIONAL_ID,
                "document_number": "440300199001011234",
                "document_front": document("front.png"),
                "document_back": document("back.png"),
            },
        )

    assert response.status_code == 302
    verification = IdentityVerification.objects.get(user=user)
    assert verification.status == IdentityVerification.Status.PENDING
    assert "440300199001011234" not in verification.document_number_encrypted
    assert (
        decrypt_identity(verification.document_number_encrypted) == "440300199001011234"
    )
    assert verification.masked_document_number == "440********1234"


@patch("apps.notifications_center.services.send_notification")
@pytest.mark.django_db
def test_identity_review_requires_reason_and_notifies(
    send_notification, user, django_user_model
):
    reviewer = django_user_model.objects.create_superuser(
        username="reviewer", email="reviewer@example.com", password=PASSWORD
    )
    verification = IdentityVerification.objects.create(
        user=user,
        real_name="测试用户",
        document_number_encrypted="encrypted",
        document_number_hash="hash",
        document_front="identity/front.png",
        status=IdentityVerification.Status.PENDING,
    )

    with pytest.raises(ValidationError):
        review_identity_verification(
            verification=verification,
            reviewer=reviewer,
            approved=False,
        )

    reviewed = review_identity_verification(
        verification=verification,
        reviewer=reviewer,
        approved=False,
        rejection_reason="图片不清晰",
    )
    assert reviewed.status == IdentityVerification.Status.REJECTED
    assert reviewed.reviewed_by == reviewer
    assert reviewed.review_logs.filter(
        reviewer=reviewer, result=IdentityVerification.Status.REJECTED
    ).exists()
    send_notification.assert_called_once()


@pytest.mark.django_db
def test_address_web_flow_keeps_one_default_and_blocks_cross_user(
    user, region, client: Client
):
    other = User.objects.create_user(
        username="other", email="other@example.com", password=PASSWORD
    )
    foreign = ShippingAddress.objects.create(
        user=other,
        recipient_name="其他用户",
        phone="13800138000",
        region=region,
        detail="其他地址",
        is_default=True,
    )
    client.force_login(user)
    first = client.post(
        reverse("accounts:address_create"),
        {
            "recipient_name": "张三",
            "phone": "13900139000",
            "region": region.pk,
            "detail": "科技园一号",
            "postal_code": "518000",
        },
    )
    second = client.post(
        reverse("accounts:address_create"),
        {
            "recipient_name": "李四",
            "phone": "13700137000",
            "region": region.pk,
            "detail": "科技园二号",
            "is_default": "on",
        },
    )

    assert first.status_code == second.status_code == 302
    assert user.shipping_addresses.count() == 2
    assert user.shipping_addresses.filter(is_default=True).count() == 1
    assert (
        client.post(reverse("accounts:address_delete", args=(foreign.pk,))).status_code
        == 404
    )


@pytest.mark.django_db
def test_credit_adjustment_is_atomic_and_ledger_is_immutable(user):
    entry = adjust_credit(
        user=user,
        delta=-10,
        source=CreditEntry.Source.ADMIN,
        reason="测试调整",
    )

    assert entry.balance == 90
    assert entry.account.entries.count() == 2
    entry.reason = "试图修改"
    with pytest.raises(ValidationError):
        entry.save()
    with pytest.raises(ValidationError):
        entry.delete()
    with pytest.raises(ValidationError):
        adjust_credit(
            user=user,
            delta=-100,
            source=CreditEntry.Source.ADMIN,
            reason="不能低于零",
        )
    entry.account.refresh_from_db()
    assert entry.account.score == 90


@pytest.mark.django_db
def test_credit_center_creates_initial_profile(user, client: Client):
    client.force_login(user)

    response = client.get(reverse("accounts:credit_center"))

    assert response.status_code == 200
    assert "信用分 100" in response.content.decode()
    assert user.credit_account.entries.filter(
        source=CreditEntry.Source.INITIAL, balance=100
    ).exists()
