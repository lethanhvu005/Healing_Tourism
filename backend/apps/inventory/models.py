import uuid
from django.db import models

class DepartureStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    OPEN = "OPEN", "Open"
    FULL = "FULL", "Full"
    CANCELLED = "CANCELLED", "Cancelled"
    COMPLETED = "COMPLETED", "Completed"

class TourDeparture(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tour = models.ForeignKey("catalog.Tour", on_delete=models.CASCADE, related_name="departures")
    start_date = models.DateField(db_index=True)
    end_date = models.DateField()
    max_capacity = models.PositiveIntegerField()
    confirmed_seats = models.PositiveIntegerField(default=0)
    active_hold_seats = models.PositiveIntegerField(default=0)
    price_modifier_vnd = models.BigIntegerField(default=0)
    status = models.CharField(max_length=20, choices=DepartureStatus.choices, default=DepartureStatus.OPEN, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        db_table = "tour_departures"
        ordering = ["start_date", "id"]
        constraints = [models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="chk_departure_date_order"), models.CheckConstraint(condition=models.Q(confirmed_seats__lte=models.F("max_capacity")), name="chk_departure_capacity")]
    @property
    def remaining_seats(self):
        return max(0, self.max_capacity - self.confirmed_seats - self.active_hold_seats)
