from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import os
import subprocess
import sys
import time
from threading import Barrier

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection, connections
from django.utils import timezone
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingStatusHistory
from apps.booking.services import release_expired_holds, convert_active_hold_inventory
from apps.catalog.models import Destination, Tour, TourStatus
from apps.identity.models import User, UserRole
from apps.inventory.models import InventoryHold, MaintenanceHeartbeat, TourDeparture
from apps.partner.models import Partner
from tests.safety_fixtures import create_test_tour


@pytest.fixture
def booking_context(transactional_db):
    user = User.objects.create_user(email="checkout-customer@example.test")
    partner = Partner.objects.create(user=User.objects.create_user(email="checkout-partner@example.test", role=UserRole.PARTNER),
        company_name="Synthetic checkout operator", tax_code="CHECKOUT-001", verification_status="VERIFIED")
    destination = Destination.objects.create(name="Checkout site", slug="checkout-site", province="Test")
    tour = create_test_tour(partner=partner, destination=destination, title="Checkout test", slug="checkout-test", base_price_vnd=1000000, status=TourStatus.PUBLISHED)
    departure = TourDeparture.objects.create(tour=tour, start_date=timezone.localdate()+timedelta(days=20),
        end_date=timezone.localdate()+timedelta(days=21), max_capacity=1)
    payload = {"departureId": str(departure.pk), "guests": [{"fullName": "Synthetic guest", "age": 25}],
        "contactName": "Synthetic contact", "contactEmail": "contact@example.test", "contactPhone": "Test contact",
        "termsAccepted": True, "expectedAmountVnd": 1000000}
    client = APIClient()
    client.force_authenticate(user)
    return user, departure, payload, client


def hold(client, payload, key="checkout-attempt"):
    return client.post("/api/v1/bookings/holds/", payload, format="json", HTTP_IDEMPOTENCY_KEY=key)


def test_concurrent_retries_return_the_same_booking(booking_context):
    user, departure, payload, _ = booking_context
    barrier = Barrier(2)
    def request():
        try:
            client = APIClient()
            client.force_authenticate(user)
            barrier.wait(timeout=5)
            response = hold(client, payload)
            return response.status_code, response.json()["data"]["id"]
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: request(), range(2)))
    assert sorted(status for status, _ in results) == [200, 201]
    assert len({pk for _, pk in results}) == 1
    assert Booking.objects.count() == InventoryHold.objects.count() == 1
    departure.refresh_from_db()
    assert departure.active_hold_seats == 1


@pytest.mark.parametrize("field,value", [("contactName", "Changed"), ("contactEmail", "changed@example.test"), ("contactPhone", "Changed phone")])
def test_fingerprint_covers_every_contact_field(booking_context, field, value):
    _, departure, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    changed = {**payload, field: value}
    response = hold(client, changed)
    assert response.status_code == 409 and response.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert Booking.objects.count() == 1
    departure.refresh_from_db()
    assert departure.active_hold_seats == 1


@pytest.mark.parametrize("condition", ["past", "today", "cutoff"])
def test_closed_departure_not_quoted_held_or_recommended(booking_context, condition):
    _, departure, payload, client = booking_context
    if condition == "cutoff":
        departure.booking_cutoff_at = timezone.now()-timedelta(seconds=1)
    else:
        departure.start_date = timezone.localdate()-timedelta(days=int(condition == "past"))
    departure.save()
    quote = client.post("/api/v1/bookings/quote/", payload, format="json")
    assert quote.status_code == 422 and quote.json()["code"] == "BOOKING_CUTOFF"
    assert hold(client, payload).status_code == 422
    detail = client.get(f"/api/v1/catalog/tours/{departure.tour.slug}/").json()["data"]
    assert detail["nextOpenDeparture"] is None
    assert InventoryHold.objects.count() == 0


def test_quote_price_change_requires_customer_reconfirmation(booking_context):
    _, departure, payload, client = booking_context
    quote = client.post("/api/v1/bookings/quote/", payload, format="json")
    assert quote.status_code == 200
    assert quote.json()["data"]["finalAmountVnd"] == payload["expectedAmountVnd"]
    Tour.objects.filter(pk=departure.tour_id).update(base_price_vnd=1500000)
    response = hold(client, payload)
    assert response.status_code == 409 and response.json()["code"] == "PRICE_CHANGED"
    departure.refresh_from_db()
    assert departure.active_hold_seats == 0 and Booking.objects.count() == 0


def test_consent_required_and_booking_detail_is_owned_with_immutable_policy(booking_context):
    _, departure, payload, client = booking_context
    assert hold(client, {**payload, "termsAccepted": False}).status_code == 400
    assert InventoryHold.objects.count() == 0
    response = hold(client, payload)
    assert response.status_code == 201
    booking_id = response.json()["data"]["id"]
    detail = client.get(f"/api/v1/bookings/{booking_id}/").json()["data"]
    assert detail["guests"][0]["fullName"] == payload["guests"][0]["fullName"]
    assert detail["history"][0]["status"] == "PENDING_PAYMENT"
    assert detail["policySnapshot"]["termsAccepted"] is True
    snapshot = detail["policySnapshot"]
    Tour.objects.filter(pk=departure.tour_id).update(cancellation_policy="Changed future policy")
    assert client.get(f"/api/v1/bookings/{booking_id}/").json()["data"]["policySnapshot"] == snapshot
    other = APIClient()
    other.force_authenticate(User.objects.create_user(email="other-checkout@example.test"))
    assert other.get(f"/api/v1/bookings/{booking_id}/").status_code == 403


def test_expiry_worker_process_releases_once_and_recovers_after_restart(booking_context):
    _, departure, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    InventoryHold.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
    database = connection.settings_dict
    environment = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings.test"}
    for variable, key in [("POSTGRES_DB", "NAME"), ("POSTGRES_USER", "USER"), ("POSTGRES_PASSWORD", "PASSWORD"), ("POSTGRES_HOST", "HOST"), ("POSTGRES_PORT", "PORT")]:
        environment[variable] = str(database[key])
    for _ in range(2):
        previous = MaintenanceHeartbeat.objects.filter(name="expire_holds").values_list("last_finished_at", flat=True).first()
        process = subprocess.Popen([sys.executable, "manage.py", "expire_holds", "--loop", "--interval", "0.2"], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic()+10
            while time.monotonic() < deadline:
                heartbeat = MaintenanceHeartbeat.objects.filter(name="expire_holds").first()
                if heartbeat and heartbeat.last_finished_at and heartbeat.last_finished_at != previous:
                    break
                assert process.poll() is None
                time.sleep(0.1)
            else:
                pytest.fail("Worker did not persist a heartbeat")
        finally:
            process.terminate()
            process.wait(timeout=5)
        assert Booking.objects.get().status == "EXPIRED"
        departure.refresh_from_db()
        assert departure.active_hold_seats == 0
    assert BookingStatusHistory.objects.filter(to_status="EXPIRED").count() == 1
    assert release_expired_holds() == 0
    call_command("expire_holds", check=True)
    MaintenanceHeartbeat.objects.update(last_finished_at=timezone.now()-timedelta(minutes=2))
    with pytest.raises(CommandError):
        call_command("expire_holds", check=True)


def test_expiry_racing_inventory_conversion_cannot_confirm_an_expired_hold(booking_context):
    _, departure, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    stored = InventoryHold.objects.get()
    InventoryHold.objects.filter(pk=stored.pk).update(expires_at=timezone.now()-timedelta(seconds=1))
    barrier = Barrier(2)
    def run(action):
        try:
            barrier.wait(timeout=5)
            return action()
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        conversion = pool.submit(run, lambda: convert_active_hold_inventory(str(stored.pk)))
        expiry = pool.submit(run, release_expired_holds)
        assert conversion.result(timeout=10) is False
        assert expiry.result(timeout=10) == 1
    departure.refresh_from_db()
    assert departure.active_hold_seats == departure.confirmed_seats == 0
    assert InventoryHold.objects.get().status == "EXPIRED"


def test_inventory_conversion_is_idempotent_and_does_not_claim_payment(booking_context):
    _, departure, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    stored = InventoryHold.objects.get()
    assert convert_active_hold_inventory(str(stored.pk)) is True
    assert convert_active_hold_inventory(str(stored.pk)) is True
    assert release_expired_holds() == 0
    departure.refresh_from_db()
    assert departure.active_hold_seats == 0 and departure.confirmed_seats == 1
    assert Booking.objects.get().status == "PENDING_PAYMENT"


@pytest.mark.django_db(transaction=True)
def test_reseeding_demo_does_not_reset_live_inventory_counters():
    call_command("seed_demo")
    departure = TourDeparture.objects.first()
    TourDeparture.objects.filter(pk=departure.pk).update(active_hold_seats=3, confirmed_seats=4)
    call_command("seed_demo")
    departure.refresh_from_db()
    assert departure.active_hold_seats == 3 and departure.confirmed_seats == 4
