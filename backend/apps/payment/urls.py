from django.urls import path

from apps.payment.views import (
    BookingReconcileView,
    DepartureWeatherCancelView,
    PaymentInitiateView,
    PaymentProviderReconcileView,
    RefundExecuteView,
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
    path("refunds/<str:refund_id>/execute/", RefundExecuteView.as_view()),
    path("bookings/<str:booking_id>/reconcile/", BookingReconcileView.as_view()),
    path("<str:payment_id>/reconcile/", PaymentProviderReconcileView.as_view()),
]
