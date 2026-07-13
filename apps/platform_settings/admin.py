from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import (
    Announcement,
    Banner,
    FeatureFlag,
    PlatformSetting,
    ProductFAQ,
    PurchaseNotice,
    RecommendationSlot,
    SensitiveWord,
)


@admin.register(PlatformSetting)
class PlatformSettingAdmin(ModelAdmin):
    list_display = ("site_name", "customer_service", "updated_at")

    def has_add_permission(self, request):
        return not PlatformSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SensitiveWord)
class SensitiveWordAdmin(ModelAdmin):
    list_display = ("word", "replacement", "is_enabled", "created_at")
    list_filter = ("is_enabled",)
    search_fields = ("word",)


@admin.register(FeatureFlag)
class FeatureFlagAdmin(ModelAdmin):
    list_display = ("name", "key", "is_enabled", "updated_at")
    list_filter = ("is_enabled",)
    search_fields = ("name", "key")


@admin.register(PurchaseNotice)
class PurchaseNoticeAdmin(ModelAdmin):
    list_display = ("title", "version", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("title", "version", "content")


@admin.register(Banner)
class BannerAdmin(ModelAdmin):
    list_display = (
        "title",
        "target_path",
        "starts_at",
        "ends_at",
        "is_enabled",
        "sort_order",
    )
    list_filter = ("is_enabled", "starts_at", "ends_at")
    search_fields = ("title", "subtitle", "target_path")
    ordering = ("sort_order", "-created_at")


@admin.register(Announcement)
class AnnouncementAdmin(ModelAdmin):
    list_display = (
        "title",
        "placement",
        "starts_at",
        "ends_at",
        "is_enabled",
        "sort_order",
    )
    list_filter = ("placement", "is_enabled", "starts_at", "ends_at")
    search_fields = ("title", "body")


@admin.register(RecommendationSlot)
class RecommendationSlotAdmin(ModelAdmin):
    list_display = (
        "title",
        "code",
        "strategy",
        "max_items",
        "is_enabled",
        "sort_order",
    )
    list_filter = ("strategy", "is_enabled")
    filter_horizontal = ("products",)
    search_fields = ("title", "code")


@admin.register(ProductFAQ)
class ProductFAQAdmin(ModelAdmin):
    list_display = ("question", "category", "is_enabled", "sort_order")
    list_filter = ("is_enabled", "category")
    search_fields = ("question", "answer")
