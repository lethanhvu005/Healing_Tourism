import uuid
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from urllib.parse import urlsplit


def validate_blocks(value):
    if not isinstance(value, list) or len(value) > 100:
        raise ValidationError('Nội dung phải là danh sách tối đa 100 khối.')
    for block in value:
        if not isinstance(block, dict) or set(block) - {'type', 'text', 'url'} or block.get('type') not in ('paragraph', 'heading', 'quote', 'bullet', 'link'):
            raise ValidationError('Khối chỉ hỗ trợ paragraph, heading, quote, bullet hoặc link.')
        if not isinstance(block.get('text'), str) or len(block['text']) > 5000:
            raise ValidationError('Mỗi khối cần text, tối đa 5.000 ký tự.')
        if block['type'] == 'link':
            url = block.get('url', '')
            try:
                parsed = urlsplit(url) if isinstance(url, str) else None
                valid = isinstance(url, str) and len(url) <= 500 and '\\' not in url and not any(ord(char) < 32 for char in url) and (
                    url.startswith('/') and not url.startswith('//') or parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password)
            except ValueError:
                valid = False
            if not valid:
                raise ValidationError('Liên kết phải là đường dẫn nội bộ hoặc HTTPS.')


class ContentAsset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    label = models.CharField(max_length=200)
    data = models.BinaryField()
    content_type = models.CharField(max_length=64)
    sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.label


class ContentCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    def __str__(self):
        return self.name


class ContentEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=20, choices=[(x, x) for x in ('PAGE', 'POST', 'BANNER', 'CONFIG')])
    slug = models.SlugField(max_length=150, unique=True)
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True, max_length=2000)
    blocks = models.JSONField(default=list, blank=True, validators=[validate_blocks], help_text='Khối {"type":"paragraph","text":"..."}; không nhập HTML.')
    category = models.ForeignKey(ContentCategory, null=True, blank=True, on_delete=models.SET_NULL)
    image = models.ForeignKey(ContentAsset, null=True, blank=True, on_delete=models.PROTECT, related_name='entries')
    status = models.CharField(max_length=12, choices=[('DRAFT', 'Nháp'), ('PUBLISHED', 'Xuất bản'), ('HIDDEN', 'Ẩn')], default='DRAFT', db_index=True)
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['sort_order', '-created_at', 'id']
    def __str__(self):
        return f'{self.slug} — {self.status}'


class ContentRevision(models.Model):
    entry = models.ForeignKey(ContentEntry, on_delete=models.PROTECT, related_name='revisions')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


class NewsletterSubscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    status = models.CharField(max_length=16, default='PENDING')
    token_version = models.UUIDField(default=uuid.uuid4)
    consent_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(auto_now=True)


class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey("catalog.Tour", on_delete=models.PROTECT, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    booking = models.OneToOneField('booking.Booking', on_delete=models.PROTECT, null=True, blank=True, related_name='review')
    status = models.CharField(max_length=12, choices=[('PENDING', 'Chờ duyệt'), ('PUBLISHED', 'Hiển thị'), ('HIDDEN', 'Ẩn')], default='PENDING', db_index=True)
    provider_reply = models.TextField(blank=True, max_length=3000)
    replied_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    comment = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reviews"
        constraints = [models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name='review_rating_range')]


class ReviewImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='images')
    data = models.BinaryField()
    content_type = models.CharField(max_length=64)


class ReviewReport(models.Model):
    review = models.ForeignKey(Review, on_delete=models.PROTECT, related_name='reports')
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.CharField(max_length=1000)
    status = models.CharField(max_length=12, choices=[('OPEN', 'Mới'), ('RESOLVED', 'Đã xử lý')], default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['review', 'reporter'], name='unique_review_report')]


class Favorite(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    tour = models.ForeignKey("catalog.Tour", on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favorites"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "tour"], name="uq_favorite_user_tour"),
        ]


class CommunityPostStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING = "PENDING", "Pending"
    PUBLISHED = "PUBLISHED", "Published"
    REJECTED = "REJECTED", "Rejected"
    HIDDEN = "HIDDEN", "Hidden"
    DELETED = "DELETED", "Deleted"


class CommunityCommentStatus(models.TextChoices):
    PUBLISHED = "PUBLISHED", "Published"
    HIDDEN = "HIDDEN", "Hidden"
    DELETED = "DELETED", "Deleted"


class CommunityReportStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    RESOLVED = "RESOLVED", "Resolved"
    DISMISSED = "DISMISSED", "Dismissed"


class CommunityPost(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="community_posts",
    )
    title = models.CharField(max_length=220, blank=True, default="")
    body = models.TextField()
    topic = models.CharField(max_length=64, db_index=True, default="healing")
    hashtags = models.JSONField(default=list, blank=True)
    destination = models.ForeignKey(
        "catalog.Destination",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="community_posts",
    )
    tour = models.ForeignKey(
        "catalog.Tour",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="community_posts",
    )
    status = models.CharField(
        max_length=16,
        choices=CommunityPostStatus.choices,
        default=CommunityPostStatus.PENDING,
        db_index=True,
    )
    moderation_reason = models.CharField(max_length=500, blank=True, default="")
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    moderated_at = models.DateTimeField(null=True, blank=True)
    likes_count = models.PositiveIntegerField(default=0)
    comments_count = models.PositiveIntegerField(default=0)
    bookmarks_count = models.PositiveIntegerField(default=0)
    is_demo_data = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "community_posts"
        ordering = ["-created_at", "id"]

    def __str__(self) -> str:
        return f"{self.title or str(self.id)[:8]} ({self.status})"


class CommunityPostImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name="images")
    data = models.BinaryField()
    content_type = models.CharField(max_length=64)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_post_images"
        ordering = ["sort_order", "created_at", "id"]


class CommunityComment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="community_comments",
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="replies",
    )
    body = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=CommunityCommentStatus.choices,
        default=CommunityCommentStatus.PUBLISHED,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "community_comments"
        ordering = ["created_at", "id"]


class CommunityCommentImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comment = models.ForeignKey(CommunityComment, on_delete=models.CASCADE, related_name="images")
    data = models.BinaryField()
    content_type = models.CharField(max_length=64)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_comment_images"
        ordering = ["sort_order", "created_at", "id"]


class CommunityReaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_reactions",
    )
    kind = models.CharField(max_length=16, default="LIKE")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_reactions"
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="uq_community_reaction_post_user"),
        ]


class CommunityBookmark(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name="bookmarks")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_bookmarks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_bookmarks"
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="uq_community_bookmark_post_user"),
        ]


class CommunityReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(
        CommunityPost,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    comment = models.ForeignKey(
        CommunityComment,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="community_reports",
    )
    reason = models.CharField(max_length=1000)
    status = models.CharField(
        max_length=16,
        choices=CommunityReportStatus.choices,
        default=CommunityReportStatus.OPEN,
        db_index=True,
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    resolution_note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_reports"
        ordering = ["-created_at", "id"]


class UserFollow(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="following_relations",
    )
    following = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="follower_relations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_follows"
        constraints = [
            models.UniqueConstraint(fields=["follower", "following"], name="uq_user_follow"),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("following")),
                name="chk_user_follow_not_self",
            ),
        ]
