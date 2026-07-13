import csv

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from unfold.admin import ModelAdmin

from .models import Favorite, Product, ProductImage, ProductReview, ProductView
from .services import review_product, take_product_off_shelf


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ("image", "image_type", "caption", "sort_order")


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    inlines = (ProductImageInline,)
    list_display = (
        "title",
        "seller",
        "category",
        "transfer_count",
        "defect_level",
        "price",
        "status",
        "submitted_at",
    )
    list_filter = (
        "status",
        "category",
        "transfer_count",
        "defect_level",
        "region",
        "submitted_at",
    )
    search_fields = (
        "title",
        "description",
        "defect_description",
        "seller__username",
        "seller__email",
    )
    filter_horizontal = ("defect_types", "attribute_tags")
    readonly_fields = (
        "view_count",
        "submitted_at",
        "reviewed_at",
        "published_at",
        "locked_at",
        "sold_at",
        "created_at",
        "updated_at",
    )
    actions = (
        "approve_selected",
        "reject_selected",
        "off_shelf_selected",
        "violation_selected",
        "export_selected",
    )
    list_per_page = 30

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None:
            fields.append("seller")
        return tuple(fields)

    def save_model(self, request, obj, form, change) -> None:
        if not change:
            now = timezone.now()
            obj.status = Product.Status.ON_SALE
            obj.submitted_at = now
            obj.reviewed_at = now
            obj.published_at = now
            super().save_model(request, obj, form, change)
            return
        previous = Product.objects.get(pk=obj.pk)
        target_status = obj.status
        if target_status == previous.status:
            super().save_model(request, obj, form, change)
            return
        obj.status = previous.status
        super().save_model(request, obj, form, change)
        try:
            if previous.status == Product.Status.PENDING and target_status in {
                Product.Status.ON_SALE,
                Product.Status.REJECTED,
            }:
                review_product(
                    product=obj,
                    reviewer=request.user,
                    approved=target_status == Product.Status.ON_SALE,
                    reason=obj.rejection_reason,
                )
            elif previous.status == Product.Status.ON_SALE and target_status in {
                Product.Status.OFF_SHELF,
                Product.Status.VIOLATION,
            }:
                reason = (
                    obj.violation_reason
                    if target_status == Product.Status.VIOLATION
                    else obj.rejection_reason
                )
                take_product_off_shelf(
                    product=obj,
                    reviewer=request.user,
                    reason=reason,
                    violation=target_status == Product.Status.VIOLATION,
                )
            else:
                self.message_user(
                    request, "该商品状态不能从后台直接跳转。", messages.ERROR
                )
        except ValidationError as exc:
            self.message_user(request, "; ".join(exc.messages), messages.ERROR)

    @admin.action(description="审核通过所选商品")
    def approve_selected(self, request: HttpRequest, queryset) -> None:
        updated = 0
        for product in queryset.filter(status=Product.Status.PENDING):
            review_product(product=product, reviewer=request.user, approved=True)
            updated += 1
        self.message_user(request, f"已审核通过 {updated} 件商品。", messages.SUCCESS)

    @admin.action(description="驳回所选商品（需预填驳回原因）")
    def reject_selected(self, request: HttpRequest, queryset) -> None:
        updated = 0
        skipped = 0
        for product in queryset.filter(status=Product.Status.PENDING):
            if not product.rejection_reason.strip():
                skipped += 1
                continue
            review_product(
                product=product,
                reviewer=request.user,
                approved=False,
                reason=product.rejection_reason,
            )
            updated += 1
        self.message_user(
            request,
            f"已驳回 {updated} 件，{skipped} 件因未填写原因而跳过。",
            messages.WARNING if skipped else messages.SUCCESS,
        )

    @admin.action(description="下架所选商品（需预填驳回原因）")
    def off_shelf_selected(self, request: HttpRequest, queryset) -> None:
        self._take_off_shelf(request, queryset, violation=False)

    @admin.action(description="违规下架所选商品（需预填违规原因）")
    def violation_selected(self, request: HttpRequest, queryset) -> None:
        self._take_off_shelf(request, queryset, violation=True)

    def _take_off_shelf(self, request, queryset, *, violation: bool) -> None:
        updated = 0
        skipped = 0
        for product in queryset.filter(status=Product.Status.ON_SALE):
            reason = product.violation_reason if violation else product.rejection_reason
            if not reason.strip():
                skipped += 1
                continue
            take_product_off_shelf(
                product=product,
                reviewer=request.user,
                reason=reason,
                violation=violation,
            )
            updated += 1
        self.message_user(
            request,
            f"已处理 {updated} 件，{skipped} 件因未填写原因而跳过。",
            messages.WARNING if skipped else messages.SUCCESS,
        )

    @admin.action(description="导出所选商品 CSV")
    def export_selected(self, request: HttpRequest, queryset) -> HttpResponse:
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="products.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            ("商品ID", "标题", "卖家", "类目", "手数", "瑕疵等级", "价格", "状态")
        )
        for product in queryset.select_related(
            "seller", "category", "defect_level"
        ).order_by("pk"):
            writer.writerow(
                (
                    product.pk,
                    product.title,
                    product.seller.display_name,
                    str(product.category),
                    product.get_transfer_count_display(),
                    product.defect_level.name,
                    product.price,
                    product.get_status_display(),
                )
            )
        return response


@admin.register(ProductReview)
class ProductReviewAdmin(ModelAdmin):
    list_display = ("product", "reviewer", "result", "reason", "created_at")
    list_filter = ("result", "created_at")
    search_fields = ("product__title", "reviewer__username", "reason")
    readonly_fields = ("product", "reviewer", "result", "reason", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Favorite)
class FavoriteAdmin(ModelAdmin):
    list_display = ("user", "product", "created_at")
    search_fields = ("user__username", "product__title")
    readonly_fields = ("user", "product", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(ProductView)
class ProductViewAdmin(ModelAdmin):
    list_display = ("product", "user", "session_key", "view_count", "last_viewed_at")
    search_fields = ("product__title", "user__username", "session_key")
    readonly_fields = (
        "product",
        "user",
        "session_key",
        "view_count",
        "last_viewed_at",
    )

    def has_add_permission(self, request):
        return False
