import uuid
from typing import Any

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


class PartnerVerificationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    VERIFIED = "VERIFIED", "Verified"
    SUSPENDED = "SUSPENDED", "Suspended"


class SettlementStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
    APPROVED = "APPROVED", "Approved"
    PAID = "PAID", "Paid"


class GuideVerificationStatus(models.TextChoices):
    UNVERIFIED = "UNVERIFIED", "Unverified"
    VERIFIED = "VERIFIED", "Verified"
    SUSPENDED = "SUSPENDED", "Suspended"


class GuideReviewStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PUBLISHED = "PUBLISHED", "Published"
    HIDDEN = "HIDDEN", "Hidden"


class Partner(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="partner",
    )
    company_name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    tax_code = models.CharField(max_length=50, unique=True)
    legal_registration_number = models.CharField(max_length=100, default="")
    verification_status = models.CharField(
        max_length=32,
        choices=PartnerVerificationStatus.choices,
        default=PartnerVerificationStatus.PENDING,
        db_index=True,
    )
    commission_rate_bps = models.IntegerField(default=1200)
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "partners"
        ordering = ["company_name"]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if "legal_Registration_number" in kwargs:
            kwargs["legal_registration_number"] = kwargs.pop("legal_Registration_number")
        super().__init__(*args, **kwargs)

    @property
    def legal_Registration_number(self) -> str:
        return self.legal_registration_number

    @legal_Registration_number.setter
    def legal_Registration_number(self, value: str) -> None:
        self.legal_registration_number = value

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            base_slug = slugify(self.company_name) or f"partner-{uuid.uuid4().hex[:8]}"
            self.slug = f"{base_slug}-{str(self.id)[:6]}"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.company_name} ({self.verification_status})"


class PartnerSettlement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partner = models.ForeignKey(Partner, on_delete=models.RESTRICT, related_name="settlements")
    period_start = models.DateField()
    period_end = models.DateField()
    gross_amount_vnd = models.BigIntegerField(default=0)
    refund_amount_vnd = models.BigIntegerField(default=0)
    commission_amount_vnd = models.BigIntegerField(default=0)
    net_amount_vnd = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=32,
        choices=SettlementStatus.choices,
        default=SettlementStatus.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "partner_settlements"
        ordering = ["-period_end"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(gross_amount_vnd__gte=0)
                & models.Q(refund_amount_vnd__gte=0)
                & models.Q(commission_amount_vnd__gte=0),
                name="chk_settlement_amounts_non_negative",
            )
        ]


class GuideSpecialty(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        db_table = "guide_specialties"
        ordering = ["name", "id"]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            self.slug = slugify(self.name) or f"specialty-{uuid.uuid4().hex[:8]}"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class GuideProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partner = models.ForeignKey(
        Partner,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="guides",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="guide_profile",
    )
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    full_name = models.CharField(max_length=200)
    title = models.CharField(max_length=200, blank=True, default="")
    short_bio = models.CharField(max_length=500, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    avatar_url = models.CharField(max_length=500, blank=True, default="")
    cover_image_url = models.CharField(max_length=500, blank=True, default="")
    operating_regions = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)
    skills = models.JSONField(default=list, blank=True)
    gallery_urls = models.JSONField(default=list, blank=True)
    specialties = models.ManyToManyField(GuideSpecialty, blank=True, related_name="guides")
    completed_trips_count = models.PositiveIntegerField(default=0)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.PositiveIntegerField(default=0)
    verification_status = models.CharField(
        max_length=20,
        choices=GuideVerificationStatus.choices,
        default=GuideVerificationStatus.UNVERIFIED,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_demo_data = models.BooleanField(default=False, db_index=True)
    private_phone = models.CharField(max_length=40, blank=True, default="")
    private_id_number = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "guide_profiles"
        ordering = ["-rating_avg", "-completed_trips_count", "full_name", "id"]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            base_slug = slugify(self.full_name) or f"guide-{uuid.uuid4().hex[:8]}"
            self.slug = f"{base_slug}-{str(self.id)[:6]}"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.verification_status})"


class GuideCertification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    guide = models.ForeignKey(GuideProfile, on_delete=models.CASCADE, related_name="certifications")
    name = models.CharField(max_length=200)
    issuer = models.CharField(max_length=200, blank=True, default="")
    issued_year = models.PositiveSmallIntegerField(null=True, blank=True)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "guide_certifications"
        ordering = ["-issued_year", "name", "id"]

    def __str__(self) -> str:
        return f"{self.name} ({self.guide.full_name})"


class GuideReview(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    guide = models.ForeignKey(GuideProfile, on_delete=models.CASCADE, related_name="reviews")
    booking = models.OneToOneField(
        "booking.Booking",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="guide_review",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="guide_reviews",
    )
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=GuideReviewStatus.choices,
        default=GuideReviewStatus.PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "guide_reviews"
        ordering = ["-created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=5),
                name="chk_guide_review_rating_range",
            ),
        ]


class GuideImage(models.Model):
    """Original guide photos; bytes are returned only by the authorized image view."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    guide = models.ForeignKey(GuideProfile, on_delete=models.CASCADE, related_name="stored_images")
    kind = models.CharField(max_length=12, choices=[("AVATAR", "Avatar"), ("COVER", "Cover"), ("GALLERY", "Gallery")])
    data = models.BinaryField()
    content_type = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "guide_images"
        ordering = ["created_at", "id"]
        constraints = [models.UniqueConstraint(fields=["guide", "kind"], condition=models.Q(kind__in=["AVATAR", "COVER"]), name="uq_guide_primary_image")]
