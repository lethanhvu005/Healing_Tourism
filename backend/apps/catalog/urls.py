from django.urls import path
from apps.catalog.image_views import tour_image
from apps.catalog.search_views import TourFilterOptionsView
from apps.catalog.seo import metadata
from apps.catalog.views import (
    HomeOverviewView,
    ActivityDetailView,
    ActivityListView,
    AdminTourApproveView,
    AdminTourDetailView,
    AdminTourListCreateView,
    DestinationDetailView,
    DestinationListView,
    DestinationMapPoisView,
    TourDetailView,
    TourListSearchView,
    TourRelatedView,
)

urlpatterns = [
    path("metadata/", metadata),
    path("images/<uuid:image_id>/", tour_image, name="catalog-tour-image"),
    path("home/", HomeOverviewView.as_view()),
    path("destinations/", DestinationListView.as_view()),
    path("destinations/<slug:slug>/", DestinationDetailView.as_view()),
    path("destinations/<slug:slug>/pois/", DestinationMapPoisView.as_view()),
    path("activities/", ActivityListView.as_view()),
    path("activities/<slug:slug>/", ActivityDetailView.as_view()),
    path("tours/", TourListSearchView.as_view()),
    path("tours/filter-options/", TourFilterOptionsView.as_view(), name="catalog-tours-filter-options"),
    path("tours/<slug:slug_or_id>/", TourDetailView.as_view()),
    path("tours/<slug:slug_or_id>/related/", TourRelatedView.as_view()),
    path("admin/tours/", AdminTourListCreateView.as_view()),
    path("admin/tours/<str:tour_id>/", AdminTourDetailView.as_view()),
    path("admin/tours/<str:tour_id>/approve/", AdminTourApproveView.as_view()),
]
