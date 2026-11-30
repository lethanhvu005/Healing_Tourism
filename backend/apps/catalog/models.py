import uuid
from typing import Any

from django.db import models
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


class Destination(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True)
    province = models.CharField(max_length=100)
    region = models.CharField(max_length=50, default="HIGHLANDS")
    summary = models.TextField(default="")
    description = models.TextField(default="")
    hero_image_url = models.CharField(max_length=500, default="/assets/images/destinations/default.webp")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, default="11.940419")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, default="108.458313")
    is_verified_safe = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "destinations"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.province})"


class Activity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    icon_name = models.CharField(max_length=60, default="compass")
    summary = models.TextField(default="")
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activities"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Tour(models.Model):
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
    insurance_info = models.TextField(default="Bảo hiểm du lịch trọn gói mức 100.000.000 VND/khách.")
    status = models.CharField(
        max_length=32,
        choices=TourStatus.choices,
        default=TourStatus.PUBLISHED,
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
            )
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            self.slug = f"{slugify(self.title)}-{str(self.id)[:6]}"
        if not self.code:
            self.code = f"HT-{str(self.id)[:8].upper()}"
        super().save(*args, **kwargs)

    def recalculate_rating(self) -> None:
        """Recalculate rating_avg and review_count strictly from persisted Review rows."""
        from django.db.models import Avg, Count

        agg = self.reviews.aggregate(avg=Avg("rating"), cnt=Count("id"))
        self.review_count = int(agg["cnt"] or 0)
        self.rating_avg = round(float(agg["avg"] or 0.0), 2) if self.review_count > 0 else "0.00"
        self.save(update_fields=["rating_avg", "review_count", "updated_at"])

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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tour_packages"
        ordering = ["price_delta_vnd", "name"]
        constraints = [
            models.UniqueConstraint(fields=["tour", "code"], name="uq_tour_package_code"),
        ]

    def __str__(self) -> str:
        return f"{self.tour.title} - {self.name} (+{self.price_delta_vnd} VND)"


class SafetyRequirement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.OneToOneField(Tour, on_delete=models.CASCADE, related_name="safety_requirement")
    verified_organizer = models.BooleanField(default=True)
    supervisor_ratio = models.CharField(max_length=30, default="1:8")
    insurance_included = models.BooleanField(default=True)
    weather_alert_active = models.BooleanField(default=False)
    emergency_contact = models.CharField(max_length=80, default="1900-6868 (Trực cứu hộ 24/7)")
    medical_disclaimer = models.TextField(
        default="Hành trình tập trung nghỉ dưỡng tinh thần và kết nối thiên nhiên, không thay thế phác đồ điều trị y khoa."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "safety_requirements"
