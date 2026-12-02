import uuid
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.text import slugify


class FitnessLevel(models.TextChoices):
    EASY = "EASY", "Easy"
    MODERATE = "MODERATE", "Moderate"
    CHALLENGING = "CHALLENGING", "Challenging"


class TourStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
    PUBLISHED = "PUBLISHED", "Published"
    ARCHIVED = "ARCHIVED", "Archived"
    SUSPENDED_SAFETY = "SUSPENDED_SAFETY", "Suspended Safety"


class VerificationRecord(models.Model):
    verification_evidence = models.TextField(blank=True, default="")
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="%(class)s_verifications")
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_snapshot = models.CharField(max_length=64, blank=True, default="", editable=False)

    class Meta:
        abstract = True


class Destination(VerificationRecord):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True)
    province = models.CharField(max_length=100)
    region = models.CharField(max_length=50, default="HIGHLANDS")
    summary = models.TextField(default="")
    description = models.TextField(default="")
    climate = models.TextField(blank=True, default='')
    best_season = models.CharField(max_length=200, blank=True, default='')
    theme = models.CharField(max_length=100, blank=True, default='')
    hero_image_url = models.CharField(max_length=500, default="/assets/images/destinations/default.webp")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_verified_safe = models.BooleanField(default=False, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "destinations"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.province})"

    def save(self, *args, **kwargs):
        from apps.catalog.safety import destination_snapshot
        if self.verified_snapshot and self.verified_snapshot != destination_snapshot(self):
            self.verified_at = self.verified_by = None
            self.verified_snapshot = ""
            if kwargs.get("update_fields"):
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"verified_at", "verified_by", "verified_snapshot"}
        super().save(*args, **kwargs)


class Activity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    icon_name = models.CharField(max_length=60, default="compass")
    summary = models.TextField(default="")
    safety_guidance = models.TextField(blank=True, default='')
    equipment_guidance = models.TextField(blank=True, default='')
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activities"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class TourQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if "status" in kwargs:
            raise ValidationError("Thay đổi trạng thái tour phải qua service kiểm duyệt và audit.")
        return super().update(**kwargs)

    def bulk_create(self, objs, **kwargs):
        if any(obj.status == TourStatus.PUBLISHED for obj in objs):
            raise ValidationError("Tạo tour nháp trước khi kiểm duyệt xuất bản.")
        return super().bulk_create(objs, **kwargs)

    def bulk_update(self, objs, fields, **kwargs):
        if "status" in fields:
            raise ValidationError("Thay đổi trạng thái tour phải qua service kiểm duyệt và audit.")
        return super().bulk_update(objs, fields, **kwargs)


class Tour(models.Model):
    objects = TourQuerySet.as_manager()
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partner = models.ForeignKey("partner.Partner", on_delete=models.RESTRICT, related_name="tours")
    destination = models.ForeignKey(Destination, on_delete=models.RESTRICT, related_name="tours")
    code = models.CharField(max_length=40, blank=True, default="")
    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=250, unique=True)
    summary = models.TextField(default="")
    description = models.TextField(default="")
    duration_days = models.IntegerField(default=3)
    duration_nights = models.IntegerField(default=2)
    base_price_vnd = models.BigIntegerField()
    cancellation_tiers = models.JSONField(default=list, blank=True, help_text="Explicit minDaysBefore/refundPercent rules; empty requires manual refund review")
    child_max_age = models.PositiveSmallIntegerField(default=17)
    child_price_percent = models.PositiveSmallIntegerField(default=70)
    surcharge_vnd = models.PositiveBigIntegerField(default=0, help_text="Per booking, before tax")
    tax_basis_points = models.PositiveSmallIntegerField(default=0, help_text="100 basis points = 1%")
    deposit_basis_points = models.PositiveSmallIntegerField(default=10000, help_text="Share of final total due initially")
    min_age = models.IntegerField(default=6)
    max_age = models.IntegerField(default=70)
    require_guardian_consent = models.BooleanField(default=True)
    fitness_level = models.CharField(
        max_length=32,
        choices=FitnessLevel.choices,
        default=FitnessLevel.EASY,
        db_index=True,
    )
    pickup_point = models.CharField(max_length=255, default="Trung tâm thành phố")
    departure_city = models.CharField(max_length=100, blank=True, default='')
    dropoff_point = models.CharField(max_length=255, default="Trung tâm thành phố")
    max_group_size = models.IntegerField(default=16)
    inclusions = models.JSONField(default=list, blank=True)
    exclusions = models.JSONField(default=list, blank=True)
    child_policy = models.TextField(
        default="Trẻ em dưới 18 tuổi phải có người giám hộ hợp pháp đi kèm và ký xác nhận đồng ý."
    )
    cancellation_policy = models.TextField(
        default="Hủy trước 7 ngày hoàn 100%; trước 3 ngày hoàn 50%; dưới 3 ngày không hoàn. Hủy do thời tiết hoàn 100%."
    )
    weather_policy = models.TextField(
        default="Khi có cảnh báo thời tiết nguy hiểm, lịch khởi hành được dời hoặc hoàn tiền 100%."
    )
    insurance_info = models.TextField(default="", blank=True)
    status = models.CharField(
        max_length=32,
        choices=TourStatus.choices,
        default=TourStatus.DRAFT,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default="0.00")
    review_count = models.IntegerField(default=0)
    is_demo_data = models.BooleanField(default=False)
    activities = models.ManyToManyField(Activity, through="TourActivity", related_name="tours", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tours"
        ordering = ["-is_featured", "-rating_avg", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(base_price_vnd__gte=0) & models.Q(min_age__gte=0) & models.Q(max_age__gte=models.F("min_age")),
                name="chk_tour_price_and_age_bounds",
            ),
            models.CheckConstraint(condition=models.Q(child_max_age__lte=17, child_price_percent__lte=100,
                tax_basis_points__lte=10000, deposit_basis_points__lte=10000), name="chk_tour_pricing_bounds"),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        from django.db import transaction
        from apps.catalog.safety import validate_publication, audit_publication, require_verifier, invalidate_changed_safety
        actor = kwargs.pop("actor", None)
        if not self.slug:
            self.slug = f"{slugify(self.title)}-{str(self.id)[:6]}"
        if not self.code:
            self.code = f"HT-{str(self.id)[:8].upper()}"
        with transaction.atomic():
            previous = Tour.objects.select_for_update().filter(pk=self.pk).values_list("status", flat=True).first()
            if self.status == TourStatus.PUBLISHED:
                validate_publication(self, lock=True)
                if previous != TourStatus.PUBLISHED:
                    require_verifier(actor)
            super().save(*args, **kwargs)
            invalidate_changed_safety(self, actor=actor)
            if previous != self.status:
                audit_publication(self, actor, previous)

    def clean(self):
        super().clean()
        if self.status == TourStatus.PUBLISHED and self.partner_id and self.destination_id:
            from apps.catalog.safety import validate_publication
            from config.exceptions import DomainError
            try:
                validate_publication(self)
            except DomainError as exc:
                raise ValidationError({"status": str(exc.detail)}) from exc

    @transaction.atomic
    def recalculate_rating(self) -> None:
        """Recalculate rating_avg and review_count strictly from persisted Review rows."""
        from django.db.models import Avg, Count

        Tour.objects.select_for_update().get(pk=self.pk)
        agg = self.reviews.filter(status='PUBLISHED', user__is_deleted=False).aggregate(avg=Avg("rating"), cnt=Count("id"))
        self.review_count = int(agg["cnt"] or 0)
        self.rating_avg = round(float(agg["avg"] or 0.0), 2) if self.review_count > 0 else "0.00"
        # Updating an aggregate is not a publication attempt (e.g. a completed trip later suspended).
        Tour.objects.filter(pk=self.pk).update(rating_avg=self.rating_avg, review_count=self.review_count)

    def __str__(self) -> str:
        return f"{self.title} ({self.base_price_vnd} VND)"


class TourActivity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="tour_activities")
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="tour_activities")
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = "tour_activities"
        constraints = [
            models.UniqueConstraint(fields=["tour", "activity"], name="uq_tour_activity"),
        ]


class TourImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="images")
    image_url = models.CharField(max_length=500)
    alt_text = models.CharField(max_length=255)
    width = models.IntegerField(default=1200)
    height = models.IntegerField(default=800)
    is_cover = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tour_images"
        ordering = ["-is_cover", "sort_order"]


class TourImageContent(models.Model):
    """Original JPEG bytes, loaded only by the image endpoint."""
    image = models.OneToOneField(TourImage, on_delete=models.CASCADE, primary_key=True, related_name="stored_content")
    data = models.BinaryField()
    content_type = models.CharField(max_length=64, default="image/jpeg")
    sha256 = models.CharField(max_length=64)

    class Meta:
        db_table = "tour_image_contents"


class TourItinerary(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="itineraries")
    day_number = models.IntegerField()
    title = models.CharField(max_length=200)
    description = models.TextField()
    meals_included = models.CharField(max_length=120, blank=True, default="Sáng, Trưa, Tối")
    accommodation_info = models.CharField(max_length=200, blank=True, default="Khu nghỉ dưỡng / Lều Glamping")
    safety_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "tour_itineraries"
        ordering = ["day_number"]
        constraints = [
            models.UniqueConstraint(fields=["tour", "day_number"], name="uq_tour_itinerary_day"),
        ]


class TourPackage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="packages")
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50)
    price_delta_vnd = models.BigIntegerField(default=0)
    benefits = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    min_party_size = models.PositiveSmallIntegerField(default=1)
    max_party_size = models.PositiveSmallIntegerField(default=16)
    min_age = models.PositiveSmallIntegerField(default=0)
    conditions = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tour_packages"
        ordering = ["price_delta_vnd", "name"]
        constraints = [
            models.UniqueConstraint(fields=["tour", "code"], name="uq_tour_package_code"),
            models.CheckConstraint(condition=models.Q(min_party_size__gte=1, min_age__lte=120)
                & models.Q(max_party_size__gte=models.F("min_party_size")), name="chk_package_party_bounds"),
        ]

    def __str__(self) -> str:
        return f"{self.tour.title} - {self.name} (+{self.price_delta_vnd} VND)"


class SafetyRequirement(VerificationRecord):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.OneToOneField(Tour, on_delete=models.CASCADE, related_name="safety_requirement")
    verified_organizer = models.BooleanField(default=False)
    supervisor_ratio = models.CharField(max_length=30, default="", blank=True)
    insurance_included = models.BooleanField(default=False)
    weather_alert_active = models.BooleanField(default=False)
    emergency_contact = models.CharField(max_length=80, default="", blank=True)
    medical_disclaimer = models.TextField(
        default="Hành trình tập trung nghỉ dưỡng tinh thần và kết nối thiên nhiên, không thay thế phác đồ điều trị y khoa."
    )
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        from apps.catalog.safety import safety_snapshot
        if self.verified_snapshot and self.verified_snapshot != safety_snapshot(self.tour, self):
            self.verified_at = self.verified_by = None
            self.verified_snapshot = ""
            if kwargs.get("update_fields"):
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"verified_at", "verified_by", "verified_snapshot"}
        super().save(*args, **kwargs)

    class Meta:
        db_table = "safety_requirements"
