from django.db.models import Q
from django.utils import timezone
from config.exceptions import DomainError
from apps.inventory.models import TourDeparture, DepartureStatus


def bookable_departures():
    return TourDeparture.objects.filter(status=DepartureStatus.OPEN, start_date__gt=timezone.localdate()).filter(
        Q(booking_cutoff_at__isnull=True) | Q(booking_cutoff_at__gt=timezone.now()))


def validate_departure(departure, guest_count):
    if departure.start_date <= timezone.localdate() or (departure.booking_cutoff_at and departure.booking_cutoff_at <= timezone.now()):
        raise DomainError(detail="Lịch khởi hành đã qua hạn nhận đặt chỗ.", code="BOOKING_CUTOFF", status_code=422)
    if departure.status != DepartureStatus.OPEN or departure.remaining_seats < guest_count:
        raise DomainError(detail="Lịch khởi hành đã đóng hoặc không đủ chỗ.", code="SOLD_OUT", status_code=409)
