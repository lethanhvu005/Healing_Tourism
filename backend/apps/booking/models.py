import uuid
from django.conf import settings
from django.db import models
class BookingStatus(models.TextChoices):
    PENDING_PAYMENT = "PENDING_PAYMENT", "Pending payment"
    CONFIRMED = "CONFIRMED", "Confirmed"
    CANCELLED = "CANCELLED", "Cancelled"
    COMPLETED = "COMPLETED", "Completed"
    EXCEPTION_RECONCILE = "EXCEPTION_RECONCILE", "Exception reconcile"
class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking_code = models.CharField(max_length=40, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(max_length=32, choices=BookingStatus.choices, default=BookingStatus.PENDING_PAYMENT)
    total_amount_vnd = models.BigIntegerField(default=0)
    final_amount_vnd = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: db_table = "bookings"
