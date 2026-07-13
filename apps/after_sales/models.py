import secrets
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def after_sale_number() -> str:
    from django.utils import timezone

    return f"AS{timezone.now():%Y%m%d%H%M%S}{secrets.token_hex(4).upper()}"


def evidence_upload_to(instance: "RefundEvidence", filename: str) -> str:
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"after_sales/{instance.refund_request.buyer_id}/{instance.refund_request_id}/{uuid.uuid4().hex}{extension}"


class RefundRequest(models.Model):
    class Status(models.TextChoices):
        PENDING_SELLER = "pending_seller", "等待卖家处理"
        SELLER_REJECTED = "seller_rejected", "卖家已拒绝"
        PLATFORM_REVIEW = "platform_review", "平台介入中"
        APPROVED = "approved", "已同意"
        REFUNDED = "refunded", "已退款"
        CLOSED = "closed", "已关闭"

    number = models.CharField(
        "售后单号",
        max_length=40,
        unique=True,
        default=after_sale_number,
        editable=False,
    )
    order = models.OneToOneField(
        "commerce.Order",
        verbose_name="订单",
        related_name="refund_request",
        on_delete=models.PROTECT,
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="买家",
        related_name="refund_requests",
        on_delete=models.PROTECT,
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="卖家",
        related_name="received_refund_requests",
        on_delete=models.PROTECT,
    )
    status = models.CharField(
        "状态",
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_SELLER,
        db_index=True,
    )
    previous_order_status = models.CharField("申请前订单状态", max_length=30)
    reason = models.CharField("退款原因", max_length=1000)
    refund_amount = models.DecimalField("退款金额", max_digits=14, decimal_places=2)
    seller_response = models.CharField("卖家处理说明", max_length=1000, blank=True)
    platform_decision = models.CharField("平台处理说明", max_length=1000, blank=True)
    applied_at = models.DateTimeField("申请时间", auto_now_add=True)
    seller_processed_at = models.DateTimeField("卖家处理时间", null=True, blank=True)
    platform_processed_at = models.DateTimeField("平台处理时间", null=True, blank=True)
    completed_at = models.DateTimeField("完成时间", null=True, blank=True)
    stats_reversed = models.BooleanField("交易统计已冲正", default=False)

    class Meta:
        ordering = ("-applied_at",)
        verbose_name = "仅退款申请"
        verbose_name_plural = "仅退款申请"
        indexes = [
            models.Index(fields=("status", "applied_at")),
            models.Index(fields=("seller", "status", "applied_at")),
        ]

    def __str__(self) -> str:
        return self.number


class RefundEvidence(models.Model):
    refund_request = models.ForeignKey(
        RefundRequest,
        verbose_name="退款申请",
        related_name="evidence",
        on_delete=models.CASCADE,
    )
    file = models.FileField(
        "证据文件",
        upload_to=evidence_upload_to,
        validators=[FileExtensionValidator(("jpg", "jpeg", "png", "webp", "pdf"))],
    )
    description = models.CharField("说明", max_length=255, blank=True)
    created_at = models.DateTimeField("上传时间", auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
        verbose_name = "退款证据"
        verbose_name_plural = "退款证据"

    def __str__(self) -> str:
        return f"{self.refund_request.number} 证据 {self.pk or '-'}"


class AfterSaleLog(models.Model):
    refund_request = models.ForeignKey(
        RefundRequest,
        verbose_name="退款申请",
        related_name="logs",
        on_delete=models.PROTECT,
    )
    from_status = models.CharField("原状态", max_length=30, blank=True)
    to_status = models.CharField("新状态", max_length=30)
    action = models.CharField("操作", max_length=100)
    note = models.CharField("说明", max_length=1000, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="操作人",
        related_name="after_sale_logs",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("操作时间", auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
        verbose_name = "售后处理记录"
        verbose_name_plural = "售后处理记录"

    def __str__(self) -> str:
        return f"{self.refund_request.number}: {self.action}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("售后处理记录不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("售后处理记录不可删除。")


class Appeal(models.Model):
    refund_request = models.OneToOneField(
        RefundRequest,
        verbose_name="退款申请",
        related_name="appeal",
        on_delete=models.PROTECT,
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="申诉人",
        related_name="after_sale_appeals",
        on_delete=models.PROTECT,
    )
    reason = models.CharField("申诉说明", max_length=1000)
    created_at = models.DateTimeField("申诉时间", auto_now_add=True)

    class Meta:
        verbose_name = "售后申诉"
        verbose_name_plural = "售后申诉"

    def __str__(self) -> str:
        return f"{self.refund_request.number} 平台介入"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("售后申诉不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("售后申诉不可删除。")


class RefundTransaction(models.Model):
    class Status(models.TextChoices):
        SUCCEEDED = "succeeded", "退款成功"
        FAILED = "failed", "退款失败"

    refund_request = models.OneToOneField(
        RefundRequest,
        verbose_name="退款申请",
        related_name="refund_transaction",
        on_delete=models.PROTECT,
    )
    payment = models.ForeignKey(
        "commerce.Payment",
        verbose_name="原支付单",
        related_name="refund_transactions",
        on_delete=models.PROTECT,
    )
    amount = models.DecimalField("退款金额", max_digits=14, decimal_places=2)
    provider_refund_id = models.CharField("渠道退款单号", max_length=100, unique=True)
    status = models.CharField("状态", max_length=20, choices=Status.choices)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "退款流水"
        verbose_name_plural = "退款流水"

    def __str__(self) -> str:
        return self.provider_refund_id

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("退款流水不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("退款流水不可删除。")
