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


class MaintenanceHeartbeat(models.Model):
    name = models.CharField(max_length=80, primary_key=True)
    last_started_at = models.DateTimeField(null=True)
    last_finished_at = models.DateTimeField(null=True)
    last_error = models.CharField(max_length=80, blank=True, default="")
    released_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "maintenance_heartbeats"
