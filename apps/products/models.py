import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


def product_image_upload_to(instance: "ProductImage", filename: str) -> str:
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"products/{instance.product.seller_id}/{instance.product_id}/{uuid.uuid4().hex}{extension}"


class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        PENDING = "pending", "待审核"
        REJECTED = "rejected", "审核驳回"
        ON_SALE = "on_sale", "在售"
        LOCKED = "locked", "已锁定"
        SOLD = "sold", "已售出"
        OFF_SHELF = "off_shelf", "已下架"
        VIOLATION = "violation", "违规下架"

    class TransferCount(models.IntegerChoices):
        THIRD = 3, "三手"
        FOURTH = 4, "四手"
        FIFTH = 5, "五手"
        SIXTH_PLUS = 6, "六手及以上"

    class ShippingMethod(models.TextChoices):
        DELIVERY = "delivery", "快递配送"
        FACE_TO_FACE = "face_to_face", "当面交易"
        BOTH = "both", "均可"

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="卖家",
        related_name="products",
        on_delete=models.PROTECT,
    )
    category = models.ForeignKey(
        "catalog.Category",
        verbose_name="商品类目",
        related_name="products",
        on_delete=models.PROTECT,
    )
    defect_level = models.ForeignKey(
        "catalog.DefectLevel",
        verbose_name="瑕疵等级",
        related_name="products",
        on_delete=models.PROTECT,
    )
    defect_types = models.ManyToManyField(
        "catalog.DefectType",
        verbose_name="瑕疵类型",
        related_name="products",
        blank=True,
    )
    attribute_tags = models.ManyToManyField(
        "catalog.AttributeTag",
        verbose_name="属性标签",
        related_name="products",
        blank=True,
    )
    region = models.ForeignKey(
        "catalog.Region",
        verbose_name="所在地",
        related_name="products",
        on_delete=models.PROTECT,
    )
    title = models.CharField("商品标题", max_length=100, db_index=True)
    description = models.TextField("商品描述", max_length=2000)
    defect_description = models.TextField("瑕疵说明", max_length=1000, blank=True)
    functional_status = models.TextField("功能状态", max_length=1000)
    usage_history = models.TextField("历史使用简述", max_length=1000)
    transfer_count = models.PositiveSmallIntegerField(
        "转手次数", choices=TransferCount.choices
    )
    price = models.DecimalField(
        "出售价格",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    original_price = models.DecimalField(
        "商品原价",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0.01)],
    )
    purchase_channel = models.CharField("购买渠道", max_length=100, blank=True)
    shipping_method = models.CharField(
        "物流方式",
        max_length=20,
        choices=ShippingMethod.choices,
        default=ShippingMethod.DELIVERY,
    )
    status = models.CharField(
        "商品状态",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    rejection_reason = models.CharField("驳回原因", max_length=500, blank=True)
    violation_reason = models.CharField("违规原因", max_length=500, blank=True)
    submitted_at = models.DateTimeField("提交审核时间", null=True, blank=True)
    reviewed_at = models.DateTimeField("审核时间", null=True, blank=True)
    published_at = models.DateTimeField("上架时间", null=True, blank=True)
    locked_at = models.DateTimeField("锁定时间", null=True, blank=True)
    sold_at = models.DateTimeField("售出时间", null=True, blank=True)
    view_count = models.PositiveIntegerField("浏览量", default=0)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "商品"
        verbose_name_plural = "商品"
        indexes = [
            models.Index(fields=("status", "published_at")),
            models.Index(fields=("category", "status", "published_at")),
            models.Index(fields=("price", "status")),
            models.Index(fields=("seller", "status", "created_at")),
            models.Index(fields=("transfer_count", "defect_level")),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(transfer_count__gte=3),
                name="products_transfer_count_gte_3",
            ),
            models.CheckConstraint(
                check=models.Q(price__gt=0),
                name="products_price_positive",
            ),
            models.CheckConstraint(
                check=models.Q(original_price__gt=0),
                name="products_original_price_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def discount_rate(self) -> float:
        if not self.original_price:
            return 0
        return round(float(self.price / self.original_price), 2)

    def clean(self) -> None:
        super().clean()
        if self.price and self.original_price and self.price > self.original_price:
            raise ValidationError({"price": "出售价格不能高于商品原价。"})


class ProductImage(models.Model):
    class ImageType(models.TextChoices):
        OVERALL = "overall", "商品整体图"
        DEFECT = "defect", "瑕疵特写图"

    product = models.ForeignKey(
        Product,
        verbose_name="商品",
        related_name="images",
        on_delete=models.CASCADE,
    )
    image = models.ImageField("图片", upload_to=product_image_upload_to)
    image_type = models.CharField(
        "图片类型",
        max_length=20,
        choices=ImageType.choices,
        default=ImageType.DEFECT,
    )
    caption = models.CharField("图片说明", max_length=255, blank=True)
    sort_order = models.PositiveIntegerField("排序", default=0)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "商品图片"
        verbose_name_plural = "商品图片"
        indexes = [models.Index(fields=("product", "image_type", "sort_order"))]

    def __str__(self) -> str:
        return f"{self.product.title} - {self.get_image_type_display()}"


class ProductReview(models.Model):
    class Result(models.TextChoices):
        APPROVED = "approved", "通过"
        REJECTED = "rejected", "驳回"
        OFF_SHELF = "off_shelf", "下架"
        VIOLATION = "violation", "违规下架"

    product = models.ForeignKey(
        Product,
        verbose_name="商品",
        related_name="reviews",
        on_delete=models.PROTECT,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="审核人",
        related_name="product_reviews",
        on_delete=models.PROTECT,
    )
    result = models.CharField("审核结果", max_length=20, choices=Result.choices)
    reason = models.CharField("审核说明", max_length=500, blank=True)
    created_at = models.DateTimeField("审核时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "商品审核记录"
        verbose_name_plural = "商品审核记录"

    def __str__(self) -> str:
        return f"{self.product.title} - {self.get_result_display()}"

    def save(self, *args, **kwargs) -> None:
        if self.pk:
            raise ValidationError("商品审核记录不可修改。")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("商品审核记录不可删除。")


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="product_favorites",
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        verbose_name="商品",
        related_name="favorites",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField("收藏时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "商品收藏"
        verbose_name_plural = "商品收藏"
        constraints = [
            models.UniqueConstraint(
                fields=("user", "product"), name="products_favorite_user_product_uniq"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.display_name} - {self.product.title}"


class ProductView(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        related_name="product_views",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    product = models.ForeignKey(
        Product,
        verbose_name="商品",
        related_name="view_records",
        on_delete=models.CASCADE,
    )
    session_key = models.CharField("匿名会话", max_length=40, blank=True)
    view_count = models.PositiveIntegerField("浏览次数", default=1)
    last_viewed_at = models.DateTimeField("最近浏览时间", auto_now=True)

    class Meta:
        ordering = ("-last_viewed_at",)
        verbose_name = "商品浏览记录"
        verbose_name_plural = "商品浏览记录"
        constraints = [
            models.UniqueConstraint(
                fields=("user", "product"), name="products_view_user_product_uniq"
            ),
            models.UniqueConstraint(
                fields=("session_key", "product"),
                condition=~models.Q(session_key=""),
                name="products_view_session_product_uniq",
            ),
        ]

    def __str__(self) -> str:
        viewer = self.user.display_name if self.user else self.session_key
        return f"{viewer} - {self.product.title}"
