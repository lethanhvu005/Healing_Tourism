from django.urls import path

from apps.payment.views import (
    DepartureWeatherCancelView,
    PaymentInitiateView,
    SandboxPaymentWebhookView,
    SandboxSimulateWebhookView,
    VNPayIPNView,
    VNPayReturnView,
)

urlpatterns = [
    path("vnpay/ipn/", VNPayIPNView.as_view()),
    path("vnpay/return/", VNPayReturnView.as_view()),
    path("initiate/", PaymentInitiateView.as_view()),
    path("webhooks/sandbox/", SandboxPaymentWebhookView.as_view()),
    path("sandbox/simulate/", SandboxSimulateWebhookView.as_view()),
    path("departures/<str:departure_id>/weather-cancel/", DepartureWeatherCancelView.as_view()),
]
