from django.urls import path

from . import views

app_name = "after_sales"

urlpatterns = [
    path("", views.refund_list, name="refund_list"),
    path("apply/<str:order_number>/", views.refund_apply, name="refund_apply"),
    path("<str:number>/", views.refund_detail, name="refund_detail"),
    path(
        "<str:number>/seller-decision/",
        views.seller_decision,
        name="seller_decision",
    ),
    path("<str:number>/appeal/", views.refund_appeal, name="refund_appeal"),
]
