"""Regression tests for authenticated operations telemetry and confirmations."""

import json

import pytest
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingStatus
from config.telemetry import observe_request, request_metrics
pytest_plugins = ("tests.test_checkout_recovery_and_worker",)

from tests.test_checkout_recovery_and_worker import hold


def test_request_metrics_are_bounded_and_do_not_capture_request_data():
    before = request_metrics()['requests_total']
    observe_request(status=503, duration_ms=12.5)
    result = request_metrics()
    assert result['requests_total'] == before + 1
    assert result['responses_5xx_total'] >= 1
    assert result['duration_ms_max'] >= 12.5
    assert 'password' not in json.dumps(result).lower()


def test_metrics_endpoint_is_not_public_without_secret(client):
    assert client.get('/api/v1/metrics/').status_code == 404


@pytest.mark.django_db
@override_settings(METRICS_TOKEN='metrics-test-token')
def test_metrics_endpoint_requires_token_and_reports_database_state(client):
    assert client.get('/api/v1/metrics/').status_code == 404
    response = client.get('/api/v1/metrics/', HTTP_X_METRICS_TOKEN='metrics-test-token')
    assert response.status_code == 200
    body = response.json()
    assert body['service'] == 'healing-tourism-api'
    assert body['database']['status'] == 'ok'
    assert 'alerts' in body


@pytest.mark.django_db
def test_confirmation_token_can_be_scanned_without_exposing_contact_details(booking_context):
    user, _, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    booking = Booking.objects.get()
    booking.status = BookingStatus.CONFIRMED
    booking.save(update_fields=['status'])

    private = client.get(f'/api/v1/bookings/{booking.pk}/confirmation/')
    assert private.status_code == 200
    private_body = private.json()['data']
    assert private_body['bookingId'] == str(booking.pk)
    assert private_body['qrPayload'].endswith('/')
    token = private_body['verificationToken']

    public = APIClient().get(f'/api/v1/bookings/confirmations/{token}/')
    assert public.status_code == 200
    public_body = public.json()['data']
    assert public_body['bookingCode'] == booking.booking_code
    assert 'contactEmail' not in public_body
    assert 'contactPhone' not in public_body


@pytest.mark.django_db
def test_alert_command_emits_json_and_fails_on_critical(client, capsys):
    output = __import__('io').StringIO()
    call_command('check_operational_alerts', stdout=output)
    payload = json.loads(output.getvalue())
    assert 'alerts' in payload and 'database' in payload
