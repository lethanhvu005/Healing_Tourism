from typing import Any
from uuid import UUID

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, QuerySet, Q
from rest_framework import status
from rest_framework.request import Request

from apps.identity.models import UserRole
from apps.identity.permissions import record_security_audit
from apps.inventory.models import (
    DepartureGuide,
    DepartureGuideRole,
    DepartureGuideStatus,
    DepartureStatus,
    TourDeparture,
)
from apps.partner.models import (
    GuideCertification,
    GuideProfile,
    GuideReview,
    GuideReviewStatus,
    GuideVerificationStatus,
    Partner,
)
from config.exceptions import DomainError


def public_guides_queryset() -> QuerySet[GuideProfile]:
    qs = (
        GuideProfile.objects.filter(is_active=True).filter(Q(user__isnull=True) | Q(user__is_active=True, user__is_deleted=False))
        .exclude(verification_status=GuideVerificationStatus.SUSPENDED)
        .select_related("partner")
        .prefetch_related(
            "specialties",
            Prefetch(
                "certifications",
                queryset=GuideCertification.objects.filter(is_public=True).order_by("-issued_year", "name"),
                to_attr="_public_certifications",
            ),
        )
    )
    if not getattr(settings, "ALLOW_DEMO_DATA", False):
        qs = qs.filter(is_demo_data=False)
    return qs


def serialize_public_guide_brief(
    guide: GuideProfile,
    *,
    role: str | None = None,
    assignment_id: str | None = None,
) -> dict[str, Any]:
    """Public guide summary — strictly excludes private_phone, private_id_number, and private certifications."""
    specialties = [
        {"id": str(sp.id), "name": sp.name, "slug": sp.slug}
        for sp in guide.specialties.all()
    ]
    payload: dict[str, Any] = {
        "id": str(guide.id),
        "slug": guide.slug,
        "fullName": guide.full_name,
        "title": guide.title,
        "shortBio": guide.short_bio,
        "avatarUrl": guide.avatar_url,
        "coverImageUrl": guide.cover_image_url,
        "operatingRegions": guide.operating_regions or [],
        "languages": guide.languages or [],
        "experienceYears": guide.experience_years,
        "specialties": [item["name"] for item in specialties],
        "specialtyOptions": specialties,
        "completedTripsCount": guide.completed_trips_count,
        "ratingAvg": float(guide.rating_avg),
        "reviewCount": guide.review_count,
        "verificationStatus": guide.verification_status,
        "isVerified": guide.verification_status == GuideVerificationStatus.VERIFIED,
        "isActive": guide.is_active,
        "isDemoData": guide.is_demo_data,
    }
    if role is not None:
        payload["role"] = role
    if assignment_id is not None:
        payload["assignmentId"] = assignment_id
    return payload


def serialize_public_guide_detail(
    guide: GuideProfile,
    *,
    tours: list[dict[str, Any]] | None = None,
    reviews: list[dict[str, Any]] | None = None,
    upcoming_tours: list[dict[str, Any]] | None = None,
    completed_tours: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Full public guide profile — NEVER exposes private_phone, private_id_number, or is_public=False certifications."""
    base = serialize_public_guide_brief(guide)
    certs = (
        guide._public_certifications
        if hasattr(guide, "_public_certifications")
        else list(guide.certifications.filter(is_public=True))
    )
    base.update(
        {
            "bio": guide.bio,
            "coverImageUrl": guide.cover_image_url,
            "skills": guide.skills or [],
            "galleryUrls": guide.gallery_urls or [],
            "partnerName": guide.partner.company_name if guide.partner else "",
            "certifications": [
                {
                    "id": str(c.id),
                    "name": c.name,
                    "issuer": c.issuer,
                    "issuedYear": c.issued_year,
                }
                for c in certs
                if c.is_public
            ],
            "reviews": reviews if reviews is not None else [],
            "tours": tours if tours is not None else [],
            "upcomingTours": upcoming_tours if upcoming_tours is not None else [],
            "completedTours": completed_tours if completed_tours is not None else [],
        }
    )
    return base


def serialize_guide_review(review: GuideReview) -> dict[str, Any]:
    profile = getattr(review.user, "profile", None)
    author_name = (profile.full_name if profile and profile.full_name else review.user.email.split("@")[0])
    return {
        "id": str(review.id),
        "rating": review.rating,
        "comment": review.comment,
        "authorName": author_name,
        "verifiedBooking": bool(review.booking_id),
        "createdAt": review.created_at.isoformat(),
    }


def _assert_partner_tenant_for_departure_and_guide(
    request: Request,
    departure: TourDeparture,
    guide: GuideProfile,
) -> None:
    if request.user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        return
    partner = Partner.objects.filter(user=request.user).first()
    if not partner or departure.tour.partner_id != partner.id or guide.partner_id != partner.id:
        record_security_audit(
            request,
            action="GUIDE_ASSIGNMENT_TENANT_DENIED",
            target_type="TourDeparture",
            target_id=str(departure.id),
            metadata={"guide_id": str(guide.id), "actor_role": request.user.role},
        )
        raise DomainError(
            detail="Đối tác chỉ được phân công hướng dẫn viên thuộc đơn vị mình cho lịch khởi hành của mình.",
            code="FORBIDDEN_TENANT_SCOPE",
            status_code=status.HTTP_403_FORBIDDEN,
            title="Vi phạm phạm vi dữ liệu đối tác",
        )


@transaction.atomic
def assign_guide_to_departure(
    *,
    request: Request,
    departure_id: UUID | str,
    guide_id: UUID | str,
    role: str = DepartureGuideRole.LEAD,
    notes: str = "",
) -> DepartureGuide:
    # Lock GuideProfile first, then TourDeparture in consistent order to prevent deadlocks.
    guide = (
        GuideProfile.objects.select_for_update(of=("self",))
        .select_related("partner")
        .filter(id=guide_id)
        .first()
    )
    if not guide:
        raise DomainError(
            detail="Không tìm thấy hướng dẫn viên.",
            code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    departure = (
        TourDeparture.objects.select_for_update(of=("self",))
        .select_related("tour__partner")
        .filter(id=departure_id)
        .first()
    )
    if not departure:
        raise DomainError(
            detail="Không tìm thấy lịch khởi hành.",
            code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    _assert_partner_tenant_for_departure_and_guide(request, departure, guide)

    if not guide.is_active or guide.verification_status == GuideVerificationStatus.SUSPENDED:
        raise DomainError(
            detail="Hướng dẫn viên hiện không hoạt động hoặc đang bị tạm ngưng.",
            code="GUIDE_UNAVAILABLE",
            status_code=status.HTTP_409_CONFLICT,
            title="Hướng dẫn viên không khả dụng",
        )

    if departure.status == DepartureStatus.CANCELLED:
        raise DomainError(
            detail="Không thể phân công hướng dẫn viên cho lịch khởi hành đã hủy.",
            code="DEPARTURE_CANCELLED",
            status_code=status.HTTP_409_CONFLICT,
        )

    if DepartureGuide.objects.filter(
        departure=departure,
        guide=guide,
        status=DepartureGuideStatus.ASSIGNED,
    ).exists():
        raise DomainError(
            detail="Hướng dẫn viên đã được phân công cho lịch khởi hành này.",
            code="GUIDE_ALREADY_ASSIGNED",
            status_code=status.HTTP_409_CONFLICT,
            title="Trùng phân công hướng dẫn viên",
        )

    overlapping = (
        DepartureGuide.objects.filter(
            guide=guide,
            status=DepartureGuideStatus.ASSIGNED,
            departure__start_date__lte=departure.end_date,
            departure__end_date__gte=departure.start_date,
        )
        .exclude(departure__status=DepartureStatus.CANCELLED)
        .exclude(departure_id=departure.id)
        .select_related("departure__tour")
        .first()
    )
    if overlapping:
        raise DomainError(
            detail=(
                f"Hướng dẫn viên bị trùng lịch với chuyến "
                f"'{overlapping.departure.tour.title}' "
                f"({overlapping.departure.start_date} - {overlapping.departure.end_date})."
            ),
            code="GUIDE_SCHEDULE_OVERLAP",
            status_code=status.HTTP_409_CONFLICT,
            title="Trùng lịch dẫn đoàn",
        )

    try:
        assignment = DepartureGuide.objects.create(
            departure=departure,
            guide=guide,
            role=role,
            status=DepartureGuideStatus.ASSIGNED,
            assigned_by=request.user,
            notes=notes.strip(),
        )
    except IntegrityError:
        raise DomainError(
            detail="Hướng dẫn viên đã được phân công cho lịch khởi hành này.",
            code="GUIDE_ALREADY_ASSIGNED",
            status_code=status.HTTP_409_CONFLICT,
        )

    record_security_audit(
        request,
        action="DEPARTURE_GUIDE_ASSIGNED",
        target_type="DepartureGuide",
        target_id=str(assignment.id),
        metadata={
            "departure_id": str(departure.id),
            "tour_id": str(departure.tour_id),
            "guide_id": str(guide.id),
            "role": role,
        },
    )
    return assignment


@transaction.atomic
def unassign_guide_from_departure(
    *,
    request: Request,
    departure_id: UUID | str,
    assignment_id: UUID | str,
) -> DepartureGuide:
    assignment = (
        DepartureGuide.objects.select_for_update(of=("self",))
        .select_related("departure__tour__partner", "guide__partner")
        .filter(
            id=assignment_id,
            departure_id=departure_id,
            status=DepartureGuideStatus.ASSIGNED,
        )
        .first()
    )
    if not assignment:
        raise DomainError(
            detail="Không tìm thấy phân công hướng dẫn viên đang hoạt động.",
            code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    _assert_partner_tenant_for_departure_and_guide(request, assignment.departure, assignment.guide)

    assignment.status = DepartureGuideStatus.CANCELLED
    assignment.save(update_fields=["status", "updated_at"])

    record_security_audit(
        request,
        action="DEPARTURE_GUIDE_UNASSIGNED",
        target_type="DepartureGuide",
        target_id=str(assignment.id),
        metadata={
            "departure_id": str(departure_id),
            "guide_id": str(assignment.guide_id),
        },
    )
    return assignment
