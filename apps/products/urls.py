from django.urls import path

from . import views

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("mine/", views.my_products, name="my_products"),
    path("favorites/", views.favorite_list, name="favorite_list"),
    path("history/", views.view_history, name="view_history"),
    path("publish/", views.product_create, name="product_create"),
    path("<int:pk>/", views.product_detail, name="product_detail"),
    path("<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("<int:pk>/favorite/", views.favorite_toggle, name="favorite_toggle"),
]
