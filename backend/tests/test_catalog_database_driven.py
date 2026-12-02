from tests.safety_fixtures import create_test_tour, verify_test_tour
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, IntegrityError, transaction
from django.test import override_settings
from rest_framework.test import APIClient

from apps.catalog.models import (
    Activity,
    Destination,
    FitnessLevel,
    Tour,
    TourActivity,
    TourStatus,
)
from apps.content.models import Review
from apps.identity.models import User, UserRole
from apps.inventory.models import DepartureStatus, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus


@pytest.mark.django_db
class TestDatabaseReadinessAndConstraints:
    def test_health_and_readiness_endpoints_on_postgres(self):
        client = APIClient()
        health_res = client.get("/api/v1/health/")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "ok"

        ready_res = client.get("/api/v1/ready/")
        assert ready_res.status_code == 200
        assert ready_res.json()["status"] == "ready"
        assert ready_res.json()["database"] == "ok"

    def test_readiness_returns_503_when_db_fails(self):
        client = APIClient()
        with patch("config.urls.connection.cursor", side_effect=DatabaseError("DB down")):
            res = client.get("/api/v1/ready/")
        assert res.status_code == 503
        assert res.json()["status"] == "not_ready"

    def test_tour_price_and_age_check_constraints_enforced_by_postgres(self):
        partner_user = User.objects.create_user(email="p_chk@test.local", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Eco Test",
            tax_code="TAX-CHK-1",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(name="Ninh Bình", slug="ninh-binh-chk", province="Ninh Bình")

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                create_test_tour(
                    partner=partner,
                    destination=dest,
                    title="Invalid Negative Price",
                    slug="invalid-neg-price",
                    base_price_vnd=-1000,
                )

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                create_test_tour(
                    partner=partner,
                    destination=dest,
                    title="Invalid Age Bounds",
                    slug="invalid-age-bounds",
                    base_price_vnd=1000000,
                    min_age=20,
                    max_age=10,
                )


@pytest.mark.django_db
class TestSeedDemoAndProductionGuard:
    @override_settings(DEBUG=True, ALLOW_DEMO_DATA=True)
    def test_seed_demo_is_idempotent_and_labeled(self):
        call_command("seed_demo")
        first_tours = Tour.objects.count()
        first_dests = Destination.objects.count()
        assert first_tours >= 2
        assert first_dests >= 2
        assert Tour.objects.filter(is_demo_data=False).count() == 0

        call_command("seed_demo")
        assert Tour.objects.count() == first_tours
        assert Destination.objects.count() == first_dests

    @override_settings(DEBUG=False, ALLOW_DEMO_DATA=False)
    def test_seed_demo_blocked_in_production_and_api_excludes_demo_data(self):
        with pytest.raises(CommandError):
            call_command("seed_demo")

        partner_user = User.objects.create_user(email="p_prod@test.local", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Verified Prod Partner",
            tax_code="TAX-PROD-1",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        demo_dest = Destination.objects.create(
            name="Demo Dest", slug="demo-dest", province="Lâm Đồng", is_demo_data=True
        )
        prod_dest = Destination.objects.create(
            name="Quảng Bình", slug="quang-binh", province="Quảng Bình", is_demo_data=False
        )
        create_test_tour(
            partner=partner,
            destination=demo_dest,
            title="[DEMO] Demo Tour",
            slug="demo-tour-hidden",
            base_price_vnd=1500000,
            status=TourStatus.PUBLISHED,
            is_demo_data=True,
        )
        create_test_tour(
            partner=partner,
            destination=prod_dest,
            title="Khám phá Hang Sơn Đoòng",
            slug="son-doong-real",
            base_price_vnd=15000000,
            status=TourStatus.PUBLISHED,
            is_demo_data=False,
        )

        client = APIClient()
        tours_res = client.get("/api/v1/catalog/tours/")
        assert tours_res.status_code == 200
        slugs = [item["slug"] for item in tours_res.json()["results"]]
        assert "son-doong-real" in slugs
        assert "demo-tour-hidden" not in slugs

        demo_detail = client.get("/api/v1/catalog/tours/demo-tour-hidden/")
        assert demo_detail.status_code == 404

        dest_res = client.get("/api/v1/catalog/destinations/")
        dest_slugs = [d["slug"] for d in dest_res.json()["results"]]
        assert "quang-binh" in dest_slugs
        assert "demo-dest" not in dest_slugs


@pytest.mark.django_db
class TestCatalogDatabaseDrivenAcceptance:
    def _setup_actors(self):
        admin_user = User.objects.create_superuser(email="admin@healing.test", password="AdminPass!2026")
        customer_user = User.objects.create_user(
            email="customer@healing.test", password="CustPass!2026", role=UserRole.CUSTOMER
        )
        partner_user = User.objects.create_user(
            email="partner@healing.test", password="PartPass!2026", role=UserRole.PARTNER
        )
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Healing Eco Co",
            tax_code="TAX-REAL-01",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        return admin_user, customer_user, partner

    @override_settings(ALLOW_DEMO_DATA=False)
    def test_empty_database_returns_empty_state_with_no_mock_data(self):
        client = APIClient()
        tours_res = client.get("/api/v1/catalog/tours/")
        assert tours_res.status_code == 200
        body = tours_res.json()
        assert body["results"] == []
        assert body["empty_state"] is True

        dest_res = client.get("/api/v1/catalog/destinations/")
        assert dest_res.status_code == 200
        assert dest_res.json()["results"] == []

    @override_settings(ALLOW_DEMO_DATA=False)
    def test_admin_crud_persistence_price_update_and_authorization(self):
        admin_user, customer_user, partner = self._setup_actors()

        # 1-2. Admin creates Destination & Tour via Django Admin
        admin_client = APIClient()
        admin_client.force_login(admin_user)
        # Django Admin now enforces the same second factor as operational APIs.
        session = admin_client.session
        session['mfa_verified'] = True
        session.save()

        dest_res = admin_client.post(
            "/admin/catalog/destination/add/",
            {
                "name": "Phú Yên - Gành Đá Đĩa",
                "slug": "phu-yen-ganh-da-dia",
                "province": "Phú Yên",
                "region": "CENTRAL",
                "summary": "Bờ biển hoang sơ bình minh sớm nhất Việt Nam.",
                "description": "Điểm đến chữa lành ven biển.",
                "hero_image_url": "/assets/hero-bg.jpg",
                "latitude": "13.351900",
                "longitude": "109.293900",
                "is_verified_safe": "on",
                "verification_evidence": "Synthetic admin destination inspection",
                "is_featured": "on",
            },
        )
        assert dest_res.status_code == 302
        dest = Destination.objects.get(slug="phu-yen-ganh-da-dia")

        tour_res = admin_client.post(
            "/admin/catalog/tour/add/",
            {
                "partner": str(partner.id),
                "destination": str(dest.id),
                "code": "HT-PY-01",
                "title": "Thiền Bình Minh Mũi Điện Phú Yên 2N1Đ",
                "slug": "thien-binh-minh-mui-dien-phu-yen",
                "summary": "Đón bình minh đầu tiên và nghỉ dưỡng sinh thái.",
                "description": "Chi tiết hành trình Phú Yên.",
                "duration_days": "2",
                "duration_nights": "1",
                "base_price_vnd": "2950000",
                "child_max_age": "17",
                "child_price_percent": "70",
                "surcharge_vnd": "0",
                "tax_basis_points": "0",
                "deposit_basis_points": "10000",
                "min_age": "10",
                "max_age": "65",
                "fitness_level": FitnessLevel.EASY,
                "pickup_point": "Tuy Hòa",
                "dropoff_point": "Tuy Hòa",
                "max_group_size": "14",
                "inclusions": "[]",
                "exclusions": "[]",
                "child_policy": "Theo người lớn",
                "cancellation_policy": "Hủy trước 7 ngày hoàn 100%",
                "weather_policy": "Dời lịch khi có bão",
                "insurance_info": "Có bảo hiểm",
                "status": TourStatus.DRAFT,
                "is_featured": "on",
                "rating_avg": "0.00",
                "review_count": "0",
                "images-TOTAL_FORMS": "0",
                "images-INITIAL_FORMS": "0",
                "images-MIN_NUM_FORMS": "0",
                "images-MAX_NUM_FORMS": "1000",
                "itineraries-TOTAL_FORMS": "0",
                "itineraries-INITIAL_FORMS": "0",
                "itineraries-MIN_NUM_FORMS": "0",
                "itineraries-MAX_NUM_FORMS": "1000",
                "packages-TOTAL_FORMS": "0",
                "packages-INITIAL_FORMS": "0",
                "packages-MIN_NUM_FORMS": "0",
                "packages-MAX_NUM_FORMS": "1000",
            },
        )
        assert tour_res.status_code == 302
        tour = Tour.objects.get(slug="thien-binh-minh-mui-dien-phu-yen")
        assert tour.base_price_vnd == 2950000
        assert tour.rating_avg == Decimal("0.00")
        assert tour.review_count == 0
        assert tour.status == TourStatus.DRAFT
        verify_test_tour(tour)

        # 4. Verify Django API returns the persisted Tour
        public_client = APIClient()
        api_list = public_client.get("/api/v1/catalog/tours/")
        assert api_list.status_code == 200
        assert len(api_list.json()["results"]) == 1
        assert api_list.json()["results"][0]["basePriceVnd"] == 2950000

        # 9. Unauthorized users (anonymous & customer) CANNOT update Tour
        anon_patch = public_client.patch(
            f"/api/v1/catalog/admin/tours/{tour.id}/",
            {"base_price_vnd": 100000},
            format="json",
        )
        assert anon_patch.status_code in (401, 403)

        cust_client = APIClient()
        cust_client.force_authenticate(user=customer_user)
        cust_patch = cust_client.patch(
            f"/api/v1/catalog/admin/tours/{tour.id}/",
            {"base_price_vnd": 100000},
            format="json",
        )
        assert cust_patch.status_code == 403

        # 6-7. Admin completes real session login + TOTP MFA and updates Tour price via API
        from apps.identity.mfa import _hotp
        import time

        admin_api = APIClient()
        admin_api.force_login(admin_user)
        enroll_res = admin_api.post("/api/v1/auth/mfa/enroll/", format="json")
        assert enroll_res.status_code == 200
        totp_code = _hotp(enroll_res.json()["secret"], int(time.time() // 30))
        verify_res = admin_api.post("/api/v1/auth/mfa/verify/", {"code": totp_code}, format="json")
        assert verify_res.status_code == 200
        admin_patch = admin_api.patch(
            f"/api/v1/catalog/admin/tours/{tour.id}/",
            {"base_price_vnd": 3250000},
            format="json",
        )
        assert admin_patch.status_code == 200
        assert admin_patch.json()["data"]["basePriceVnd"] == 3250000

        refetch = public_client.get(f"/api/v1/catalog/tours/{tour.slug}/")
        assert refetch.status_code == 200
        assert refetch.json()["data"]["basePriceVnd"] == 3250000

    @override_settings(ALLOW_DEMO_DATA=False)
    def test_draft_tours_hidden_from_public_and_filtering_sorting_pagination_and_real_ratings(self):
        _, customer_user, partner = self._setup_actors()
        dest = Destination.objects.create(name="Tây Bắc", slug="tay-bac", province="Lào Cai")
        act = Activity.objects.create(name="Trekking", slug="trekking")

        t_draft = create_test_tour(
            partner=partner,
            destination=dest,
            title="Draft Tour Secret",
            slug="draft-tour-secret",
            base_price_vnd=1000000,
            status=TourStatus.DRAFT,
        )
        t_low = create_test_tour(
            partner=partner,
            destination=dest,
            title="Tour A Giá Thấp",
            slug="tour-a-low",
            base_price_vnd=1500000,
            fitness_level=FitnessLevel.EASY,
            status=TourStatus.PUBLISHED,
        )
        t_high = create_test_tour(
            partner=partner,
            destination=dest,
            title="Tour B Giá Cao",
            slug="tour-b-high",
            base_price_vnd=4500000,
            fitness_level=FitnessLevel.CHALLENGING,
            status=TourStatus.PUBLISHED,
        )
        TourActivity.objects.create(tour=t_low, activity=act, is_primary=True)

        # Create real Review rows and verify rating_avg & review_count derive from DB
        Review.objects.create(tour=t_low, user=customer_user, rating=5, comment="Tuyệt vời", status='PUBLISHED')
        Review.objects.create(tour=t_low, user=customer_user, rating=4, comment="Rất tốt", status='PUBLISHED')
        t_low.recalculate_rating()
        t_low.refresh_from_db()
        assert t_low.review_count == 2
        assert t_low.rating_avg == Decimal("4.50")

        client = APIClient()
        # Draft tour must not appear in list or detail
        assert client.get(f"/api/v1/catalog/tours/{t_draft.slug}/").status_code == 404

        # Filter by activity & price & sort price_desc
        res_filtered = client.get("/api/v1/catalog/tours/?activity=trekking&minPriceVnd=1000000&maxPriceVnd=2000000")
        assert res_filtered.status_code == 200
        assert len(res_filtered.json()["results"]) == 1
        assert res_filtered.json()["results"][0]["slug"] == "tour-a-low"
        assert float(res_filtered.json()["results"][0]["verifiedRatingAvg"]) == 4.5
        assert res_filtered.json()["results"][0]["verifiedReviewCount"] == 2

        res_sorted = client.get("/api/v1/catalog/tours/?sort=price_desc&page=1&pageSize=1")
        assert res_sorted.status_code == 200
        assert res_sorted.json()["meta"]["totalItems"] == 2
        assert res_sorted.json()["meta"]["totalPages"] == 2
        assert res_sorted.json()["results"][0]["slug"] == "tour-b-high"
