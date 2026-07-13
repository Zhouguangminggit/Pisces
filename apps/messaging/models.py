import secrets
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def conversation_number() -> str:
    from django.utils import timezone

    return f"CV{timezone.now():%Y%m%d%H%M%S}{secrets.token_hex(4).upper()}"


def message_image_upload_to(instance: "Message", filename: str) -> str:
    extension = Path(filename).suffix.lower() or ".jpg"
    return (
        f"messaging/{instance.conversation_id}/{instance.sender_id}/"
        f"{uuid.uuid4().hex}{extension}"
    )


class Conversation(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "进行中"
        CLOSED = "closed", "已结束"

    number = models.CharField(
        "会话编号",
        max_length=40,
        unique=True,
        default=conversation_number,
        editable=False,
    )
    context_key = models.CharField("会话唯一键", max_length=150, unique=True)
    product = models.ForeignKey(
        "products.Product",
        verbose_name="关联商品",
        related_name="conversations",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    order = models.ForeignKey(
        "commerce.Order",
        verbose_name="关联订单",
        related_name="conversations",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="发起人",
        related_name="created_conversations",
        on_delete=models.PROTECT,
    )
    status = models.CharField(
        "状态",
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    last_message_at = models.DateTimeField("最后消息时间", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("-last_message_at", "-created_at")
        verbose_name = "商品会话"
        verbose_name_plural = "商品会话"
        indexes = [
            models.Index(fields=("status", "last_message_at")),
            models.Index(fields=("product", "status")),
            models.Index(fields=("order", "status")),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(product__isnull=False, order__isnull=True)
                    | models.Q(product__isnull=True, order__isnull=False)
                ),
                name="messaging_conversation_one_context",
            )
        ]

    def __str__(self) -> str:
        return self.number


class ConversationMember(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        verbose_name="会话",
        related_name="members",
        on_delete=models.CASCADE,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="成员",
        related_name="conversation_memberships",
        on_delete=models.CASCADE,
    )
    joined_at = models.DateTimeField("加入时间", auto_now_add=True)

    class Meta:
        verbose_name = "会话成员"
        verbose_name_plural = "会话成员"
        constraints = [
            models.UniqueConstraint(
                fields=("conversation", "user"),
                name="messaging_conversation_member_uniq",
            )
        ]
        indexes = [models.Index(fields=("user", "conversation"))]

    def __str__(self) -> str:
        return f"{self.conversation.number} - {self.user.display_name}"


class Message(models.Model):
    class Kind(models.TextChoices):
        TEXT = "text", "文字"
        IMAGE = "image", "图片"

    conversation = models.ForeignKey(
        Conversation,
        verbose_name="会话",
        related_name="messages",
        on_delete=models.PROTECT,
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="发送人",
        related_name="sent_messages",
        on_delete=models.PROTECT,
    )
    kind = models.CharField("类型", max_length=20, choices=Kind.choices)
    text = models.CharField("文字内容", max_length=2000, blank=True)
    image = models.ImageField(
        "图片",
        upload_to=message_image_upload_to,
        blank=True,
        validators=[FileExtensionValidator(("jpg", "jpeg", "png", "webp"))],
    )
    created_at = models.DateTimeField("发送时间", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("created_at", "id")
        verbose_name = "私信消息"
        verbose_name_plural = "私信消息"
        indexes = [models.Index(fields=("conversation", "id"))]

    def __str__(self) -> str:
        return f"{self.conversation.number} 消息 {self.pk or '-'}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("私信消息不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("私信消息不可删除。")


class ReadCursor(models.Model):
    member = models.OneToOneField(
        ConversationMember,
        verbose_name="会话成员",
        related_name="read_cursor",
        on_delete=models.CASCADE,
    )
    last_read_message = models.ForeignKey(
        Message,
        verbose_name="最后已读消息",
        related_name="+",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "已读游标"
        verbose_name_plural = "已读游标"

    def __str__(self) -> str:
        return f"{self.member} 已读"


class UserBlock(models.Model):
    blocker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="拉黑人",
        related_name="outgoing_blocks",
        on_delete=models.CASCADE,
    )
    blocked = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="被拉黑人",
        related_name="incoming_blocks",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField("拉黑时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "用户拉黑"
        verbose_name_plural = "用户拉黑"
        constraints = [
            models.UniqueConstraint(
                fields=("blocker", "blocked"), name="messaging_user_block_uniq"
            ),
            models.CheckConstraint(
                check=~models.Q(blocker=models.F("blocked")),
                name="messaging_cannot_block_self",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.blocker.display_name} 拉黑 {self.blocked.display_name}"


class Report(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待处理"
        UPHELD = "upheld", "举报成立"
        DISMISSED = "dismissed", "举报驳回"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="举报人",
        related_name="submitted_reports",
        on_delete=models.PROTECT,
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="被举报人",
        related_name="received_reports",
        on_delete=models.PROTECT,
    )
    conversation = models.ForeignKey(
        Conversation,
        verbose_name="关联会话",
        related_name="reports",
        on_delete=models.PROTECT,
    )
    message = models.ForeignKey(
        Message,
        verbose_name="关联消息",
        related_name="reports",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    product = models.ForeignKey(
        "products.Product",
        verbose_name="关联商品",
        related_name="reports",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    reason = models.CharField("举报原因", max_length=100)
    details = models.CharField("补充说明", max_length=1000)
    status = models.CharField(
        "处理状态",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    resolution = models.CharField("处理说明", max_length=1000, blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="处理人",
        related_name="handled_reports",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    handled_at = models.DateTimeField("处理时间", null=True, blank=True)
    created_at = models.DateTimeField("举报时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "会话举报"
        verbose_name_plural = "会话举报"
        indexes = [
            models.Index(fields=("status", "created_at")),
            models.Index(fields=("reported_user", "status")),
        ]

    def __str__(self) -> str:
        return f"{self.reporter.display_name} 举报 {self.reported_user.display_name}"
