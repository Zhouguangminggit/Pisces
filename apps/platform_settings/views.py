from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.catalog.models import (
    AttributeTag,
    Category,
    DefectLevel,
    DefectType,
    Region,
)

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


@require_GET
@staff_member_required
def configuration_preview(request: HttpRequest) -> HttpResponse:
    """Render every marketplace foundation setting for staff verification."""
    context = {
        "platform_setting": PlatformSetting.objects.first(),
        "categories": Category.objects.select_related("parent").all(),
        "defect_levels": DefectLevel.objects.all(),
        "defect_types": DefectType.objects.all(),
        "attribute_tags": AttributeTag.objects.select_related("category").all(),
        "regions": Region.objects.select_related("parent").all(),
        "purchase_notices": PurchaseNotice.objects.all(),
        "feature_flags": FeatureFlag.objects.all(),
        "sensitive_words": SensitiveWord.objects.all(),
        "banners": Banner.objects.all(),
        "announcements": Announcement.objects.all(),
        "recommendation_slots": RecommendationSlot.objects.prefetch_related("products"),
        "product_faqs": ProductFAQ.objects.select_related("category"),
    }
    return render(
        request,
        "platform_settings/configuration_preview.html",
        context,
    )
