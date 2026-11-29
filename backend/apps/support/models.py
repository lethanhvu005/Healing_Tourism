import uuid
from django.conf import settings
from django.db import models
class SupportTicket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="support_tickets")
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=30, default="OPEN", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: db_table = "support_tickets"
