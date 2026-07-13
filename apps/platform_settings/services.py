from django.db.models import Q
from django.utils import timezone

from .models import Announcement, Banner


def active_window_filter(now=None) -> Q:
    now = now or timezone.now()
    return (Q(starts_at__isnull=True) | Q(starts_at__lte=now)) & (
        Q(ends_at__isnull=True) | Q(ends_at__gt=now)
    )


def active_banners():
    return Banner.objects.filter(active_window_filter(), is_enabled=True).order_by(
        "sort_order", "-created_at"
    )


def active_announcements():
    return Announcement.objects.filter(
        active_window_filter(), is_enabled=True
    ).order_by("sort_order", "-created_at")
