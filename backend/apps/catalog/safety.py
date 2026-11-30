"""One publication/sale guard for API, Django Admin and management commands."""
import hashlib
import json
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.identity.models import AuditLog, UserRole
from apps.partner.models import Partner, PartnerVerificationStatus
from config.exceptions import DomainError
from config.middleware import get_correlation_id


def require_verifier(actor):
    if not actor or not actor.is_active or actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        raise DomainError(detail="Cần người quản trị xác minh hồ sơ.", code="FORBIDDEN_ROLE", status_code=403)


def _digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, default=str).encode()).hexdigest()


def destination_snapshot(destination):
    return _digest({
        "name": destination.name, "province": destination.province,
        "latitude": format(Decimal(destination.latitude), ".6f") if destination.latitude is not None else None,
        "longitude": format(Decimal(destination.longitude), ".6f") if destination.longitude is not None else None,
        "is_verified_safe": destination.is_verified_safe,
        "evidence": destination.verification_evidence,
    })


def destination_verified(destination):
    return bool(destination.is_verified_safe and destination.verified_by_id and destination.verified_at
                and destination.verification_evidence.strip()
                and destination.verified_snapshot == destination_snapshot(destination))


def safety_snapshot(tour, safety):
    return _digest({
        "tour": {name: getattr(tour, name) for name in (
            "partner_id", "destination_id", "min_age", "max_age", "require_guardian_consent",
            "fitness_level", "max_group_size", "child_policy", "cancellation_policy", "weather_policy", "insurance_info")},
        "safety": {name: getattr(safety, name) for name in (
            "verified_organizer", "supervisor_ratio", "insurance_included", "weather_alert_active",
            "emergency_contact", "verification_evidence")},
        "destination": destination_snapshot(tour.destination),
        "partner_license": tour.partner.legal_registration_number,
    })


def safety_verified(tour, safety=None):
    safety = safety or getattr(tour, "safety_requirement", None)
    return bool(safety and safety.verified_organizer and safety.verified_by_id and safety.verified_at
                and safety.verification_evidence.strip()
                and safety.verified_snapshot == safety_snapshot(tour, safety)
                and destination_verified(tour.destination)
                and tour.partner.verification_status == PartnerVerificationStatus.VERIFIED
                and tour.partner.user.is_active and not tour.partner.user.is_deleted
                and not safety.weather_alert_active)


def _reject(message, code="SAFETY_NOT_VERIFIED"):
    raise DomainError(detail=message, code=code, status_code=422)


def validate_publication(tour, *, lock=False):
    from apps.catalog.models import Destination, SafetyRequirement
    if lock:
        # Booking locks departure -> tour -> partner -> destination -> safety in this order.
        tour.partner = Partner.objects.select_for_update().select_related("user").get(pk=tour.partner_id)
        tour.destination = Destination.objects.select_for_update().get(pk=tour.destination_id)
        safety = SafetyRequirement.objects.select_for_update().filter(tour_id=tour.pk).first()
    else:
        safety = getattr(tour, "safety_requirement", None)
    if (tour.is_demo_data or tour.partner.is_demo_data or tour.destination.is_demo_data) and not settings.ALLOW_DEMO_DATA:
        _reject("Dữ liệu demo không được bán trong môi trường này.", "TOUR_UNAVAILABLE")
    if tour.partner.verification_status != PartnerVerificationStatus.VERIFIED or not tour.partner.user.is_active or tour.partner.user.is_deleted:
        _reject("Đơn vị tổ chức chưa xác minh hoặc đã bị đình chỉ.", "PARTNER_NOT_VERIFIED")
    if not safety or not safety.verified_organizer:
        _reject("Thiếu hồ sơ xác minh đơn vị tổ chức và điều kiện an toàn.")
    if safety.weather_alert_active:
        _reject("Hành trình đang tạm dừng vì cảnh báo an toàn/thời tiết.", "SAFETY_ALERT")
    if not safety_verified(tour, safety):
        _reject("Hồ sơ an toàn chưa được xác minh hoặc đã thay đổi, cần duyệt lại.")
    return safety


@transaction.atomic
def verify_destination(destination, *, actor, evidence):
    require_verifier(actor)
    if not evidence.strip() or destination.latitude is None or destination.longitude is None:
        _reject("Cần bằng chứng và tọa độ thực tế để xác minh điểm đến.")
    if not (-90 <= Decimal(destination.latitude) <= 90 and -180 <= Decimal(destination.longitude) <= 180):
        _reject("Tọa độ điểm đến không hợp lệ.")
    destination.is_verified_safe = True
    destination.verification_evidence = evidence.strip()
    destination.verified_by = actor
    destination.verified_at = timezone.now()
    destination.verified_snapshot = destination_snapshot(destination)
    destination.save()
    AuditLog.objects.create(actor=actor, action="DESTINATION_VERIFIED", target_type="Destination", target_id=str(destination.pk),
        correlation_id=get_correlation_id(), metadata_jsonb={"snapshot": destination.verified_snapshot, "demo": destination.is_demo_data})
    return destination


@transaction.atomic
def verify_safety(tour, *, actor, evidence):
    from apps.catalog.models import Tour, SafetyRequirement
    require_verifier(actor)
    tour = Tour.objects.select_for_update().select_related("destination", "partner").get(pk=tour.pk)
    safety = SafetyRequirement.objects.select_for_update().get(tour=tour)
    if not evidence.strip() or not safety.verified_organizer or not safety.supervisor_ratio.strip() or not safety.emergency_contact.strip():
        _reject("Cần bằng chứng, xác minh đơn vị tổ chức, tỷ lệ giám sát và liên hệ khẩn cấp.")
    if safety.insurance_included and not tour.insurance_info.strip():
        _reject("Cần hồ sơ bảo hiểm khi khai báo đã bao gồm bảo hiểm.")
    if not tour.cancellation_policy.strip() or not tour.weather_policy.strip() or not destination_verified(tour.destination):
        _reject("Cần chính sách hủy/thời tiết và điểm đến đã xác minh.")
    safety.verification_evidence = evidence.strip()
    safety.verified_by = actor
    safety.verified_at = timezone.now()
    safety.verified_snapshot = safety_snapshot(tour, safety)
    safety.save()
    validate_publication(tour, lock=True)
    AuditLog.objects.create(actor=actor, action="TOUR_SAFETY_VERIFIED", target_type="Tour", target_id=str(tour.pk),
        correlation_id=get_correlation_id(), metadata_jsonb={"snapshot": safety.verified_snapshot, "demo": tour.is_demo_data})
    return safety


def audit_publication(tour, actor, previous):
    AuditLog.objects.create(actor=actor, action="TOUR_STATUS_CHANGED", target_type="Tour", target_id=str(tour.pk),
        correlation_id=get_correlation_id(), metadata_jsonb={"from": previous, "to": tour.status, "demo": tour.is_demo_data})


def invalidate_changed_safety(tour, *, actor):
    from apps.catalog.models import SafetyRequirement
    safety = SafetyRequirement.objects.select_for_update().filter(tour=tour).first()
    if safety and safety.verified_snapshot and safety.verified_snapshot != safety_snapshot(tour, safety):
        safety.verified_by = safety.verified_at = None
        safety.verified_snapshot = ""
        safety.save(update_fields=["verified_by", "verified_at", "verified_snapshot"])
        AuditLog.objects.create(actor=actor, action="TOUR_SAFETY_REVIEW_REQUIRED", target_type="Tour", target_id=str(tour.pk),
            correlation_id=get_correlation_id(), metadata_jsonb={"reason": "reviewed tour fields changed"})


def publish_tour(tour, *, actor):
    from apps.catalog.models import TourStatus
    require_verifier(actor)
    tour.status = TourStatus.PUBLISHED
    tour.save(actor=actor)
    return tour


def validate_sale(tour):
    from apps.catalog.models import Tour, TourStatus
    current = Tour.objects.select_for_update().get(pk=tour.pk)
    if current.status != TourStatus.PUBLISHED:
        _reject("Tour hiện không khả dụng để đặt.", "TOUR_UNAVAILABLE")
    validate_publication(current, lock=True)
    return current
