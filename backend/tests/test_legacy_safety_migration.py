import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.mark.django_db(transaction=True)
def test_legacy_defaults_become_unknown_without_fabricated_evidence():
    identity = ("identity", "0002_user_mfa_last_timestep_user_mfa_secret")
    previous = [("catalog", "0004_tour_image_content"), identity]
    latest = [("catalog", "0006_review_legacy_safety"), identity]
    executor = MigrationExecutor(connection)
    restore_targets = executor.loader.graph.leaf_nodes()
    executor.migrate(previous)
    try:
        apps = executor.loader.project_state(previous).apps
        user = apps.get_model("identity", "User").objects.create(email="legacy-operator@example.test")
        partner = apps.get_model("partner", "Partner").objects.create(user=user, company_name="Legacy", slug="legacy", tax_code="LEGACY")
        destination = apps.get_model("catalog", "Destination").objects.create(name="Legacy", slug="legacy", province="Test")
        tour = apps.get_model("catalog", "Tour").objects.create(partner=partner, destination=destination, title="Legacy", slug="legacy", base_price_vnd=100)
        apps.get_model("catalog", "SafetyRequirement").objects.create(tour=tour)
        assert tour.status == "PUBLISHED" and destination.is_verified_safe
        executor = MigrationExecutor(connection)
        executor.migrate(latest)
        current = executor.loader.project_state(latest).apps
        tour = current.get_model("catalog", "Tour").objects.get(pk=tour.pk)
        destination = current.get_model("catalog", "Destination").objects.get(pk=destination.pk)
        safety = current.get_model("catalog", "SafetyRequirement").objects.get(tour=tour)
        assert tour.status == "DRAFT"
        assert not destination.is_verified_safe and destination.latitude is None and destination.longitude is None
        assert not safety.verified_organizer and not safety.insurance_included
        assert not safety.emergency_contact and not safety.verified_by_id and not safety.verified_at
        assert current.get_model("identity", "AuditLog").objects.filter(action="LEGACY_PUBLICATION_REVIEW_REQUIRED", target_id=str(tour.pk)).exists()
    finally:
        MigrationExecutor(connection).migrate(restore_targets)
