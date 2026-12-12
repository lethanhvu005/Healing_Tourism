from django.urls import path

from apps.partner.guide_views import (
    DepartureGuideAssignView,
    DepartureGuideUnassignView,
    GuideManageDetailView,
    GuideManageListCreateView,
    PublicDepartureGuidesView,
    PublicGuideDetailView,
    PublicGuideListView,
    PublicGuideToursView,
)

from .guide_selfservice import (
    GuideAccountLinkView,
    GuideStoredImageView,
    OwnGuideImageDeleteView,
    OwnGuideImageUploadView,
    OwnGuideView,
)

urlpatterns = [
    path("guides/me/", OwnGuideView.as_view()),
    path("guides/me/images/", OwnGuideImageUploadView.as_view()),
    path("guides/me/images/<uuid:image_id>/", OwnGuideImageDeleteView.as_view()),
    path("guides/images/<uuid:image_id>/", GuideStoredImageView.as_view()),
    path("guides/manage/<uuid:guide_id>/account/", GuideAccountLinkView.as_view()),
    path("guides/", PublicGuideListView.as_view(), name="guides-list"),
    path("guides/manage/", GuideManageListCreateView.as_view(), name="guides-manage-list"),
    path("guides/manage/<uuid:guide_id>/", GuideManageDetailView.as_view(), name="guides-manage-detail"),
    path("guides/<slug:slug>/", PublicGuideDetailView.as_view(), name="guides-detail"),
    path("guides/<slug:slug>/tours/", PublicGuideToursView.as_view(), name="guides-tours"),
    path("departures/<uuid:departure_id>/guides/", PublicDepartureGuidesView.as_view(), name="departure-guides-list"),
    path("departures/<uuid:departure_id>/guides/assign/", DepartureGuideAssignView.as_view(), name="departure-guides-assign"),
    path("departures/<uuid:departure_id>/guides/<uuid:assignment_id>/", DepartureGuideUnassignView.as_view(), name="departure-guides-unassign"),
]
