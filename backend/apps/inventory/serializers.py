from typing import Any

from django.conf import settings
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.inventory.models import DepartureGuideStatus, TourDeparture
from apps.partner.models import GuideVerificationStatus


def _serialize_departure_guide(assignment) -> dict[str, Any]:
    guide = assignment.guide
    return {
        "assignmentId": str(assignment.id),
        "id": str(guide.id),
        "slug": guide.slug,
        "fullName": guide.full_name,
        "title": guide.title,
        "avatarUrl": guide.avatar_url,
        "role": assignment.role,
        "experienceYears": guide.experience_years,
        "ratingAvg": float(guide.rating_avg),
        "reviewCount": guide.review_count,
        "verificationStatus": guide.verification_status,
        "isVerified": guide.verification_status == GuideVerificationStatus.VERIFIED,
        "specialties": [s.name for s in guide.specialties.all()],
        "languages": guide.languages or [],
        "operatingRegions": guide.operating_regions or [],
    }


class TourDepartureSerializer(serializers.ModelSerializer):
    departureId = serializers.UUIDField(source="id", read_only=True)
    startDate = serializers.DateField(source="start_date", read_only=True)
    endDate = serializers.DateField(source="end_date", read_only=True)
    remainingSeats = serializers.IntegerField(source="remaining_seats", read_only=True)
    bookingCutoffAt = serializers.DateTimeField(source="booking_cutoff_at", read_only=True, allow_null=True)
    assignedGuides = serializers.SerializerMethodField()

    class Meta:
        model = TourDeparture
        fields = [
            "departureId",
            "startDate",
            "endDate",
            "max_capacity",
            "confirmed_seats",
            "active_hold_seats",
            "price_modifier_vnd",
            "remainingSeats",
            "status",
            "bookingCutoffAt",
            "assignedGuides",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_assignedGuides(self, obj: TourDeparture) -> list[dict[str, Any]]:
        allow_demo = getattr(settings, "ALLOW_DEMO_DATA", False)
        if hasattr(obj, "_active_departure_guides"):
            assignments = obj._active_departure_guides
        else:
            qs = (
                obj.departure_guides.filter(
                    status=DepartureGuideStatus.ASSIGNED,
                    guide__is_active=True,
                )
                .exclude(guide__verification_status=GuideVerificationStatus.SUSPENDED)
                .select_related("guide")
                .prefetch_related("guide__specialties")
            )
            if not allow_demo:
                qs = qs.filter(guide__is_demo_data=False)
            assignments = list(qs)
        result = []
        for a in assignments:
            guide = a.guide
            if not guide.is_active or guide.verification_status == GuideVerificationStatus.SUSPENDED:
                continue
            if guide.is_demo_data and not allow_demo:
                continue
            result.append(_serialize_departure_guide(a))
        return result
