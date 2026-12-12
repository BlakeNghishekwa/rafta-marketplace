from django.urls import path

from . import views

app_name = "shops"

urlpatterns = [
    path("find/", views.find, name="find"),
    path("find/r/<str:token>/", views.request_status, name="request_status"),
    path("find/r/<str:token>/accept/<int:offer_id>/", views.accept_offer, name="accept_offer"),
    path("shops/", views.for_shops, name="for_shops"),
    path("shop/", views.dashboard, name="dashboard"),
    path("shop/setup/", views.shop_setup, name="shop_setup"),
    path("shop/request/<int:pk>/reply/", views.reply, name="reply"),
    path("shop/request/<int:pk>/decline/", views.decline, name="decline"),
    path("shop/redeem/", views.redeem, name="redeem"),
    path("shop/offers/", views.my_offers, name="offers"),
]
