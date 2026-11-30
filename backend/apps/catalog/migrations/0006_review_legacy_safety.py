from django.db import migrations


def review_legacy(apps, schema_editor):
    Destination = apps.get_model("catalog", "Destination")
    Safety = apps.get_model("catalog", "SafetyRequirement")
    Tour = apps.get_model("catalog", "Tour")
    Audit = apps.get_model("identity", "AuditLog")
    for destination in Destination.objects.filter(verified_at__isnull=True).iterator():
        previous = {"is_verified_safe": destination.is_verified_safe, "latitude": str(destination.latitude), "longitude": str(destination.longitude)}
        destination.is_verified_safe = False
        # This exact pair used to be auto-filled for every destination, without evidence.
        if str(destination.latitude) == "11.940419" and str(destination.longitude) == "108.458313":
            destination.latitude = destination.longitude = None
        destination.save()
        Audit.objects.create(action="LEGACY_DESTINATION_REVIEW_REQUIRED", target_type="Destination", target_id=str(destination.pk),
            correlation_id="migration-catalog-0006", metadata_jsonb={"previous": previous, "reason": "missing verification evidence"})
    for safety in Safety.objects.filter(verified_at__isnull=True).iterator():
        previous = {"verified_organizer": safety.verified_organizer, "insurance_included": safety.insurance_included}
        safety.verified_organizer = safety.insurance_included = False
        if safety.emergency_contact in ("1900-6868", "1900-6868 (Trực cứu hộ 24/7)"):
            safety.emergency_contact = ""
        safety.save()
        Audit.objects.create(action="LEGACY_SAFETY_REVIEW_REQUIRED", target_type="Tour", target_id=str(safety.tour_id),
            correlation_id="migration-catalog-0006", metadata_jsonb={"previous": previous, "reason": "missing verification evidence"})
    for tour in Tour.objects.filter(status="PUBLISHED", is_demo_data=False).iterator():
        tour.status = "DRAFT"
        tour.save(update_fields=["status"])
        Audit.objects.create(action="LEGACY_PUBLICATION_REVIEW_REQUIRED", target_type="Tour", target_id=str(tour.pk),
            correlation_id="migration-catalog-0006", metadata_jsonb={"from": "PUBLISHED", "to": "DRAFT", "reason": "missing verification evidence"})


class Migration(migrations.Migration):
    dependencies = [("catalog", "0005_safety_verification_evidence")]
    # Rolling back a schema must not silently restore unsubstantiated safety claims.
    operations = [migrations.RunPython(review_legacy, migrations.RunPython.noop)]
