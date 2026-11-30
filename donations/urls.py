from django.urls import path
from . import views


app_name = "donations"

urlpatterns = [

    path(
        "create/",
        views.DonationCreateView.as_view(),
        name="create"
    ),

    path(
        "status/",
        views.DonationStatusView.as_view(),
        name="status"
    ),

    path(
        "success/",
        views.payment_success,
        name="success"
    ),

    path(
        "fail/",
        views.payment_fail,
        name="fail"
    ),

    path(
        "cancel/",
        views.payment_cancel,
        name="cancel"
    ),

    path(
        "ipn/",
        views.payment_ipn,
        name="ipn"
    ),

]