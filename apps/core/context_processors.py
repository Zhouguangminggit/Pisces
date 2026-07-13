from django.conf import settings
from django.db import DatabaseError

from apps.platform_settings.models import PlatformSetting
from apps.platform_settings.services import active_announcements


def site_context(request):
    try:
        platform = PlatformSetting.objects.first()
        global_announcements = list(active_announcements().filter(placement="global"))
    except (DatabaseError, RuntimeError):
        platform = None
        global_announcements = []
    context = {
        "site_name": platform.site_name if platform else "叠鱼",
        "site_logo_url": platform.logo.url if platform and platform.logo else "",
        "customer_service": platform.customer_service if platform else "",
        "global_announcements": global_announcements,
        "auth_style": settings.AUTH_STYLE,
        "auth_media": settings.AUTH_MEDIA,
    }
    if request.user.is_authenticated:
        notification_unread_count = request.user.notifications.unread().count()
        context["notification_unread_count"] = notification_unread_count
        try:
            from apps.messaging.services import user_unread_count

            private_unread_count = user_unread_count(request.user)
        except (DatabaseError, RuntimeError):
            private_unread_count = 0
        context["private_unread_count"] = private_unread_count
        context["total_message_unread_count"] = (
            notification_unread_count + private_unread_count
        )
    return context
