from rest_framework import serializers
from apps.inventory.models import TourDeparture
class TourDepartureSerializer(serializers.ModelSerializer):
    departureId = serializers.UUIDField(source="id", read_only=True)
    startDate = serializers.DateField(source="start_date", read_only=True)
    endDate = serializers.DateField(source="end_date", read_only=True)
    remainingSeats = serializers.IntegerField(source="remaining_seats", read_only=True)
    bookingCutoffAt = serializers.DateTimeField(source="booking_cutoff_at", read_only=True, allow_null=True)
    class Meta:
        model = TourDeparture
        fields = ["departureId", "startDate", "endDate", "max_capacity", "confirmed_seats", "active_hold_seats", "price_modifier_vnd", "remainingSeats", "status", "bookingCutoffAt"]
