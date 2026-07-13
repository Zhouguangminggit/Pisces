from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class PlatformSetting(models.Model):
    site_name = models.CharField("平台名称", max_length=50, default="叠鱼")
    logo = models.ImageField("平台 Logo", upload_to="platform/", blank=True)
    customer_service = models.CharField("客服联系方式", max_length=100, blank=True)
    default_shipping_fee = models.DecimalField(
        "默认运费", max_digits=8, decimal_places=2, default=0
    )
    order_payment_timeout_minutes = models.PositiveIntegerField(
        "待支付超时分钟数", default=30
    )
    auto_receive_days = models.PositiveIntegerField("自动收货天数", default=7)
    after_sale_days = models.PositiveIntegerField("售后申请天数", default=7)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "平台基础配置"
        verbose_name_plural = "平台基础配置"

    def __str__(self) -> str:
        return self.site_name

    def save(self, *args, **kwargs) -> None:
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("平台基础配置不能删除。")


class SensitiveWord(models.Model):
    word = models.CharField("敏感词", max_length=100, unique=True)
    replacement = models.CharField("替换文本", max_length=100, default="***")
    is_enabled = models.BooleanField("是否启用", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("word",)
        verbose_name = "敏感词"
        verbose_name_plural = "敏感词"

    def __str__(self) -> str:
        return self.word


class FeatureFlag(models.Model):
    key = models.SlugField("功能键", max_length=80, unique=True)
    name = models.CharField("名称", max_length=100)
    is_enabled = models.BooleanField("是否启用", default=False)
    description = models.CharField("说明", max_length=255, blank=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("key",)
        verbose_name = "功能开关"
        verbose_name_plural = "功能开关"

    def __str__(self) -> str:
        return self.name


class PurchaseNotice(models.Model):
    version = models.CharField("版本", max_length=30, unique=True)
    title = models.CharField("标题", max_length=100)
    content = models.TextField("内容")
    is_active = models.BooleanField("当前生效", default=False)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "购买须知"
        verbose_name_plural = "购买须知"

    def __str__(self) -> str:
        return f"{self.title} v{self.version}"

    def save(self, *args, **kwargs) -> None:
        super().save(*args, **kwargs)
        if self.is_active:
            type(self).objects.exclude(pk=self.pk).filter(is_active=True).update(
                is_active=False
            )


def validate_internal_path(value: str) -> None:
    if value and (not value.startswith("/") or value.startswith("//")):
        raise ValidationError("跳转地址必须是以 / 开头的站内路径。")


class Banner(models.Model):
    title = models.CharField("标题", max_length=100)
    subtitle = models.CharField("副标题", max_length=200, blank=True)
    image = models.ImageField("图片", upload_to="operations/banners/")
    target_path = models.CharField(
        "跳转地址",
        max_length=500,
        blank=True,
        validators=[validate_internal_path],
    )
    starts_at = models.DateTimeField("开始展示时间", null=True, blank=True)
    ends_at = models.DateTimeField("结束展示时间", null=True, blank=True)
    sort_order = models.PositiveIntegerField("排序", default=0)
    is_enabled = models.BooleanField("是否启用", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("sort_order", "-created_at")
        verbose_name = "首页 Banner"
        verbose_name_plural = "首页 Banner"
        indexes = [
            models.Index(fields=("is_enabled", "sort_order")),
            models.Index(fields=("starts_at",)),
            models.Index(fields=("ends_at",)),
        ]

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if self.starts_at and self.ends_at and self.starts_at >= self.ends_at:
            raise ValidationError({"ends_at": "结束时间必须晚于开始时间。"})


class Announcement(models.Model):
    class Placement(models.TextChoices):
        GLOBAL = "global", "全站"
        HOME = "home", "仅首页"

    title = models.CharField("标题", max_length=150)
    body = models.TextField("正文", max_length=2000)
    placement = models.CharField(
        "展示位置",
        max_length=20,
        choices=Placement.choices,
        default=Placement.GLOBAL,
    )
    target_path = models.CharField(
        "跳转地址",
        max_length=500,
        blank=True,
        validators=[validate_internal_path],
    )
    starts_at = models.DateTimeField("开始展示时间", null=True, blank=True)
    ends_at = models.DateTimeField("结束展示时间", null=True, blank=True)
    sort_order = models.PositiveIntegerField("排序", default=0)
    is_enabled = models.BooleanField("是否启用", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("sort_order", "-created_at")
        verbose_name = "平台公告"
        verbose_name_plural = "平台公告"
        indexes = [
            models.Index(fields=("placement", "is_enabled", "sort_order")),
            models.Index(fields=("starts_at",)),
            models.Index(fields=("ends_at",)),
        ]

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if self.starts_at and self.ends_at and self.starts_at >= self.ends_at:
            raise ValidationError({"ends_at": "结束时间必须晚于开始时间。"})


class RecommendationSlot(models.Model):
    class Code(models.TextChoices):
        ULTRA_LOW = "ultra_low", "超低价专区"
        NEWEST = "newest", "新上架"
        FOR_YOU = "for_you", "猜你喜欢"

    class Strategy(models.TextChoices):
        MANUAL = "manual", "人工配置"
        LOWEST_PRICE = "lowest_price", "价格最低"
        NEWEST = "newest", "最新上架"
        POPULAR = "popular", "浏览热度"
        PERSONALIZED = "personalized", "规则个性化"

    code = models.CharField("推荐位", max_length=30, choices=Code.choices, unique=True)
    title = models.CharField("展示标题", max_length=100)
    strategy = models.CharField(
        "推荐策略",
        max_length=30,
        choices=Strategy.choices,
        default=Strategy.MANUAL,
    )
    products = models.ManyToManyField(
        "products.Product",
        verbose_name="人工指定商品",
        related_name="recommendation_slots",
        blank=True,
    )
    max_items = models.PositiveSmallIntegerField(
        "最大展示数量",
        default=8,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
    )
    is_enabled = models.BooleanField("是否启用", default=True)
    sort_order = models.PositiveIntegerField("排序", default=0)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "首页推荐位"
        verbose_name_plural = "首页推荐位"
        indexes = [models.Index(fields=("is_enabled", "sort_order"))]

    def __str__(self) -> str:
        return self.title


class ProductFAQ(models.Model):
    category = models.ForeignKey(
        "catalog.Category",
        verbose_name="适用类目",
        related_name="product_faqs",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text="留空表示适用于全部类目。",
    )
    question = models.CharField("问题", max_length=255)
    answer = models.TextField("回答", max_length=2000)
    sort_order = models.PositiveIntegerField("排序", default=0)
    is_enabled = models.BooleanField("是否启用", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "商品 FAQ"
        verbose_name_plural = "商品 FAQ"
        constraints = [
            models.UniqueConstraint(
                fields=("category", "question"),
                name="platform_faq_category_question_uniq",
            )
        ]
        indexes = [models.Index(fields=("category", "is_enabled", "sort_order"))]

    def __str__(self) -> str:
        return self.question
