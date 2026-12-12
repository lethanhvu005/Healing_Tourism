from django.urls import path
from apps.booking.views import BookingConfirmationView, BookingDetailView, BookingHoldCreateView, BookingQuoteView, PublicBookingConfirmationView
from apps.payment.views import BookingCancelView, BookingRefundCreateView, BookingRescheduleView

urlpatterns = [
    path("quote/", BookingQuoteView.as_view()),
    path("holds/", BookingHoldCreateView.as_view()),
    path("confirmations/<str:token>/", PublicBookingConfirmationView.as_view()),
    path("<str:booking_id>/confirmation/", BookingConfirmationView.as_view()),
    path("<str:booking_id>/", BookingDetailView.as_view()),
    path("<str:booking_id>/cancel/", BookingCancelView.as_view()),
    path("<str:booking_id>/refunds/", BookingRefundCreateView.as_view()),
    path("<str:booking_id>/reschedule/", BookingRescheduleView.as_view()),
]
