from django.urls import path
from apps.content.views import FavoriteDeleteView, FavoriteListCreateView

urlpatterns = [
    path("", FavoriteListCreateView.as_view()),
    path("<str:tour_id>/", FavoriteDeleteView.as_view()),
]
