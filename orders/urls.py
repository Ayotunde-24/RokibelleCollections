from django.urls import path

from .views import (create_order,initialize_paystack_payment,paystack_callback, payment_status)


urlpatterns = [
    path("create/", create_order, name="create_order"),
    path("initialize-payment/", initialize_paystack_payment, name="initialize_paystack_payment"),
    path(
        "paystack/callback/",
        paystack_callback,
        name="paystack_callback",
    ),
    path(
        "payment-status/",
        payment_status,
        name="payment_status",
    ),
]
