from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("item/<int:pk>/pay/", views.pay, name="pay"),
    path("payment/<int:pk>/sent/", views.thanks, name="thanks"),
    path("sell/", views.sell, name="sell"),
    path("account/items/", views.my_items, name="my_items"),
    path("account/wallet/", views.wallet, name="wallet"),
    path("account/purchases/", views.my_purchases, name="my_purchases"),
]
