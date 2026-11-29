from django.urls import path
from apps.catalog.views import ActivityDetailView, ActivityListView, DestinationDetailView, DestinationListView, DestinationMapPoisView, TourDetailView, TourListSearchView, TourRelatedView

urlpatterns = [
    path("destinations/", DestinationListView.as_view()), path("destinations/<slug:slug>/", DestinationDetailView.as_view()),
    path("destinations/<slug:slug>/pois/", DestinationMapPoisView.as_view()), path("activities/", ActivityListView.as_view()),
    path("activities/<slug:slug>/", ActivityDetailView.as_view()), path("tours/", TourListSearchView.as_view()),
    path("tours/<slug:slug_or_id>/", TourDetailView.as_view()), path("tours/<slug:slug_or_id>/related/", TourRelatedView.as_view()),
]
