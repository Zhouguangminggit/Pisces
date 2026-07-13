import hashlib
import secrets
from dataclasses import dataclass
from enum import Enum
from functools import partial

from django.conf import settings
from django.core.cache import caches
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from .identity_crypto import encrypt_identity, identity_hash
from .models import (
    CreditAccount,
    CreditEntry,
    IdentityReviewLog,
    IdentityVerification,
    ShippingAddress,
    UserTradeStat,
)


class VerificationPurpose(str, Enum):
    PHONE_REGISTER = "phone_register"
    PASSWORD_RESET = "password_reset"


class VerificationError(ValueError):
    pass


class VerificationRateLimited(VerificationError):
    pass


@dataclass(frozen=True)
class VerificationResult:
    accepted: bool
    message: str


def _normalize_target(purpose: VerificationPurpose, target: str) -> str:
    value = target.strip()
    return value.lower() if purpose == VerificationPurpose.PASSWORD_RESET else value


def _key(purpose: VerificationPurpose, target: str) -> str:
    digest = hashlib.sha256(_normalize_target(purpose, target).encode()).hexdigest()
    return f"auth-code:{purpose.value}:{digest}"


def _fixed_code(purpose: VerificationPurpose) -> str:
    if purpose == VerificationPurpose.PHONE_REGISTER:
        return settings.AUTH_FIXED_SMS_CODE
    return settings.AUTH_FIXED_EMAIL_CODE


def request_verification_code(
    purpose: VerificationPurpose, target: str, code: str | None = None
) -> VerificationResult:
    if not settings.USE_THIRD_PARTY_SERVICES:
        return VerificationResult(True, "验证码已生成，请使用当前环境配置的固定验证码")

    cache = caches["verification"]
    key = _key(purpose, target)
    if cache.get(f"{key}:cooldown"):
        raise VerificationRateLimited("发送过于频繁，请稍后重试")

    code = code or f"{secrets.randbelow(1_000_000):06d}"
    cache.set(key, {"code": code, "attempts": 0}, settings.AUTH_CODE_TTL)
    cache.set(f"{key}:cooldown", True, settings.AUTH_CODE_COOLDOWN)

    from .tasks import send_verification_code

    send_verification_code.delay(purpose.value, _normalize_target(purpose, target))
    return VerificationResult(True, "验证码已发送")


def get_pending_code(purpose: VerificationPurpose, target: str) -> str | None:
    if not settings.USE_THIRD_PARTY_SERVICES:
        return None
    payload = caches["verification"].get(_key(purpose, target))
    if not isinstance(payload, dict):
        return None
    code = payload.get("code")
    return code if isinstance(code, str) else None


def verify_code(purpose: VerificationPurpose, target: str, code: str) -> bool:
    if not settings.USE_THIRD_PARTY_SERVICES:
        return constant_time_compare(code.strip(), _fixed_code(purpose))

    cache = caches["verification"]
    key = _key(purpose, target)
    payload = cache.get(key)
    if not isinstance(payload, dict):
        return False
    attempts = int(payload.get("attempts", 0)) + 1
    expected = str(payload.get("code", ""))
    if constant_time_compare(code.strip(), expected):
        cache.delete(key)
        return True
    if attempts >= settings.AUTH_CODE_MAX_ATTEMPTS:
        cache.delete(key)
    else:
        payload["attempts"] = attempts
        cache.set(key, payload, settings.AUTH_CODE_TTL)
    return False


@transaction.atomic
def set_user_account_status(*, user, status: str) -> None:
    valid = {choice for choice, _ in user.AccountStatus.choices}
    if status not in valid:
        raise ValidationError("无效的用户状态。")
    user.account_status = status
    user.is_active = status == user.AccountStatus.NORMAL
    user.save(update_fields=("account_status", "is_active"))


@transaction.atomic
def submit_identity_verification(
    *,
    user,
    real_name: str,
    document_type: str,
    document_number: str,
    document_front,
    document_back=None,
) -> IdentityVerification:
    verification, created = (
        IdentityVerification.objects.select_for_update().get_or_create(
            user=user,
            defaults={
                "real_name": real_name,
                "document_type": document_type,
                "document_number_encrypted": encrypt_identity(document_number),
                "document_number_hash": identity_hash(document_number),
                "document_front": document_front,
            },
        )
    )
    if verification.status == IdentityVerification.Status.APPROVED:
        raise ValidationError("已通过实名认证，不能重复提交。")
    old_front = "" if created else verification.document_front.name
    old_back = "" if created else verification.document_back.name
    verification.real_name = real_name
    verification.document_type = document_type
    verification.document_number_encrypted = encrypt_identity(document_number)
    verification.document_number_hash = identity_hash(document_number)
    verification.document_front = document_front
    if document_back:
        verification.document_back = document_back
    verification.status = IdentityVerification.Status.PENDING
    verification.rejection_reason = ""
    verification.submitted_at = timezone.now()
    verification.reviewed_at = None
    verification.reviewed_by = None
    verification.save()
    storage = verification.document_front.storage
    retained = {verification.document_front.name, verification.document_back.name}
    for old_name in {old_front, old_back} - retained - {""}:
        transaction.on_commit(partial(storage.delete, old_name))
    return verification


@transaction.atomic
def review_identity_verification(
    *,
    verification: IdentityVerification,
    reviewer,
    approved: bool,
    rejection_reason: str = "",
) -> IdentityVerification:
    verification = IdentityVerification.objects.select_for_update().get(
        pk=verification.pk
    )
    if verification.status != IdentityVerification.Status.PENDING:
        raise ValidationError("只有待审核的实名认证可以处理。")
    if not approved and not rejection_reason.strip():
        raise ValidationError("拒绝实名认证时必须填写原因。")
    verification.status = (
        IdentityVerification.Status.APPROVED
        if approved
        else IdentityVerification.Status.REJECTED
    )
    verification.rejection_reason = "" if approved else rejection_reason.strip()
    verification.reviewed_at = timezone.now()
    verification.reviewed_by = reviewer
    verification.save(
        update_fields=(
            "status",
            "rejection_reason",
            "reviewed_at",
            "reviewed_by",
            "updated_at",
        )
    )
    IdentityReviewLog.objects.create(
        verification=verification,
        reviewer=reviewer,
        result=verification.status,
        reason=verification.rejection_reason,
    )
    from apps.notifications_center.services import send_notification

    send_notification(
        actor=reviewer,
        recipients=verification.user,
        title="实名认证审核已通过" if approved else "实名认证审核未通过",
        body=verification.rejection_reason,
        target_path="/accounts/identity/",
        action_object=verification,
    )
    return verification


@transaction.atomic
def save_shipping_address(*, address: ShippingAddress) -> ShippingAddress:
    if address.is_default:
        ShippingAddress.objects.filter(user=address.user, is_default=True).exclude(
            pk=address.pk
        ).update(is_default=False)
    address.save()
    if not ShippingAddress.objects.filter(user=address.user, is_default=True).exists():
        address.is_default = True
        address.save(update_fields=("is_default", "updated_at"))
    return address


@transaction.atomic
def delete_shipping_address(*, address: ShippingAddress) -> None:
    user = address.user
    was_default = address.is_default
    address.delete()
    if was_default:
        replacement = ShippingAddress.objects.filter(user=user).first()
        if replacement:
            replacement.is_default = True
            replacement.save(update_fields=("is_default", "updated_at"))


@transaction.atomic
def adjust_credit(
    *,
    user,
    delta: int,
    source: str,
    reason: str,
    created_by=None,
    reference: str = "",
) -> CreditEntry:
    if not delta:
        raise ValidationError("信用分变动不能为 0。")
    account, created = CreditAccount.objects.get_or_create(user=user)
    account = CreditAccount.objects.select_for_update().get(pk=account.pk)
    if created:
        CreditEntry.objects.create(
            account=account,
            delta=100,
            balance=100,
            source=CreditEntry.Source.INITIAL,
            reason="注册初始信用分",
        )
    new_score = account.score + delta
    if new_score < 0:
        raise ValidationError("信用分不能低于 0。")
    account.score = new_score
    account.save(update_fields=("score", "updated_at"))
    return CreditEntry.objects.create(
        account=account,
        delta=delta,
        balance=new_score,
        source=source,
        reason=reason.strip(),
        reference=reference,
        created_by=created_by,
    )


def ensure_user_trade_profile(user) -> tuple[CreditAccount, UserTradeStat]:
    credit, credit_created = CreditAccount.objects.get_or_create(user=user)
    if credit_created:
        CreditEntry.objects.create(
            account=credit,
            delta=100,
            balance=100,
            source=CreditEntry.Source.INITIAL,
            reason="注册初始信用分",
        )
    trade_stat, _ = UserTradeStat.objects.get_or_create(user=user)
    return credit, trade_stat
