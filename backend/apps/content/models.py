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
