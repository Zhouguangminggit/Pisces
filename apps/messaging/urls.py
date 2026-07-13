from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.conversation_list, name="conversation_list"),
    path("start/product/<int:product_id>/", views.start_product, name="start_product"),
    path("start/order/<str:order_number>/", views.start_order, name="start_order"),
    path(
        "conversations/<str:number>/",
        views.conversation_detail,
        name="conversation_detail",
    ),
    path(
        "conversations/<str:number>/send/",
        views.message_send,
        name="message_send",
    ),
    path(
        "conversations/<str:number>/poll/",
        views.message_poll,
        name="message_poll",
    ),
    path(
        "conversations/<str:number>/read/",
        views.conversation_read,
        name="conversation_read",
    ),
    path(
        "conversations/<str:number>/block/",
        views.conversation_block,
        name="conversation_block",
    ),
    path(
        "conversations/<str:number>/report/",
        views.conversation_report,
        name="conversation_report",
    ),
]
