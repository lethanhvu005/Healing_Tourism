from django.urls import path

from apps.content.experiences_views import (
    CommunityBookmarkView,
    CommunityCommentDetailView,
    CommunityCommentImageView,
    CommunityCommentListCreateView,
    CommunityImageView,
    CommunityPostDetailView,
    CommunityPostListCreateView,
    CommunityReactionView,
    CommunityReportCreateView,
    ModerationPostActionView,
    ModerationPostListView,
    ModerationReportListView,
    ModerationReportResolveView,
    UserFollowView,
)

urlpatterns = [
    path("posts/", CommunityPostListCreateView.as_view(), name="community-posts-list"),
    path("posts/<uuid:post_id>/", CommunityPostDetailView.as_view(), name="community-posts-detail"),
    path("images/<uuid:image_id>/", CommunityImageView.as_view(), name="community-image-detail"),
    path("comment-images/<uuid:image_id>/", CommunityCommentImageView.as_view(), name="community-comment-image-detail"),
    path("posts/<uuid:post_id>/comments/", CommunityCommentListCreateView.as_view(), name="community-post-comments"),
    path("comments/<uuid:comment_id>/", CommunityCommentDetailView.as_view(), name="community-comment-detail"),
    path("posts/<uuid:post_id>/reactions/", CommunityReactionView.as_view(), name="community-post-reactions"),
    path("posts/<uuid:post_id>/bookmarks/", CommunityBookmarkView.as_view(), name="community-post-bookmarks"),
    path("posts/<uuid:post_id>/reports/", CommunityReportCreateView.as_view(), name="community-post-reports"),
    path("users/<uuid:user_id>/follow/", UserFollowView.as_view(), name="community-user-follow"),
    path("moderation/posts/", ModerationPostListView.as_view(), name="community-moderation-posts"),
    path("moderation/posts/<uuid:post_id>/action/", ModerationPostActionView.as_view(), name="community-moderation-post-action"),
    path("moderation/reports/", ModerationReportListView.as_view(), name="community-moderation-reports"),
    path("moderation/reports/<uuid:report_id>/resolve/", ModerationReportResolveView.as_view(), name="community-moderation-report-resolve"),
]
