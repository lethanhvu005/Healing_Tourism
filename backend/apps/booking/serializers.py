from rest_framework import serializers
from apps.booking.models import Booking
class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["id", "booking_code", "status", "total_amount_vnd", "final_amount_vnd", "created_at"]
