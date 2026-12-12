from django.urls import path

from . import staff

app_name = "staff"

urlpatterns = [
    path("", staff.dashboard, name="dashboard"),
    path("counter/", staff.counter, name="counter"),
    path("counter/walk-in/", staff.walk_in_sale, name="walk_in"),
    path("purchase/<int:pk>/<str:action>/", staff.purchase_action, name="purchase_action"),
]
