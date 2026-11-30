"""Explicit, synthetic verification fixtures; never used by runtime code."""
from django.test import override_settings
from apps.catalog.models import SafetyRequirement, Tour, TourStatus
from apps.catalog.safety import verify_destination, verify_safety, publish_tour
from apps.identity.models import User, UserRole


def verify_test_tour(tour):
    verifier, _ = User.objects.get_or_create(email="safety-reviewer@example.test", defaults={"role": UserRole.ADMIN})
    destination = tour.destination
    if destination.latitude is None:
        destination.latitude, destination.longitude = "10.000000", "106.000000"
    with override_settings(ALLOW_DEMO_DATA=True):
        verify_destination(destination, actor=verifier, evidence="Synthetic test site inspection")
        SafetyRequirement.objects.update_or_create(tour=tour, defaults={
            "verified_organizer": True, "supervisor_ratio": "1:8", "emergency_contact": "Test rescue contact",
            "weather_alert_active": False, "insurance_included": False,
        })
        verify_safety(tour, actor=verifier, evidence="Synthetic test organizer and route inspection")
        tour.refresh_from_db()
        publish_tour(tour, actor=verifier)
    return tour


def create_test_tour(**kwargs):
    intended_status = kwargs.pop("status", TourStatus.DRAFT)
    tour = Tour.objects.create(**kwargs, status=TourStatus.DRAFT)
    if intended_status == TourStatus.PUBLISHED:
        return verify_test_tour(tour)
    return tour
