import uuid
from django.conf import settings
from django.db import models
class SupportTicket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="support_tickets", null=True, blank=True)
    contact_email = models.EmailField(blank=True)
    booking = models.ForeignKey('booking.Booking', on_delete=models.PROTECT, null=True, blank=True)
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=30, default="OPEN", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: db_table = "support_tickets"


class TicketMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.ForeignKey(SupportTicket, on_delete=models.PROTECT, related_name='messages')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    body = models.TextField(max_length=5000)
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)
