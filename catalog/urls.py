from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("browse/", views.browse, name="browse"),
    path("item/<int:pk>/", views.item_detail, name="item"),
    path("info/<slug:slug>/", views.page, name="page"),
]
