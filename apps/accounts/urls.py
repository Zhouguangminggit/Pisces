from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path(
        "identity/",
        views.identity_verification,
        name="identity_verification",
    ),
    path("addresses/", views.address_list, name="address_list"),
    path("addresses/new/", views.address_edit, name="address_create"),
    path("addresses/<int:pk>/edit/", views.address_edit, name="address_edit"),
    path(
        "addresses/<int:pk>/delete/",
        views.address_delete,
        name="address_delete",
    ),
    path(
        "addresses/<int:pk>/default/",
        views.address_set_default,
        name="address_set_default",
    ),
    path("credit/", views.credit_center, name="credit_center"),
    path("codes/phone/", views.send_phone_code, name="send_phone_code"),
    path("codes/email/", views.send_email_code, name="send_email_code"),
    path("password-reset/", views.password_reset, name="password_reset"),
    path(
        "password-reset/confirm/",
        views.password_reset_confirm,
        name="password_reset_confirm",
    ),
    path(
        "password-reset/done/",
        views.password_reset_complete,
        name="password_reset_done",
    ),
    path(
        "reset/done/",
        views.password_reset_complete,
        name="password_reset_complete",
    ),
]
