from django.urls import path

from apps.partner.views import (
    AdminPartnerListView,
    AdminPartnerSettlementActionView,
    AdminPartnerSettlementListView,
    AdminPartnerVerifyView,
    PartnerBookingDetailView,
    PartnerBookingListView,
    PartnerDashboardSummaryView,
    PartnerDepartureUpdateView,
    PartnerProfileView,
    PartnerReviewListView,
    PartnerReviewReplyView,
    PartnerSettlementListCreateView,
    PartnerTourDepartureListCreateView,
    PartnerTourDetailView,
    PartnerTourListView,
)

urlpatterns = [
    path("summary/", PartnerDashboardSummaryView.as_view()),
    path("profile/", PartnerProfileView.as_view()),
    path("tours/", PartnerTourListView.as_view()),
    path("tours/<str:tour_id>/", PartnerTourDetailView.as_view()),
    path("tours/<str:tour_id>/departures/", PartnerTourDepartureListCreateView.as_view()),
    path("departures/<str:departure_id>/", PartnerDepartureUpdateView.as_view()),
    path("bookings/", PartnerBookingListView.as_view()),
    path("bookings/<str:booking_id>/", PartnerBookingDetailView.as_view()),
    path("reviews/", PartnerReviewListView.as_view()),
    path("reviews/<str:review_id>/reply/", PartnerReviewReplyView.as_view()),
    path("settlements/", PartnerSettlementListCreateView.as_view()),
    path("admin/partners/", AdminPartnerListView.as_view()),
    path("admin/partners/<str:partner_id>/verify/", AdminPartnerVerifyView.as_view()),
    path("admin/settlements/", AdminPartnerSettlementListView.as_view()),
    path("admin/settlements/<str:settlement_id>/", AdminPartnerSettlementActionView.as_view()),
]
