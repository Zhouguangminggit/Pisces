from django.apps import AppConfig


class PlatformSettingsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.platform_settings"
    verbose_name = "平台配置"

    def ready(self) -> None:
        from . import signals  # noqa: F401
