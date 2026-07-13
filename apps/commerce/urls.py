from django.urls import path

from . import views

app_name = "commerce"

urlpatterns = [
    path("cart/", views.cart_detail, name="cart_detail"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:item_id>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("payments/<str:number>/", views.payment_detail, name="payment_detail"),
    path(
        "payments/<str:number>/mock-confirm/",
        views.mock_payment_confirm,
        name="mock_payment_confirm",
    ),
    path("orders/", views.order_list, name="order_list"),
    path("orders/<str:number>/", views.order_detail, name="order_detail"),
    path("orders/<str:number>/cancel/", views.order_cancel, name="order_cancel"),
    path("orders/<str:number>/ship/", views.order_ship, name="order_ship"),
    path(
        "orders/<str:number>/confirm-receipt/",
        views.order_confirm_receipt,
        name="order_confirm_receipt",
    ),
    path("orders/<str:number>/review/", views.order_review, name="order_review"),
]
