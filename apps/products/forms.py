from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from apps.catalog.models import (
    AttributeTag,
    Category,
    DefectLevel,
    DefectType,
    Region,
)

from .models import Product, ProductImage


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "title",
            "category",
            "description",
            "defect_level",
            "defect_types",
            "defect_description",
            "functional_status",
            "usage_history",
            "transfer_count",
            "price",
            "original_price",
            "purchase_channel",
            "region",
            "shipping_method",
            "attribute_tags",
        )
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "如：AirPods Pro 充电盒有裂痕，无法充电",
                    "maxlength": 100,
                }
            ),
            "category": forms.Select(attrs={"data-placeholder": "选择商品分类"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "请如实描述商品的破损情况、使用痕迹和功能状态",
                    "maxlength": 2000,
                }
            ),
            "defect_description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "补充说明瑕疵位置、范围和影响",
                    "maxlength": 1000,
                }
            ),
            "functional_status": forms.Textarea(
                attrs={"rows": 3, "placeholder": "说明目前可用、异常或完全无法使用"}
            ),
            "usage_history": forms.Textarea(
                attrs={"rows": 3, "placeholder": "如：无充电线、无耳塞、无电池盖"}
            ),
            "price": forms.NumberInput(
                attrs={"placeholder": "请输入价格", "min": "0.01", "step": "0.01"}
            ),
            "original_price": forms.NumberInput(
                attrs={"placeholder": "请输入商品原价", "min": "0.01", "step": "0.01"}
            ),
            "purchase_channel": forms.TextInput(attrs={"placeholder": "如：官方门店"}),
            "defect_types": forms.CheckboxSelectMultiple(),
            "attribute_tags": forms.CheckboxSelectMultiple(),
            "shipping_method": forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        category = self.fields["category"]
        defect_level = self.fields["defect_level"]
        defect_types = self.fields["defect_types"]
        attribute_tags = self.fields["attribute_tags"]
        region = self.fields["region"]
        if isinstance(category, forms.ModelChoiceField):
            category.queryset = Category.objects.filter(is_enabled=True).select_related(
                "parent"
            )
            category.empty_label = "选择商品分类"
        if isinstance(defect_level, forms.ModelChoiceField):
            defect_level.queryset = DefectLevel.objects.filter(is_enabled=True)
            defect_level.empty_label = "选择瑕疵等级"
        if isinstance(defect_types, forms.ModelMultipleChoiceField):
            defect_types.queryset = DefectType.objects.filter(is_enabled=True)
        if isinstance(attribute_tags, forms.ModelMultipleChoiceField):
            attribute_tags.queryset = AttributeTag.objects.filter(
                is_enabled=True
            ).select_related("category")
        if isinstance(region, forms.ModelChoiceField):
            region.queryset = Region.objects.filter(is_enabled=True)

    def clean_attribute_tags(self):
        tags = self.cleaned_data["attribute_tags"]
        category = self.cleaned_data.get("category")
        allowed_category_ids = [category.pk, category.parent_id] if category else []
        invalid = tags.exclude(category__isnull=True).exclude(
            category_id__in=allowed_category_ids
        )
        if invalid.exists():
            raise forms.ValidationError("商品属性标签与所选类目不匹配。")
        return tags


class ProductSearchForm(forms.Form):
    SORT_CHOICES = (
        ("newest", "最新发布"),
        ("price_asc", "价格从低到高"),
        ("price_desc", "价格从高到低"),
        ("transfer_asc", "转手次数最少"),
    )
    PUBLISHED_CHOICES = (
        ("", "不限时间"),
        ("1", "24 小时内"),
        ("7", "近 7 天"),
        ("30", "近 30 天"),
    )
    VIEW_CHOICES = (("grid", "网格"), ("list", "列表"))

    q = forms.CharField(label="关键词", max_length=100, required=False)
    category = forms.ModelChoiceField(
        label="类目", queryset=Category.objects.none(), required=False
    )
    min_price = forms.DecimalField(
        label="最低价格", min_value=0, decimal_places=2, required=False
    )
    max_price = forms.DecimalField(
        label="最高价格", min_value=0, decimal_places=2, required=False
    )
    transfer_count = forms.ChoiceField(
        label="转手次数",
        choices=(("", "不限"), *Product.TransferCount.choices),
        required=False,
    )
    defect_level = forms.ModelChoiceField(
        label="瑕疵等级", queryset=DefectLevel.objects.none(), required=False
    )
    region = forms.ModelChoiceField(
        label="所在地", queryset=Region.objects.none(), required=False
    )
    published_within = forms.ChoiceField(
        label="发布时间", choices=PUBLISHED_CHOICES, required=False
    )
    sort = forms.ChoiceField(label="排序", choices=SORT_CHOICES, required=False)
    view = forms.ChoiceField(label="视图", choices=VIEW_CHOICES, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        category = self.fields["category"]
        defect_level = self.fields["defect_level"]
        region = self.fields["region"]
        if isinstance(category, forms.ModelChoiceField):
            category.queryset = Category.objects.filter(is_enabled=True).select_related(
                "parent"
            )
        if isinstance(defect_level, forms.ModelChoiceField):
            defect_level.queryset = DefectLevel.objects.filter(is_enabled=True)
        if isinstance(region, forms.ModelChoiceField):
            region.queryset = Region.objects.filter(is_enabled=True)

    def clean(self):
        cleaned = super().clean() or {}
        minimum = cleaned.get("min_price")
        maximum = cleaned.get("max_price")
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error("max_price", "最高价格不能低于最低价格。")
        cleaned["sort"] = cleaned.get("sort") or "newest"
        cleaned["view"] = cleaned.get("view") or "grid"
        return cleaned


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ("image", "image_type", "caption", "sort_order")

    def clean_image(self):
        image = self.cleaned_data.get("image")
        upload = self.files.get("image")
        if not upload:
            return image
        if (upload.size or 0) > 10 * 1024 * 1024:
            raise forms.ValidationError("单张商品图片不能超过 10MB。")
        if getattr(upload, "content_type", "") not in {
            "image/jpeg",
            "image/png",
            "image/webp",
        }:
            raise forms.ValidationError("仅支持 JPG、PNG 或 WebP 图片。")
        return image


class BaseProductImageFormSet(BaseInlineFormSet):
    require_complete = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for index, form in enumerate(self.extra_forms):
            form.fields["image_type"].initial = (
                ProductImage.ImageType.OVERALL
                if not self.initial_forms and index == 0
                else ProductImage.ImageType.DEFECT
            )
            form.fields["sort_order"].initial = len(self.initial_forms) + index

    def clean(self) -> None:
        super().clean()
        if any(self.errors):
            return
        active = [
            form
            for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE", False)
        ]
        if len(active) > 9:
            raise forms.ValidationError("商品图片最多上传 9 张。")
        if not self.require_complete:
            return
        overall = sum(
            form.cleaned_data.get("image_type") == ProductImage.ImageType.OVERALL
            for form in active
        )
        defects = sum(
            form.cleaned_data.get("image_type") == ProductImage.ImageType.DEFECT
            for form in active
        )
        if overall < 1:
            raise forms.ValidationError("提交审核前至少上传 1 张商品整体图。")
        if defects < 2:
            raise forms.ValidationError("提交审核前至少上传 2 张瑕疵特写图。")


ProductImageFormSet = inlineformset_factory(
    Product,
    ProductImage,
    form=ProductImageForm,
    formset=BaseProductImageFormSet,
    extra=9,
    can_delete=True,
    max_num=9,
    validate_max=True,
)
