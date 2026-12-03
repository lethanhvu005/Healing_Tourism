import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class PaymentStatus(models.TextChoices):
    INITIATED = "INITIATED", "Initiated"
    PENDING = "PENDING", "Pending"
    SUCCEEDED = "SUCCEEDED", "Succeeded"
    FAILED = "FAILED", "Failed"
    RECONCILE_REQUIRED = "RECONCILE_REQUIRED", "Reconcile required"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "Partially refunded"
    REFUNDED = "REFUNDED", "Refunded"


class RefundStatus(models.TextChoices):
    REQUESTED = "REQUESTED", "Requested"
    UNDER_REVIEW = "UNDER_REVIEW", "Under review"
    APPROVED = "APPROVED", "Approved"
    PROCESSING = "PROCESSING", "Processing"
    RECONCILE_REQUIRED = "RECONCILE_REQUIRED", "Reconcile required"
    FAILED = "FAILED", "Failed (requires review)"
    COMPLETED = "COMPLETED", "Completed"
    REJECTED = "REJECTED", "Rejected"


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey("booking.Booking", on_delete=models.PROTECT, related_name="payments")
    provider = models.CharField(max_length=32, default="SANDBOX_PAY")
    payment_code = models.CharField(max_length=64, unique=True)
    amount_due_vnd = models.BigIntegerField()
    amount_paid_vnd = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=8, default="VND")
    is_deposit = models.BooleanField(default=False)
    status = models.CharField(
        max_length=32,
        choices=PaymentStatus.choices,
        default=PaymentStatus.INITIATED,
        db_index=True,
    )
    checkout_url = models.CharField(max_length=2048, blank=True, default="")
    idempotency_key = models.CharField(max_length=128, blank=True, default="", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_due_vnd__gte=0) & models.Q(amount_paid_vnd__gte=0),
                name="chk_payment_non_negative_amounts",
            ),
            models.UniqueConstraint(fields=['booking', 'idempotency_key'], condition=~models.Q(idempotency_key=''), name='uq_payment_booking_attempt'),
        ]


class PaymentTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="transactions", null=True, blank=True)
    booking = models.ForeignKey("booking.Booking", on_delete=models.PROTECT, related_name="payment_transactions", null=True, blank=True)
    provider_event_id = models.CharField(max_length=128, unique=True)
    payload_hash = models.CharField(max_length=64, default="")
    provider_txn_ref = models.CharField(max_length=128, blank=True, default="")
    event_type = models.CharField(max_length=64)
    amount_vnd = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=8, default="VND")
    outcome = models.CharField(max_length=40)
    raw_payload_jsonb = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payment_transactions"
        ordering = ["-created_at"]


class Refund(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey("booking.Booking", on_delete=models.PROTECT, related_name="refunds")
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds", null=True, blank=True)
    amount_vnd = models.BigIntegerField()
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=RefundStatus.choices,
        default=RefundStatus.REQUESTED,
        db_index=True,
    )
    provider_refund_ref = models.CharField(max_length=128, blank=True, default="")
    provider_requested_at = models.DateTimeField(null=True, blank=True)
    idempotency_key = models.CharField(max_length=128, blank=True, default="")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_refunds",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_refunds",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "refunds"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount_vnd__gt=0), name="chk_refund_positive_amount"),
            models.UniqueConstraint(fields=['booking', 'idempotency_key'], condition=~models.Q(idempotency_key=''), name='uq_refund_booking_attempt'),
        ]


class NotificationOutbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dedup_key = models.CharField(max_length=160, unique=True)
    recipient_email = models.EmailField(max_length=255, blank=True, default="")
    recipient_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='notifications')
    read_at = models.DateTimeField(null=True, blank=True)
    event_type = models.CharField(max_length=64)
    payload_jsonb = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=24, default="PENDING", db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    last_error = models.CharField(max_length=80, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "notification_outbox"
        ordering = ["created_at"]
