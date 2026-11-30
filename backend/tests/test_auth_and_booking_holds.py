from tests.safety_fixtures import create_test_tour
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from django.db import connections
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingStatus
from apps.booking.services import release_expired_holds
from apps.catalog.models import Destination, Tour, TourPackage, TourStatus
from apps.content.models import Favorite
from apps.identity.models import User, UserRole
from apps.inventory.models import DepartureStatus, HoldStatus, InventoryHold, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus


@pytest.mark.django_db
class TestSlice2AuthProfileAndFavorites:
    @override_settings(ALLOW_DEMO_DATA=False)
    def test_register_login_profile_and_favorites_persistence(self):
        client = APIClient()

        # Register customer
        reg = client.post(
            "/api/v1/auth/register/",
            {
                "email": "khach1@healing.test",
                "password": "StrongPass!2026",
                "fullName": "Nguyễn Minh An",
                "phone": "0909123456",
            },
            format="json",
        )
        assert reg.status_code == 201
        assert reg.json()["data"]["role"] == UserRole.CUSTOMER

        # Me endpoint reflects persisted user & profile
        me = client.get("/api/v1/auth/me/")
        assert me.status_code == 200
        assert me.json()["data"]["email"] == "khach1@healing.test"

        # Create real tour in DB and test Favorites
        partner_user = User.objects.create_user(email="p_fav@healing.test", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Eco Fav",
            tax_code="TAX-FAV-1",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(name="Sa Pa", slug="sa-pa", province="Lào Cai")
        tour = create_test_tour(
            partner=partner,
            destination=dest,
            title="Trekking Sa Pa",
            slug="trekking-sa-pa",
            base_price_vnd=2100000,
            status=TourStatus.PUBLISHED,
        )

        fav_add = client.post("/api/v1/me/favorites/", {"tourId": str(tour.id)}, format="json")
        assert fav_add.status_code == 201
        assert Favorite.objects.count() == 1

        fav_list = client.get("/api/v1/me/favorites/")
        assert fav_list.status_code == 200
        assert len(fav_list.json()["results"]) == 1

        fav_del = client.delete(f"/api/v1/me/favorites/{tour.id}/")
        assert fav_del.status_code == 200
        assert Favorite.objects.count() == 0

        # Logout revokes session
        client.post("/api/v1/auth/logout/")
        assert client.get("/api/v1/auth/me/").status_code == 401


@pytest.mark.django_db(transaction=True)
class TestSlice3AtomicBookingHoldAndConcurrency:
    def _create_open_departure(self, max_capacity: int = 1):
        partner_user = User.objects.create_user(email=f"p_{max_capacity}@healing.test", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Verified Eco",
            tax_code=f"TAX-BK-{max_capacity}-{partner_user.id.hex[:6]}",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(
            name="Tà Năng",
            slug=f"ta-nang-{partner_user.id.hex[:6]}",
            province="Lâm Đồng",
        )
        tour = create_test_tour(
            partner=partner,
            destination=dest,
            title="Trekking Tà Năng - Phan Dũng",
            slug=f"ta-nang-phan-dung-{partner_user.id.hex[:6]}",
            base_price_vnd=3000000,
            min_age=12,
            max_age=60,
            require_guardian_consent=True,
            status=TourStatus.PUBLISHED,
        )
        pkg = TourPackage.objects.create(
            tour=tour,
            name="Gói Tiêu Chuẩn",
            code="STD",
            price_delta_vnd=200000,
        )
        dep = TourDeparture.objects.create(
            tour=tour,
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=12),
            max_capacity=max_capacity,
            confirmed_seats=0,
            active_hold_seats=0,
            status=DepartureStatus.OPEN,
        )
        return tour, pkg, dep

    @override_settings(ALLOW_DEMO_DATA=False)
    def test_tc03_last_seat_race_concurrency_zero_overbooking_on_postgres(self):
        _, pkg, dep = self._create_open_departure(max_capacity=1)
        u1 = User.objects.create_user(email="race1@healing.test", password="Pass!2026", role=UserRole.CUSTOMER)
        u2 = User.objects.create_user(email="race2@healing.test", password="Pass!2026", role=UserRole.CUSTOMER)

        def attempt_hold(user: User, key: str) -> int:
            connections.close_all()
            c = APIClient()
            c.force_authenticate(user=user)
            res = c.post(
                "/api/v1/bookings/holds/",
                {
                    "departureId": str(dep.id),
                    "packageId": str(pkg.id),
                    "guests": [{"fullName": user.email, "age": 26}],
                    "contactName": user.email,
                    "contactEmail": user.email,
                    "contactPhone": "0909000111", "termsAccepted": True,
                },
                format="json",
                HTTP_IDEMPOTENCY_KEY=key,
            )
            connections.close_all()
            return res.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(attempt_hold, u1, "idem-race-1")
            f2 = pool.submit(attempt_hold, u2, "idem-race-2")
            codes = sorted([f1.result(), f2.result()])

        assert codes == [201, 409]
        dep.refresh_from_db()
        assert dep.active_hold_seats == 1
        assert dep.confirmed_seats + dep.active_hold_seats <= dep.max_capacity

    @override_settings(ALLOW_DEMO_DATA=False)
    def test_tc08_tc13_tc15_tc16_idempotency_guardian_expiry_and_price_snapshot(self):
        tour, pkg, dep = self._create_open_departure(max_capacity=4)
        user = User.objects.create_user(email="booker@healing.test", password="Pass!2026", role=UserRole.CUSTOMER)
        other_user = User.objects.create_user(email="other@healing.test", password="Pass!2026", role=UserRole.CUSTOMER)

        client = APIClient()
        client.force_authenticate(user=user)

        # TC-15: Underage guest without guardian consent must be blocked at server
        bad_guest = client.post(
            "/api/v1/bookings/holds/",
            {
                "departureId": str(dep.id),
                "packageId": str(pkg.id),
                "guests": [{"fullName": "Bé An", "age": 14}],
                "contactName": "Phụ huynh",
                "contactEmail": "booker@healing.test",
                "contactPhone": "0909111222", "termsAccepted": True,
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="idem-underage-1",
        )
        assert bad_guest.status_code == 422

        # Valid hold with 1 adult (3,200,000 VND)
        payload = {
            "departureId": str(dep.id),
            "packageId": str(pkg.id),
            "guests": [{"fullName": "Trần Văn Bình", "age": 28}],
            "contactName": "Trần Văn Bình",
            "contactEmail": "booker@healing.test",
            "contactPhone": "0909111222", "termsAccepted": True,
        }
        created = client.post("/api/v1/bookings/holds/", payload, format="json", HTTP_IDEMPOTENCY_KEY="idem-valid-1")
        assert created.status_code == 201
        assert created.json()["data"]["finalAmountVnd"] == 3200000
        booking_id = created.json()["data"]["id"]

        # TC-13: Same Idempotency-Key + same payload replays exact booking without double-holding seats
        replay = client.post("/api/v1/bookings/holds/", payload, format="json", HTTP_IDEMPOTENCY_KEY="idem-valid-1")
        assert replay.status_code == 200
        assert replay.json()["data"]["id"] == booking_id
        assert replay.json()["data"]["idempotentReplay"] is True
        dep.refresh_from_db()
        assert dep.active_hold_seats == 1

        # Cross-user object access blocked (403)
        other_client = APIClient()
        other_client.force_authenticate(user=other_user)
        assert other_client.get(f"/api/v1/bookings/{booking_id}/").status_code == 403

        # TC-16: Admin updates tour price -> existing booking snapshot stays 3,200,000 VND
        tour.base_price_vnd = 5500000
        tour.save()
        fetched = client.get(f"/api/v1/bookings/{booking_id}/")
        assert fetched.status_code == 200
        assert fetched.json()["data"]["finalAmountVnd"] == 3200000

        # TC-08: Hold expiry releases seats idempotently
        InventoryHold.objects.filter(booking__id=booking_id).update(expires_at=timezone.now() - timedelta(minutes=1))
        released = release_expired_holds()
        assert released == 1
        dep.refresh_from_db()
        assert dep.active_hold_seats == 0
        assert Booking.objects.get(id=booking_id).status == BookingStatus.EXPIRED
        assert release_expired_holds() == 0
