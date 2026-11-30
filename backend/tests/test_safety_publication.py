from datetime import date, timedelta
import time

import pytest
from django.core.exceptions import ValidationError
from django.test import override_settings
from rest_framework.test import APIClient

from apps.catalog.models import Destination, SafetyRequirement, Tour, TourStatus
from apps.catalog.safety import publish_tour, safety_verified
from apps.catalog.serializers import TourDetailSerializer
from apps.identity.mfa import _hotp
from apps.identity.models import AuditLog, User, UserRole
from apps.inventory.models import InventoryHold, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus
from config.exceptions import DomainError
from tests.safety_fixtures import verify_test_tour


@pytest.fixture
def draft(db):
    partner = Partner.objects.create(user=User.objects.create_user(email="operator@example.test", role=UserRole.PARTNER),
        company_name="Synthetic operator", tax_code="SAFETY-TEST", verification_status=PartnerVerificationStatus.VERIFIED)
    destination = Destination.objects.create(name="Test destination", slug="test-destination", province="Test province")
    return Tour.objects.create(title="Synthetic tour", slug="synthetic-tour", partner=partner, destination=destination, base_price_vnd=1000000)


def admin_session():
    user = User.objects.create_superuser(email="review-admin@example.test", password="SyntheticAdmin!239")
    client = APIClient()
    client.force_login(user)
    enrollment = client.post("/api/v1/auth/mfa/enroll/", format="json")
    assert enrollment.status_code == 200
    assert client.post("/api/v1/auth/mfa/verify/", {"code": _hotp(enrollment.json()["secret"], int(time.time() // 30))}, format="json").status_code == 200
    return user, client


def test_unknown_defaults_never_claim_verification_or_insurance(draft):
    assert draft.status == TourStatus.DRAFT
    assert draft.insurance_info == ""
    assert draft.destination.latitude is None and draft.destination.longitude is None
    assert not draft.destination.is_verified_safe
    data = TourDetailSerializer(draft).data
    assert data["safetySummary"]["organizerVerified"] is False
    assert data["safetyRequirements"]["verifiedOrganizer"] is False
    assert data["safetyRequirements"]["insuranceIncluded"] is False
    assert data["safetyRequirements"]["emergencyContact"] == ""
    safety = SafetyRequirement.objects.create(tour=draft)
    assert not safety.verified_organizer and not safety.insurance_included
    assert safety.supervisor_ratio == safety.emergency_contact == ""


def test_every_publish_entry_rejects_missing_safety(draft):
    admin, client = admin_session()
    for suffix, method in [("", "patch"), ("approve/", "post")]:
        response = getattr(client, method)(f"/api/v1/catalog/admin/tours/{draft.pk}/{suffix}", {"status": "PUBLISHED"}, format="json")
        assert response.status_code == 422
        assert response.json()["code"] == "SAFETY_NOT_VERIFIED"
    with pytest.raises(DomainError):
        publish_tour(draft, actor=admin)
    with pytest.raises(DomainError):
        draft.save(actor=admin)
    with pytest.raises(ValidationError):
        draft.full_clean()
    with pytest.raises(ValidationError):
        Tour.objects.filter(pk=draft.pk).update(status="PUBLISHED")
    with pytest.raises(ValidationError):
        Tour.objects.bulk_update([draft], ["status"])
    with pytest.raises(ValidationError):
        Tour.objects.bulk_create([draft])
    draft.refresh_from_db()
    assert draft.status == TourStatus.DRAFT


def test_admin_verification_and_publish_record_actor_evidence_and_audit(draft):
    admin, client = admin_session()
    dest = draft.destination
    response = client.post(f"/admin/catalog/destination/{dest.pk}/change/", {
        "name": dest.name, "slug": dest.slug, "province": dest.province, "region": dest.region,
        "hero_image_url": "/assets/hero-bg.jpg", "latitude": "10", "longitude": "106",
        "summary": "Synthetic destination", "description": "Synthetic destination details",
        "is_verified_safe": "on", "verification_evidence": "Synthetic inspection document SITE-001",
    })
    assert response.status_code == 302, response.context["adminform"].form.errors
    response = client.post("/admin/catalog/safetyrequirement/add/", {
        "tour": str(draft.pk), "verified_organizer": "on", "supervisor_ratio": "1:6",
        "emergency_contact": "Synthetic rescue contact", "medical_disclaimer": "No medical claims",
        "verification_evidence": "Synthetic operator/route inspection REVIEW-001",
    })
    assert response.status_code == 302, response.context["adminform"].form.errors
    response = client.post(f"/api/v1/catalog/admin/tours/{draft.pk}/approve/", format="json")
    assert response.status_code == 200
    draft.refresh_from_db()
    safety = draft.safety_requirement
    assert safety_verified(draft)
    assert safety.verified_by_id == admin.pk and safety.verified_at is not None
    assert safety.verification_evidence.endswith("REVIEW-001")
    assert AuditLog.objects.filter(actor=admin, action="TOUR_SAFETY_VERIFIED", target_id=str(draft.pk)).exists()
    assert AuditLog.objects.filter(actor=admin, action="TOUR_STATUS_CHANGED", metadata_jsonb__to="PUBLISHED").exists()
    public = APIClient().get(f"/api/v1/catalog/tours/{draft.slug}/").json()["data"]
    assert public["safetyRequirements"]["verifiedOrganizer"] is True
    assert "verification_evidence" not in str(public)
    assert "review-admin@example.test" not in str(public)


@pytest.mark.parametrize("condition", ["missing", "pending", "suspended", "inactive", "weather", "destination", "safety_changed", "tour_stopped"])
def test_unsafe_tour_blocks_both_quote_and_hold_without_consuming_seats(draft, condition):
    tour = verify_test_tour(draft)
    departure = TourDeparture.objects.create(tour=tour, start_date=date.today()+timedelta(days=20), end_date=date.today()+timedelta(days=21), max_capacity=5)
    if condition == "missing":
        tour.safety_requirement.delete()
    elif condition in ("pending", "suspended"):
        tour.partner.verification_status = condition.upper()
        tour.partner.save()
    elif condition == "inactive":
        tour.partner.user.is_active = False
        tour.partner.user.save()
    elif condition == "weather":
        safety = tour.safety_requirement
        safety.weather_alert_active = True
        safety.save()
    elif condition == "destination":
        tour.destination.latitude = "11.0"
        tour.destination.save()
    elif condition == "safety_changed":
        safety = tour.safety_requirement
        safety.supervisor_ratio = "1:50"
        safety.save()
    else:
        tour.status = TourStatus.SUSPENDED_SAFETY
        tour.save()
    client = APIClient()
    client.force_authenticate(User.objects.create_user(email="guest@example.test"))
    payload = {"departureId": str(departure.pk), "guests": [{"fullName": "Synthetic guest", "age": 25}],
        "contactName": "Synthetic contact", "contactEmail": "contact@example.test", "contactPhone": "test-contact", "termsAccepted": True}
    for path in ("quote", "holds"):
        response = client.post(f"/api/v1/bookings/{path}/", payload, format="json", HTTP_IDEMPOTENCY_KEY="safety-attempt")
        assert response.status_code == 422, response.data
    departure.refresh_from_db()
    assert departure.active_hold_seats == 0
    assert InventoryHold.objects.count() == 0


def test_changing_and_restoring_safety_fields_requires_a_new_review(draft):
    tour = verify_test_tour(draft)
    safety = tour.safety_requirement
    safety.weather_alert_active = True
    safety.save()
    safety.weather_alert_active = False
    safety.save()
    assert safety.verified_at is None
    tour.refresh_from_db()
    assert not safety_verified(tour)


def test_editing_and_restoring_tour_policy_requires_a_new_review(draft):
    tour = verify_test_tour(draft)
    old_policy = tour.weather_policy
    tour.status = TourStatus.DRAFT
    tour.weather_policy = "Changed weather policy"
    tour.save()
    tour.weather_policy = old_policy
    tour.save()
    tour.refresh_from_db()
    assert not safety_verified(tour)
    assert tour.safety_requirement.verified_at is None


def test_no_unverified_map_poi_even_if_boolean_is_set(draft):
    destination = draft.destination
    destination.is_verified_safe = True
    destination.save()
    client = APIClient()
    assert client.get(f"/api/v1/catalog/destinations/{destination.slug}/pois/").json()["results"] == []
    data = client.get(f"/api/v1/catalog/destinations/{destination.slug}/").json()["data"]
    assert data["isVerifiedSafe"] is data["is_verified_safe"] is False


def test_verified_demo_still_cannot_be_quoted_in_production(draft):
    draft.is_demo_data = True
    draft.save()
    tour = verify_test_tour(draft)
    departure = TourDeparture.objects.create(tour=tour, start_date=date.today()+timedelta(days=20), end_date=date.today()+timedelta(days=21), max_capacity=5)
    with override_settings(ALLOW_DEMO_DATA=False):
        response = APIClient().post("/api/v1/bookings/quote/", {"departureId": str(departure.pk), "guests": [{"fullName": "Test", "age": 25}]}, format="json")
    assert response.status_code == 422
