import uuid
from django.conf import settings
from django.db import models


class DepartureStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    OPEN = "OPEN", "Open"
    FULL = "FULL", "Full"
    CANCELLED = "CANCELLED", "Cancelled"
    COMPLETED = "COMPLETED", "Completed"


class HoldStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    CONVERTED = "CONVERTED", "Converted"
    EXPIRED = "EXPIRED", "Expired"
    RELEASED = "RELEASED", "Released"


class TourDeparture(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey("catalog.Tour", on_delete=models.CASCADE, related_name="departures")
    start_date = models.DateField(db_index=True)
    end_date = models.DateField()
    booking_cutoff_at = models.DateTimeField(null=True, blank=True)
    max_capacity = models.PositiveIntegerField()
    confirmed_seats = models.PositiveIntegerField(default=0)
    active_hold_seats = models.PositiveIntegerField(default=0)
    price_modifier_vnd = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=DepartureStatus.choices,
        default=DepartureStatus.OPEN,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tour_departures"
        ordering = ["start_date", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="chk_departure_date_order"),
            models.CheckConstraint(condition=models.Q(confirmed_seats__lte=models.F("max_capacity")), name="chk_departure_capacity"),
            models.CheckConstraint(
                condition=models.Q(confirmed_seats__gte=0)
                & models.Q(active_hold_seats__gte=0)
                & models.Q(max_capacity__gte=models.F("confirmed_seats") + models.F("active_hold_seats")),
                name="chk_departure_total_capacity",
            ),
        ]

    @property
    def remaining_seats(self) -> int:
        return max(0, self.max_capacity - self.confirmed_seats - self.active_hold_seats)


class InventoryHold(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    departure = models.ForeignKey(TourDeparture, on_delete=models.RESTRICT, related_name="holds")
    package = models.ForeignKey("catalog.TourPackage", on_delete=models.RESTRICT, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inventory_holds")
    seats = models.PositiveIntegerField()
    idempotency_key = models.CharField(max_length=128)
    request_fingerprint = models.CharField(max_length=64)
    status = models.CharField(max_length=20, choices=HoldStatus.choices, default=HoldStatus.ACTIVE, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_holds"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(seats__gt=0), name="chk_hold_seats_positive"),
            models.UniqueConstraint(fields=["user", "idempotency_key"], name="uq_hold_user_idempotency"),
        ]


class PackageQuota(models.Model):
    departure = models.ForeignKey(TourDeparture, on_delete=models.CASCADE, related_name="package_quotas")
    package = models.ForeignKey("catalog.TourPackage", on_delete=models.PROTECT, related_name="quotas")
    capacity = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["departure", "package"], name="uq_departure_package_quota")]

    def clean(self):
        from django.core.exceptions import ValidationError
        from django.db.models import Sum
        super().clean()
        if self.departure_id and self.package_id:
            if self.departure.tour_id != self.package.tour_id:
                raise ValidationError("Gói và lịch khởi hành phải thuộc cùng tour.")
            used = InventoryHold.objects.filter(departure_id=self.departure_id, package_id=self.package_id,
                status__in=[HoldStatus.ACTIVE, HoldStatus.CONVERTED]).aggregate(total=Sum("seats"))["total"] or 0
            if self.capacity is not None and self.capacity < used:
                raise ValidationError("Quota không được thấp hơn số chỗ đã giữ/xác nhận.")
            previous = type(self).objects.filter(pk=self.pk).first() if self.pk else None
            if previous and (previous.departure_id != self.departure_id or previous.package_id != self.package_id):
                raise ValidationError("Tạo quota mới thay vì chuyển quota sang lịch/gói khác.")

    def save(self, *args, **kwargs):
        from django.db import transaction
        with transaction.atomic():
            TourDeparture.objects.select_for_update().get(pk=self.departure_id)
            self.full_clean()
            super().save(*args, **kwargs)


class DepartureGuideRole(models.TextChoices):
    LEAD = "LEAD", "Lead"
    PRIMARY = "PRIMARY", "Primary"
    ASSISTANT = "ASSISTANT", "Assistant"


class DepartureGuideStatus(models.TextChoices):
    ASSIGNED = "ASSIGNED", "Assigned"
    CANCELLED = "CANCELLED", "Cancelled"


class DepartureGuide(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    departure = models.ForeignKey(TourDeparture, on_delete=models.CASCADE, related_name="departure_guides")
    guide = models.ForeignKey("partner.GuideProfile", on_delete=models.PROTECT, related_name="departure_assignments")
    role = models.CharField(max_length=16, choices=DepartureGuideRole.choices, default=DepartureGuideRole.LEAD)
    status = models.CharField(
        max_length=16,
        choices=DepartureGuideStatus.choices,
        default=DepartureGuideStatus.ASSIGNED,
        db_index=True,
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "departure_guides"
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["departure", "guide"],
                condition=models.Q(status="ASSIGNED"),
                name="uq_active_departure_guide",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.departure_id} -> {self.guide_id} ({self.role}/{self.status})"


class MaintenanceHeartbeat(models.Model):
    name = models.CharField(max_length=80, primary_key=True)
    last_started_at = models.DateTimeField(null=True)
    last_finished_at = models.DateTimeField(null=True)
    last_error = models.CharField(max_length=80, blank=True, default="")
    released_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "maintenance_heartbeats"
