from django.urls import path
from apps.content.community_views import ContentView, ContentAssetView, ReviewListView, ReviewCreateView, ReviewReportView, ReviewReplyView, ReviewImageView, InboxView, NewsletterView, NewsletterTokenView
from apps.support.views import TicketListView, TicketDetailView
from apps.content.community_views import ContentDetailView, InboxDetailView, ContentCategoriesView

urlpatterns = [
    path('categories/', ContentCategoriesView.as_view()),
    path('entries/', ContentView.as_view()), path('entries/<slug:slug>/', ContentDetailView.as_view()),
    path('assets/<uuid:pk>/', ContentAssetView.as_view()),
    path('reviews/', ReviewCreateView.as_view()), path('reviews/tour/<slug:slug>/', ReviewListView.as_view()),
    path('reviews/<uuid:pk>/report/', ReviewReportView.as_view()), path('reviews/<uuid:pk>/reply/', ReviewReplyView.as_view()),
    path('review-images/<uuid:pk>/', ReviewImageView.as_view()),
    path('inbox/', InboxView.as_view()), path('inbox/<uuid:pk>/', InboxDetailView.as_view()),
    path('newsletter/', NewsletterView.as_view()), path('newsletter/confirm/', NewsletterTokenView.as_view()),
    path('tickets/', TicketListView.as_view()), path('tickets/<uuid:pk>/', TicketDetailView.as_view()),
]
