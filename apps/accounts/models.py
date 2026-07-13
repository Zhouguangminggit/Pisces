import uuid
from decimal import Decimal
from pathlib import Path
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.models import (
    AbstractUser,
)
from django.contrib.auth.models import (
    UserManager as DjangoUserManager,
)
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


class UserManager(DjangoUserManager["User"]):
    """Typed extension point for account creation rules."""


def avatar_upload_to(instance: "User", filename: str) -> str:
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"avatars/{instance.pk}/{uuid.uuid4().hex}{extension}"


class User(AbstractUser):
    class AccountStatus(models.TextChoices):
        NORMAL = "normal", "正常"
        FROZEN = "frozen", "冻结"
        DEACTIVATED = "deactivated", "已注销"

    nickname = models.CharField("昵称", max_length=50, blank=True)
    avatar = models.ImageField("头像", upload_to=avatar_upload_to, blank=True)
    email = models.EmailField("邮箱", unique=True)
    phone = models.CharField(
        "手机号", max_length=20, unique=True, null=True, blank=True
    )
    phone_verified = models.BooleanField("手机号已验证", default=False)
    account_status = models.CharField(
        "业务状态",
        max_length=20,
        choices=AccountStatus.choices,
        default=AccountStatus.NORMAL,
        db_index=True,
    )

    objects: ClassVar[UserManager] = UserManager()

    @property
    def display_name(self) -> str:
        if self.nickname.strip():
            return self.nickname.strip()
        if self.phone and self.username.startswith("mobile_"):
            return f"{self.phone[:3]}****{self.phone[-4:]}"
        return self.username

    def __str__(self) -> str:
        return self.display_name


def identity_document_upload_to(instance: "IdentityVerification", filename: str) -> str:
    extension = Path(filename).suffix.lower()
    return f"identity/{instance.user_id}/{uuid.uuid4().hex}{extension}"


class IdentityVerification(models.Model):
    class DocumentType(models.TextChoices):
        NATIONAL_ID = "national_id", "居民身份证"
        PASSPORT = "passport", "护照"

    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="identity_verification",
        on_delete=models.CASCADE,
    )
    real_name = models.CharField("真实姓名", max_length=100)
    document_type = models.CharField(
        "证件类型",
        max_length=20,
        choices=DocumentType.choices,
        default=DocumentType.NATIONAL_ID,
    )
    document_number_encrypted = models.TextField("加密证件号")
    document_number_hash = models.CharField("证件号摘要", max_length=64, unique=True)
    document_front = models.FileField(
        "证件正面",
        upload_to=identity_document_upload_to,
        validators=[FileExtensionValidator(("jpg", "jpeg", "png", "webp", "pdf"))],
    )
    document_back = models.FileField(
        "证件反面",
        upload_to=identity_document_upload_to,
        blank=True,
        validators=[FileExtensionValidator(("jpg", "jpeg", "png", "webp", "pdf"))],
    )
    status = models.CharField(
        "审核状态",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    rejection_reason = models.CharField("拒绝原因", max_length=500, blank=True)
    submitted_at = models.DateTimeField("提交时间", null=True, blank=True)
    reviewed_at = models.DateTimeField("审核时间", null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="审核人",
        related_name="reviewed_identity_verifications",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        verbose_name = "实名认证"
        verbose_name_plural = "实名认证"

    def __str__(self) -> str:
        return f"{self.user.display_name} - {self.get_status_display()}"

    @property
    def masked_document_number(self) -> str:
        from .identity_crypto import decrypt_identity

        value = decrypt_identity(self.document_number_encrypted)
        if len(value) <= 7:
            return f"{value[:1]}***{value[-1:]}"
        return f"{value[:3]}********{value[-4:]}"


class IdentityReviewLog(models.Model):
    verification = models.ForeignKey(
        IdentityVerification,
        verbose_name="实名认证",
        related_name="review_logs",
        on_delete=models.PROTECT,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="审核人",
        related_name="identity_review_logs",
        on_delete=models.PROTECT,
    )
    result = models.CharField(
        "审核结果",
        max_length=20,
        choices=IdentityVerification.Status.choices,
    )
    reason = models.CharField("审核说明", max_length=500, blank=True)
    created_at = models.DateTimeField("审核时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "实名审核记录"
        verbose_name_plural = "实名审核记录"

    def __str__(self) -> str:
        return f"{self.verification.user.display_name} - {self.get_result_display()}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("实名审核记录不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("实名审核记录不可删除。")


class ShippingAddress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="shipping_addresses",
        on_delete=models.CASCADE,
    )
    recipient_name = models.CharField("收件人", max_length=50)
    phone = models.CharField("联系电话", max_length=20)
    region = models.ForeignKey(
        "catalog.Region",
        verbose_name="地区",
        related_name="shipping_addresses",
        on_delete=models.PROTECT,
    )
    detail = models.CharField("详细地址", max_length=255)
    postal_code = models.CharField("邮政编码", max_length=12, blank=True)
    is_default = models.BooleanField("默认地址", default=False)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("-is_default", "-updated_at")
        verbose_name = "收货地址"
        verbose_name_plural = "收货地址"
        constraints = [
            models.UniqueConstraint(
                fields=("user",),
                condition=models.Q(is_default=True),
                name="accounts_one_default_address_per_user",
            )
        ]
        indexes = [models.Index(fields=("user", "is_default"))]

    def __str__(self) -> str:
        return f"{self.recipient_name} - {self.region}{self.detail}"


class CreditAccount(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="credit_account",
        on_delete=models.CASCADE,
    )
    score = models.IntegerField("信用分", default=100)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "信用账户"
        verbose_name_plural = "信用账户"
        constraints = [
            models.CheckConstraint(
                check=models.Q(score__gte=0), name="accounts_credit_score_nonnegative"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.display_name}: {self.score}"


class CreditEntry(models.Model):
    class Source(models.TextChoices):
        INITIAL = "initial", "初始信用"
        REVIEW = "review", "交易评价"
        VIOLATION = "violation", "违规处理"
        DISPUTE = "dispute", "纠纷处理"
        ADMIN = "admin", "后台调整"

    account = models.ForeignKey(
        CreditAccount,
        verbose_name="信用账户",
        related_name="entries",
        on_delete=models.PROTECT,
    )
    delta = models.IntegerField("变动分值")
    balance = models.PositiveIntegerField("变动后分值")
    source = models.CharField("来源", max_length=20, choices=Source.choices)
    reason = models.CharField("原因", max_length=255)
    reference = models.CharField("业务引用", max_length=100, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="操作人",
        related_name="created_credit_entries",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "信用流水"
        verbose_name_plural = "信用流水"
        indexes = [models.Index(fields=("account", "created_at"))]

    def __str__(self) -> str:
        return f"{self.account.user.display_name}: {self.delta:+d}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("信用流水不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("信用流水不可删除。")


class UserTradeStat(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="trade_stat",
        on_delete=models.CASCADE,
    )
    bought_count = models.PositiveIntegerField("买入数量", default=0)
    sold_count = models.PositiveIntegerField("卖出数量", default=0)
    bought_amount = models.DecimalField(
        "买入金额", max_digits=14, decimal_places=2, default=Decimal("0")
    )
    sold_amount = models.DecimalField(
        "卖出金额", max_digits=14, decimal_places=2, default=Decimal("0")
    )
    positive_reviews = models.PositiveIntegerField("好评数", default=0)
    review_count = models.PositiveIntegerField("评价数", default=0)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "用户交易统计"
        verbose_name_plural = "用户交易统计"

    def __str__(self) -> str:
        return self.user.display_name

    @property
    def positive_rate(self) -> int:
        if not self.review_count:
            return 0
        return round(self.positive_reviews * 100 / self.review_count)
