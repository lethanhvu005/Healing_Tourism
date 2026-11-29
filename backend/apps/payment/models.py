import uuid
from django.db import models
class Refund(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey("booking.Booking", on_delete=models.PROTECT, related_name="refunds")
    amount_vnd = models.BigIntegerField()
    status = models.CharField(max_length=20, default="REQUESTED")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: db_table = "refunds"
