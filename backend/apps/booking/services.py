from apps.catalog.safety import validate_sale
import hashlib
import json
import uuid
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import status

from apps.booking.models import Booking, BookingGuest, BookingStatus, BookingStatusHistory
from apps.catalog.models import TourPackage, TourStatus
from apps.identity.models import AuditLog, User
from apps.inventory.models import DepartureStatus, HoldStatus, InventoryHold, TourDeparture
from config.exceptions import DomainError


def _build_fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def calculate_server_quote(
    *,
    departure: TourDeparture,
    package: TourPackage | None,
    guests: list[dict[str, Any]],
) -> dict[str, Any]:
    tour = departure.tour
    unit_base = int(tour.base_price_vnd) + int(departure.price_modifier_vnd)
    package_delta = int(package.price_delta_vnd) if package else 0
    adult_unit = unit_base + package_delta
    child_unit = max(0, adult_unit * 70 // 100)

    adult_count = 0
    child_count = 0
    for g in guests:
        age = int(g["age"])
        if age < 18:
            child_count += 1
        else:
            adult_count += 1

    total_vnd = adult_count * adult_unit + child_count * child_unit
    return {
        "currency": "VND",
        "adultUnitVnd": adult_unit,
        "childUnitVnd": child_unit,
        "adultCount": adult_count,
        "childCount": child_count,
        "guestCount": len(guests),
        "totalAmountVnd": total_vnd,
        "discountAmountVnd": 0,
        "finalAmountVnd": total_vnd,
    }


def _validate_guest_eligibility(tour: Any, guests: list[dict[str, Any]]) -> None:
    if not guests:
        raise DomainError(
            detail="Phải có ít nhất 1 khách tham gia.",
            code="VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    for idx, guest in enumerate(guests, start=1):
        age = int(guest["age"])
        if age < tour.min_age or age > tour.max_age:
            raise DomainError(
                detail=f"Khách thứ {idx} ({age} tuổi) không đáp ứng điều kiện độ tuổi của tour ({tour.min_age}–{tour.max_age} tuổi).",
                code="INELIGIBLE_GUEST",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                title="Không đủ điều kiện tham gia",
            )
        if age < 18 and tour.require_guardian_consent:
            guardian_name = str(guest.get("guardianName") or guest.get("guardian_name") or "").strip()
            consent = bool(guest.get("guardianConsentConfirmed") or guest.get("guardian_consent_confirmed"))
            if not guardian_name or not consent:
                raise DomainError(
                    detail=f"Khách thứ {idx} dưới 18 tuổi bắt buộc có họ tên và xác nhận đồng ý của người giám hộ hợp pháp.",
                    code="GUARDIAN_CONSENT_REQUIRED",
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Thiếu xác nhận người giám hộ",
                )


def create_atomic_booking_hold(
    *,
    user: User,
    departure_id: str,
    package_id: str | None,
    guests: list[dict[str, Any]],
    contact_name: str,
    contact_email: str,
    contact_phone: str,
    idempotency_key: str,
    correlation_id: str | None = None,
) -> tuple[Booking, bool]:
    if not idempotency_key or not idempotency_key.strip():
        raise DomainError(
            detail="Header Idempotency-Key là bắt buộc khi giữ chỗ đặt tour.",
            code="IDEMPOTENCY_KEY_REQUIRED",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    fingerprint = _build_fingerprint(
        {
            "departure_id": str(departure_id),
            "package_id": str(package_id or ""),
            "guests": guests,
            "contact_email": contact_email.strip().lower(),
        }
    )

    existing_hold = (
        InventoryHold.objects.select_related("booking", "booking__departure", "booking__departure__tour")
        .filter(user=user, idempotency_key=idempotency_key)
        .first()
    )
    if existing_hold:
        if existing_hold.request_fingerprint != fingerprint:
            raise DomainError(
                detail="Idempotency-Key đã được sử dụng với dữ liệu đặt tour khác.",
                code="IDEMPOTENCY_CONFLICT",
                status_code=status.HTTP_409_CONFLICT,
                title="Xung đột Idempotency-Key",
            )
        return existing_hold.booking, True

    seat_count = len(guests)

    with transaction.atomic():
        departure = (
            TourDeparture.objects.select_for_update(of=("self",))
            .select_related("tour", "tour__destination")
            .filter(id=departure_id)
            .first()
        )
        if not departure:
            raise DomainError(detail="Không tìm thấy lịch khởi hành.", code="RESOURCE_NOT_FOUND", status_code=404)

        tour = validate_sale(departure.tour)
        departure.tour = tour
        if tour.status != TourStatus.PUBLISHED or (
            tour.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)
        ):
            raise DomainError(detail="Tour hiện không khả dụng để đặt.", code="TOUR_UNAVAILABLE", status_code=422)

        if departure.status != DepartureStatus.OPEN:
            raise DomainError(detail="Lịch khởi hành này hiện đã đóng hoặc hết chỗ.", code="SOLD_OUT", status_code=409)

        package = None
        if package_id:
            package = TourPackage.objects.filter(id=package_id, tour=tour, is_active=True).first()
            if not package:
                raise DomainError(detail="Gói dịch vụ không hợp lệ.", code="INVALID_PACKAGE", status_code=400)

        _validate_guest_eligibility(tour, guests)

        updated_rows = TourDeparture.objects.filter(
            id=departure.id,
            status=DepartureStatus.OPEN,
            max_capacity__gte=F("confirmed_seats") + F("active_hold_seats") + seat_count,
        ).update(active_hold_seats=F("active_hold_seats") + seat_count)

        if updated_rows == 0:
            raise DomainError(
                detail="Lịch khởi hành không đủ số chỗ trống còn lại.",
                code="SOLD_OUT",
                status_code=status.HTTP_409_CONFLICT,
                title="Hết chỗ",
            )

        quote = calculate_server_quote(departure=departure, package=package, guests=guests)
        expires_at = timezone.now() + timedelta(minutes=15)

        try:
            hold = InventoryHold.objects.create(
                departure=departure,
                package=package,
                user=user,
                seats=seat_count,
                idempotency_key=idempotency_key,
                request_fingerprint=fingerprint,
                status=HoldStatus.ACTIVE,
                expires_at=expires_at,
            )
        except IntegrityError as exc:
            raise DomainError(
                detail="Yêu cầu giữ chỗ trùng lặp đang được xử lý.",
                code="IDEMPOTENCY_CONFLICT",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc

        booking_code = f"HT-{timezone.now().strftime('%y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
        booking = Booking.objects.create(
            booking_code=booking_code,
            user=user,
            departure=departure,
            package=package,
            hold=hold,
            guest_count=seat_count,
            status=BookingStatus.PENDING_PAYMENT,
            total_amount_vnd=quote["totalAmountVnd"],
            discount_amount_vnd=quote["discountAmountVnd"],
            final_amount_vnd=quote["finalAmountVnd"],
            price_snapshot_jsonb={
                **quote,
                "tourTitle": tour.title,
                "tourSlug": tour.slug,
                "packageName": package.name if package else "Mặc định",
                "startDate": str(departure.start_date),
                "endDate": str(departure.end_date),
            },
            policy_snapshot_jsonb={
                "cancellationPolicy": tour.cancellation_policy,
                "weatherPolicy": tour.weather_policy,
                "childPolicy": tour.child_policy,
                "insuranceInfo": tour.insurance_info,
                "minAge": tour.min_age,
                "maxAge": tour.max_age,
            },
            contact_name=contact_name.strip(),
            contact_email=contact_email.strip().lower(),
            contact_phone=contact_phone.strip(),
            idempotency_key=idempotency_key,
        )

        BookingGuest.objects.bulk_create(
            [
                BookingGuest(
                    booking=booking,
                    full_name=str(g.get("fullName") or g.get("full_name") or "").strip(),
                    age=int(g["age"]),
                    guardian_name=str(g.get("guardianName") or g.get("guardian_name") or "").strip(),
                    guardian_consent_confirmed=bool(
                        g.get("guardianConsentConfirmed") or g.get("guardian_consent_confirmed")
                    ),
                    medical_notes=str(g.get("medicalNotes") or g.get("medical_notes") or "").strip(),
                )
                for g in guests
            ]
        )

        BookingStatusHistory.objects.create(
            booking=booking,
            from_status="",
            to_status=BookingStatus.PENDING_PAYMENT,
            changed_by=user,
            reason="Tạo giữ chỗ nguyên tử thành công (TTL 15 phút).",
        )

        AuditLog.objects.create(
            actor=user,
            action="BOOKING_HOLD_CREATED",
            target_type="Booking",
            target_id=str(booking.id),
            correlation_id=correlation_id or "",
            metadata_jsonb={
                "booking_code": booking.booking_code,
                "departure_id": str(departure.id),
                "seats": seat_count,
                "final_amount_vnd": booking.final_amount_vnd,
            },
        )

    return booking, False


def release_expired_holds() -> int:
    """Idempotently expire active holds past expires_at and release seats back to TourDeparture."""
    now = timezone.now()
    released_count = 0
    with transaction.atomic():
        expired_holds = list(
            InventoryHold.objects.select_for_update(of=("self",))
            .select_related("departure", "booking")
            .filter(status=HoldStatus.ACTIVE, expires_at__lte=now)
        )
        for hold in expired_holds:
            TourDeparture.objects.filter(
                id=hold.departure_id,
                active_hold_seats__gte=hold.seats,
            ).update(active_hold_seats=F("active_hold_seats") - hold.seats)
            hold.status = HoldStatus.EXPIRED
            hold.save(update_fields=["status", "updated_at"])
            if hasattr(hold, "booking") and hold.booking.status == BookingStatus.PENDING_PAYMENT:
                booking = hold.booking
                booking.status = BookingStatus.EXPIRED
                booking.save(update_fields=["status", "updated_at"])
                BookingStatusHistory.objects.create(
                    booking=booking,
                    from_status=BookingStatus.PENDING_PAYMENT,
                    to_status=BookingStatus.EXPIRED,
                    reason="Giữ chỗ hết hạn TTL.",
                )
            released_count += 1
    return released_count
