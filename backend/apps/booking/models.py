import uuid
from django.conf import settings
from django.db import models


class BookingStatus(models.TextChoices):
    PENDING_PAYMENT = "PENDING_PAYMENT", "Pending payment"
    PENDING_CONFIRMATION = "PENDING_CONFIRMATION", "Pending confirmation"
    CONFIRMED = "CONFIRMED", "Confirmed"
    IN_PROGRESS = "IN_PROGRESS", "In progress"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    EXPIRED = "EXPIRED", "Expired"
    EXCEPTION_RECONCILE = "EXCEPTION_RECONCILE", "Exception reconcile"


class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking_code = models.CharField(max_length=40, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    departure = models.ForeignKey(
        "inventory.TourDeparture",
        on_delete=models.RESTRICT,
        related_name="bookings",
        null=True,
        blank=True,
    )
    package = models.ForeignKey(
        "catalog.TourPackage",
        on_delete=models.RESTRICT,
        related_name="bookings",
        null=True,
        blank=True,
    )
    hold = models.OneToOneField(
        "inventory.InventoryHold",
        on_delete=models.RESTRICT,
        related_name="booking",
        null=True,
        blank=True,
    )
    guest_count = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=32,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING_PAYMENT,
        db_index=True,
    )
    total_amount_vnd = models.BigIntegerField(default=0)
    discount_amount_vnd = models.BigIntegerField(default=0)
    final_amount_vnd = models.BigIntegerField(default=0)
    price_snapshot_jsonb = models.JSONField(default=dict, blank=True)
    policy_snapshot_jsonb = models.JSONField(default=dict, blank=True)
    contact_name = models.CharField(max_length=150, blank=True, default="")
    contact_email = models.EmailField(max_length=255, blank=True, default="")
    contact_phone = models.CharField(max_length=30, blank=True, default="")
    idempotency_key = models.CharField(max_length=128, blank=True, default="", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount_vnd__gte=0)
                & models.Q(discount_amount_vnd__gte=0)
                & models.Q(final_amount_vnd__gte=0),
                name="chk_booking_non_negative_amounts",
            )
        ]


class BookingGuest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="guests")
    full_name = models.CharField(max_length=150)
    age = models.PositiveSmallIntegerField()
    guardian_name = models.CharField(max_length=150, blank=True, default="")
    guardian_consent_confirmed = models.BooleanField(default=False)
    medical_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "booking_guests"


class BookingStatusHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=32, blank=True, default="")
    to_status = models.CharField(max_length=32)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="booking_status_changes",
    )
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "booking_status_history"
        ordering = ["created_at"]
