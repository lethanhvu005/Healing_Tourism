from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.core.exceptions import ValidationError
from django.db import connections
from django.utils import timezone
from rest_framework.test import APIClient

from apps.booking.models import Booking, Voucher, VoucherRedemption
from apps.booking.services import release_expired_holds, convert_active_hold_inventory
from apps.catalog.models import Tour, TourPackage
from apps.identity.models import User
from apps.inventory.models import TourDeparture, PackageQuota, InventoryHold
from tests.test_checkout_recovery_and_worker import booking_context, hold


@pytest.fixture
def pricing(booking_context):
    user, departure, payload, client = booking_context
    TourDeparture.objects.filter(pk=departure.pk).update(max_capacity=10)
    package = TourPackage.objects.create(tour=departure.tour, code="PRICING", name="Configured package", price_delta_vnd=100000)
    payload = {**payload, "packageId": str(package.pk)}
    payload.pop("expectedAmountVnd")
    return user, departure, package, payload, client


def voucher(**overrides):
    values = dict(code="SYNTHETIC10", kind="PERCENT", value=10, starts_at=timezone.now()-timedelta(days=1),
        ends_at=timezone.now()+timedelta(days=1), total_limit=10, per_user_limit=2)
    return Voucher.objects.create(**{**values, **overrides})


def quote(client, payload):
    return client.post("/api/v1/bookings/quote/", payload, format="json")


def test_db_pricing_rules_quote_hold_catalog_and_immutable_snapshot(pricing):
    _, departure, package, payload, client = pricing
    Tour.objects.filter(pk=departure.tour_id).update(child_max_age=15, child_price_percent=50,
        surcharge_vnd=100000, tax_basis_points=1000, deposit_basis_points=3000)
    TourDeparture.objects.filter(pk=departure.pk).update(price_modifier_vnd=200000)
    offer = voucher(max_discount_vnd=300000)
    payload["voucherCode"] = offer.code.lower()
    payload["guests"] = [{"fullName": "Child", "age": 15, "guardianName": "Adult", "guardianConsentConfirmed": True},
                         {"fullName": "Adult tariff minor", "age": 16, "guardianName": "Adult", "guardianConsentConfirmed": True},
                         {"fullName": "Adult", "age": 30}]
    result = quote(client, payload)
    assert result.status_code == 200, result.json()
    q = result.json()["data"]
    assert (q["childCount"], q["adultCount"], q["childUnitVnd"], q["adultUnitVnd"]) == (1, 2, 650000, 1300000)
    assert q["subtotalAmountVnd"] == 3250000 and q["taxAmountVnd"] == 335000
    assert q["discountAmountVnd"] == 300000 and q["finalAmountVnd"] == 3385000
    assert q["depositAmountVnd"] == 1015500
    assert not VoucherRedemption.objects.exists()  # A quote does not reserve usage.
    payload["expectedAmountVnd"] = q["finalAmountVnd"]
    response = hold(client, payload)
    assert response.status_code == 201, response.json()
    snapshot = Booking.objects.get().price_snapshot_jsonb
    for key in q:
        assert snapshot[key] == q[key]
    assert VoucherRedemption.objects.get().discount_vnd == 300000
    Tour.objects.filter(pk=departure.tour_id).update(child_price_percent=20, surcharge_vnd=0)
    TourPackage.objects.filter(pk=package.pk).update(price_delta_vnd=0, conditions="New future terms")
    offer.value = 5
    offer.save()
    assert Booking.objects.get().price_snapshot_jsonb == snapshot
    detail = client.get(f"/api/v1/catalog/tours/{departure.tour.slug}/").json()["data"]
    assert detail["packages"][0]["childPriceVnd"] == 200000


@pytest.mark.parametrize("changes,code", [
    ({"is_active": False}, "INVALID_VOUCHER"),
    ({"ends_at": timezone.now()-timedelta(seconds=1)}, "INVALID_VOUCHER"),
    ({"starts_at": timezone.now()+timedelta(hours=1)}, "INVALID_VOUCHER"),
    ({"min_amount_vnd": 2000000}, "VOUCHER_CONDITIONS"),
])
def test_voucher_invalid_conditions_fail_without_reservation(pricing, changes, code):
    _, departure, _, payload, client = pricing
    offer = voucher(**changes)
    payload["voucherCode"] = offer.code
    assert quote(client, payload).json()["code"] == code
    assert hold(client, payload).json()["code"] == code
    assert not Booking.objects.exists() and not VoucherRedemption.objects.exists()
    departure.refresh_from_db()
    assert departure.active_hold_seats == 0


def test_unknown_voucher_and_anonymous_quote_are_rejected(pricing):
    _, _, _, payload, client = pricing
    payload["voucherCode"] = "NOT-A-VOUCHER"
    assert quote(client, payload).json()["code"] == "INVALID_VOUCHER"
    assert quote(APIClient(), payload).json()["code"] == "VOUCHER_LOGIN_REQUIRED"


def test_fixed_voucher_capped_at_total_and_per_user_limit_released_on_expiry(pricing):
    _, departure, _, payload, client = pricing
    offer = voucher(kind="FIXED", value=9999999, per_user_limit=1)
    payload["voucherCode"] = offer.code
    q = quote(client, payload).json()["data"]
    assert q["finalAmountVnd"] == 0 and q["discountAmountVnd"] == q["totalAmountVnd"]
    assert hold(client, payload).status_code == 201
    assert hold(client, payload).status_code == 200
    assert VoucherRedemption.objects.count() == 1
    assert quote(client, payload).json()["code"] == "VOUCHER_LIMIT"
    InventoryHold.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
    assert release_expired_holds() == 1
    assert VoucherRedemption.objects.get().status == "RELEASED"
    assert quote(client, payload).status_code == 200
    assert hold(client, payload, "new-attempt").status_code == 201


def test_voucher_edit_after_quote_requires_requote(pricing):
    _, _, _, payload, client = pricing
    offer = voucher()
    payload["voucherCode"] = offer.code
    payload["expectedAmountVnd"] = quote(client, payload).json()["data"]["finalAmountVnd"]
    offer.value = 20
    offer.save()
    assert hold(client, payload).json()["code"] == "PRICE_CHANGED"
    assert not VoucherRedemption.objects.exists()


def test_concurrent_redemption_on_different_departures_reserves_last_use_once(pricing):
    _, departure, _, payload, _ = pricing
    offer = voucher(total_limit=1)
    second = TourDeparture.objects.create(tour=departure.tour, start_date=departure.start_date+timedelta(days=1),
        end_date=departure.end_date+timedelta(days=1), max_capacity=5)
    users = [User.objects.create_user(email=f"voucher-race-{i}@example.test") for i in range(2)]
    barrier = Barrier(2)
    def attempt(index):
        try:
            client = APIClient()
            client.force_authenticate(users[index])
            body = {**payload, "departureId": str([departure, second][index].pk), "voucherCode": offer.code}
            barrier.wait(timeout=5)
            return hold(client, body, f"race-{index}").status_code
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [201, 409]
    assert VoucherRedemption.objects.count() == Booking.objects.count() == 1
    assert sum(TourDeparture.objects.values_list("active_hold_seats", flat=True)) == 1


def test_package_quota_shared_departure_pool_and_expiry(pricing):
    user, departure, package, payload, client = pricing
    quota = PackageQuota.objects.create(departure=departure, package=package, capacity=1)
    barrier = Barrier(2)
    def attempt(index):
        try:
            c = APIClient()
            c.force_authenticate(user)
            barrier.wait(timeout=5)
            return hold(c, payload, f"quota-{index}").status_code
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [201, 409]
    assert quote(client, payload).json()["code"] == "PACKAGE_SOLD_OUT"
    quota.capacity = 0
    with pytest.raises(ValidationError):
        quota.save()
    assert hold(client, {**payload, "packageId": None}, "basic-other-pool").status_code == 201
    departure.refresh_from_db()
    assert departure.active_hold_seats == 2
    InventoryHold.objects.filter(package=package).update(expires_at=timezone.now()-timedelta(seconds=1))
    assert release_expired_holds() == 1
    assert quote(client, payload).status_code == 200


def test_package_conditions_invalid_price_and_conversion_consumption(pricing):
    _, departure, package, payload, client = pricing
    package.min_party_size = 2
    package.save()
    assert quote(client, payload).json()["code"] == "PACKAGE_CONDITIONS"
    assert hold(client, payload).json()["code"] == "PACKAGE_CONDITIONS"
    package.min_party_size = 1
    package.price_delta_vnd = -2000000
    package.save()
    assert quote(client, payload).json()["code"] == "INVALID_PRICE"
    assert hold(client, payload).json()["code"] == "INVALID_PRICE"
    assert not InventoryHold.objects.exists()
    package.price_delta_vnd = 0
    package.save()
    offer = voucher(total_limit=1)
    payload["voucherCode"] = offer.code
    assert hold(client, payload).status_code == 201
    stored = InventoryHold.objects.get()
    assert convert_active_hold_inventory(stored.pk)
    assert VoucherRedemption.objects.get().status == "USED"
    assert release_expired_holds() == 0
    assert quote(client, payload).json()["code"] == "VOUCHER_LIMIT"
