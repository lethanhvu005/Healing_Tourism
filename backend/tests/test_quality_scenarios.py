"""Explicit SRS scenario assertions; provider settlement is deliberately not simulated as complete."""
from unittest.mock import patch
import pytest
from rest_framework.test import APIClient
from apps.booking.models import Booking
from apps.identity.models import User
from apps.inventory.models import InventoryHold
from apps.payment.models import Refund, NotificationOutbox
from apps.payment.services import cancel_departure_for_weather_or_operator
from tests.test_checkout_recovery_and_worker import booking_context, hold
from tests.test_operations import client_for
from tests.test_payment_refund_lifecycle import payment_context, webhook


def test_tc02_sold_out_quote_and_hold_reject_without_extra_inventory(booking_context):
    _, departure, payload, customer = booking_context
    assert hold(customer, payload).status_code == 201
    other = APIClient()
    other.force_authenticate(User.objects.create_user(email='sold-out-other@example.test'))
    assert other.post('/api/v1/bookings/quote/', payload, format='json').status_code == 409
    rejected = hold(other, payload, key='sold-out-attempt')
    assert rejected.status_code == 409 and rejected.json()['code'] == 'SOLD_OUT'
    departure.refresh_from_db()
    assert departure.remaining_seats == 0 and departure.active_hold_seats == 1
    assert Booking.objects.count() == InventoryHold.objects.count() == 1


def test_tc14_weather_cancellation_rolls_back_then_closes_sales_and_requests_refund_once(payment_context):
    _, departure, booking, payment, event, customer = payment_context
    assert webhook(event).status_code == 200
    operator = User.objects.create_user(email='weather-operator@example.test', role='ADMIN')
    with patch('apps.payment.services.notify', side_effect=RuntimeError('Synthetic rollback')):
        with pytest.raises(RuntimeError):
            cancel_departure_for_weather_or_operator(actor=operator, departure_id=departure.pk, reason='Synthetic weather alert')
    departure.refresh_from_db(); booking.refresh_from_db()
    assert departure.status == 'OPEN' and booking.status == 'CONFIRMED'
    assert not Refund.objects.exists()
    assert not NotificationOutbox.objects.filter(event_type='DEPARTURE_WEATHER_CANCELLED').exists()
    url = f'/api/v1/payments/departures/{departure.pk}/weather-cancel/'
    assert customer.post(url, {'reason': 'Unauthorized'}, format='json').status_code == 403
    admin = client_for(operator)
    first = admin.post(url, {'reason': 'Synthetic weather alert'}, format='json')
    assert first.status_code == 200 and first.json()['cancelledBookingsCount'] == 1
    assert first.json()['refundsCreatedCount'] == 1
    second = admin.post(url, {'reason': 'Repeated alert'}, format='json')
    assert second.status_code == 200 and second.json()['cancelledBookingsCount'] == 0
    departure.refresh_from_db(); booking.refresh_from_db()
    assert departure.status == 'CANCELLED' and booking.status == 'CANCELLED'
    assert departure.confirmed_seats == departure.active_hold_seats == 0
    refund = Refund.objects.get()
    assert refund.amount_vnd == payment.amount_due_vnd and refund.status == 'APPROVED'
    assert not refund.provider_refund_ref
    assert NotificationOutbox.objects.filter(event_type='DEPARTURE_WEATHER_CANCELLED', recipient_user=booking.user).count() == 1
    quote = customer.post('/api/v1/bookings/quote/', {'departureId': str(departure.pk), 'guests': [{'fullName': 'Guest', 'age': 25}]}, format='json')
    assert quote.status_code == 409 and quote.json()['code'] == 'SOLD_OUT'
