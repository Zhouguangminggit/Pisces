from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from apps.core.views import health, product_introduction

urlpatterns = [
    path("health/", health, name="health"),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.allauth_urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("accounts/", include("allauth.urls")),
    path("notifications/", include("apps.notifications_center.urls")),
    path("configuration/", include("apps.platform_settings.urls")),
    path("products/", include("apps.products.urls")),
    path("commerce/", include("apps.commerce.urls")),
    path("after-sales/", include("apps.after_sales.urls")),
    path("messages/", include("apps.messaging.urls")),
    path("blog/", include("apps.blog.urls")),
    path("ckeditor5/", include("django_ckeditor_5.urls")),
    path("marketplace/", include("apps.products.home_urls")),
    path("", product_introduction, name="landing"),
]

if settings.DEBUG or getattr(settings, "SERVE_MEDIA_FILES", False):
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        )
    ]

if getattr(settings, "SERVE_STATIC_FILES", False):
    urlpatterns += [
        re_path(
            r"^static/(?P<path>.*)$",
            serve,
            {"document_root": settings.STATIC_ROOT},
        )
    ]
