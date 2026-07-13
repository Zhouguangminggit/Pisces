from django.apps import AppConfig


class AfterSalesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.after_sales"
    verbose_name = "退款售后"

    def ready(self) -> None:
        from . import signals  # noqa: F401
