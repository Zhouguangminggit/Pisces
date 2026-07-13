from django.urls import path

from . import views

app_name = "platform_settings"

urlpatterns = [
    path("preview/", views.configuration_preview, name="configuration_preview"),
]
