from django.core.exceptions import ValidationError
from django.db import models


class OrderedEnabledModel(models.Model):
    is_enabled = models.BooleanField("是否启用", default=True)
    sort_order = models.PositiveIntegerField("排序", default=0)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        abstract = True


class Category(OrderedEnabledModel):
    name = models.CharField("名称", max_length=50)
    slug = models.SlugField("标识", max_length=60, unique=True)
    parent = models.ForeignKey(
        "self",
        verbose_name="上级类目",
        related_name="children",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    icon = models.ImageField("图标", upload_to="catalog/category_icons/", blank=True)
    description = models.CharField("说明", max_length=255, blank=True)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "商品类目"
        verbose_name_plural = "商品类目"
        constraints = [
            models.UniqueConstraint(
                fields=("parent", "name"), name="catalog_category_parent_name_uniq"
            )
        ]
        indexes = [models.Index(fields=("parent", "is_enabled", "sort_order"))]

    def __str__(self) -> str:
        if self.parent:
            return f"{self.parent.name} / {self.name}"
        return self.name

    def clean(self) -> None:
        super().clean()
        if self.parent_id and self.parent and self.parent.parent_id:
            raise ValidationError({"parent": "商品类目最多支持两级。"})
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "类目不能将自身设为上级。"})


class DefectLevel(OrderedEnabledModel):
    code = models.SlugField("编码", max_length=30, unique=True)
    name = models.CharField("名称", max_length=30, unique=True)
    description = models.CharField("判定标准", max_length=255)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "瑕疵等级"
        verbose_name_plural = "瑕疵等级"

    def __str__(self) -> str:
        return self.name


class DefectType(OrderedEnabledModel):
    name = models.CharField("名称", max_length=50, unique=True)
    description = models.CharField("说明", max_length=255, blank=True)

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "瑕疵类型"
        verbose_name_plural = "瑕疵类型"

    def __str__(self) -> str:
        return self.name


class AttributeTag(OrderedEnabledModel):
    name = models.CharField("名称", max_length=50)
    category = models.ForeignKey(
        Category,
        verbose_name="所属类目",
        related_name="attribute_tags",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "商品属性标签"
        verbose_name_plural = "商品属性标签"
        constraints = [
            models.UniqueConstraint(
                fields=("category", "name"), name="catalog_attribute_category_name_uniq"
            )
        ]

    def __str__(self) -> str:
        return self.name


class Region(OrderedEnabledModel):
    code = models.CharField("行政区划代码", max_length=20, unique=True)
    name = models.CharField("名称", max_length=50)
    parent = models.ForeignKey(
        "self",
        verbose_name="上级地区",
        related_name="children",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("sort_order", "code")
        verbose_name = "地区"
        verbose_name_plural = "地区"
        indexes = [models.Index(fields=("parent", "is_enabled", "sort_order"))]

    def __str__(self) -> str:
        return self.name
