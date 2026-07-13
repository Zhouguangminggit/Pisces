from collections.abc import Sequence
from typing import ClassVar

from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import AttributeTag, Category, DefectLevel, DefectType, Region


class OrderedEnabledAdmin(ModelAdmin):
    list_display: ClassVar[Sequence[str]] = (
        "name",
        "is_enabled",
        "sort_order",
        "updated_at",
    )
    list_filter: ClassVar[Sequence[str]] = ("is_enabled",)
    search_fields: ClassVar[Sequence[str]] = ("name",)
    ordering = ("sort_order", "id")


@admin.register(Category)
class CategoryAdmin(OrderedEnabledAdmin):
    list_display = ("name", "parent", "slug", "is_enabled", "sort_order")
    list_filter = ("is_enabled", "parent")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(DefectLevel)
class DefectLevelAdmin(OrderedEnabledAdmin):
    list_display = ("name", "code", "description", "is_enabled", "sort_order")


@admin.register(DefectType)
class DefectTypeAdmin(OrderedEnabledAdmin):
    pass


@admin.register(AttributeTag)
class AttributeTagAdmin(OrderedEnabledAdmin):
    list_display = ("name", "category", "is_enabled", "sort_order")
    list_filter = ("is_enabled", "category")


@admin.register(Region)
class RegionAdmin(OrderedEnabledAdmin):
    list_display = ("name", "code", "parent", "is_enabled", "sort_order")
    list_filter = ("is_enabled", "parent")
    search_fields = ("name", "code")
