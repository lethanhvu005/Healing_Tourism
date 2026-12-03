from django.urls import path
from apps.booking.views import BookingDetailView, BookingHoldCreateView, BookingQuoteView
from apps.payment.views import BookingCancelView, BookingRefundCreateView, BookingRescheduleView

urlpatterns = [
    path("quote/", BookingQuoteView.as_view()),
    path("holds/", BookingHoldCreateView.as_view()),
    path("<str:booking_id>/", BookingDetailView.as_view()),
    path("<str:booking_id>/cancel/", BookingCancelView.as_view()),
    path("<str:booking_id>/refunds/", BookingRefundCreateView.as_view()),
    path("<str:booking_id>/reschedule/", BookingRescheduleView.as_view()),
]
