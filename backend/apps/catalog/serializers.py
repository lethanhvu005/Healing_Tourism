from apps.catalog.safety import destination_verified, safety_verified
from typing import Any
from drf_spectacular.utils import extend_schema_field
from apps.catalog import schema_fields
from apps.inventory.serializers import TourDepartureSerializer

from rest_framework import serializers
from apps.booking.pricing import unit_prices

from apps.catalog.models import (
    Activity,
    Destination,
    SafetyRequirement,
    Tour,
    TourImage,
    TourItinerary,
    TourPackage,
)


class DestinationSerializer(serializers.ModelSerializer):
    openTourCount = serializers.SerializerMethodField()
    heroImageUrl = serializers.CharField(source="hero_image_url", read_only=True)
    isVerifiedSafe = serializers.SerializerMethodField()
    isSafetyVerifiedPoi = serializers.SerializerMethodField()
    isFeatured = serializers.BooleanField(source="is_featured", read_only=True)
    isDemoData = serializers.BooleanField(source="is_demo_data", read_only=True)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["is_verified_safe"] = destination_verified(instance)
        return data

    def get_isVerifiedSafe(self, obj) -> bool:
        return destination_verified(obj)

    def get_openTourCount(self, obj) -> int:
        if hasattr(obj, 'open_tour_count'):
            return obj.open_tour_count
        from apps.catalog.discovery import public_tours
        from apps.inventory.services import bookable_departures
        from django.db.models import F
        departures = bookable_departures().filter(max_capacity__gt=F('confirmed_seats') + F('active_hold_seats'))
        return public_tours().filter(destination=obj, pk__in=departures.values('tour_id')).count()

    def get_isSafetyVerifiedPoi(self, obj) -> bool:
        return destination_verified(obj)

    class Meta:
        model = Destination
        fields = [
            "id",
            "openTourCount",
            "name",
            "slug",
            "province",
            "region",
            "summary",
            "description",
            "climate", "best_season", "theme",
            "hero_image_url",
            "heroImageUrl",
            "latitude",
            "longitude",
            "is_verified_safe",
            "isVerifiedSafe",
            "isSafetyVerifiedPoi",
            "is_featured",
            "isFeatured",
            "is_demo_data",
            "isDemoData",
        ]


class ActivitySerializer(serializers.ModelSerializer):
    iconName = serializers.CharField(source="icon_name", read_only=True)
    isDemoData = serializers.BooleanField(source="is_demo_data", read_only=True)

    class Meta:
        model = Activity
        fields = ["id", "name", "slug", "icon_name", "iconName", "summary", "safety_guidance", "equipment_guidance", "is_demo_data", "isDemoData"]


class TourImageSerializer(serializers.ModelSerializer):
    url = serializers.CharField(source="image_url", read_only=True)
    altText = serializers.CharField(source="alt_text", read_only=True)
    isCover = serializers.BooleanField(source="is_cover", read_only=True)

    class Meta:
        model = TourImage
        fields = ["id", "image_url", "url", "alt_text", "altText", "width", "height", "is_cover", "isCover", "sort_order"]


class TourItinerarySerializer(serializers.ModelSerializer):
    dayNumber = serializers.IntegerField(source="day_number", read_only=True)
    descriptionHtml = serializers.CharField(source="description", read_only=True)
    mealsIncluded = serializers.CharField(source="meals_included", read_only=True)
    accommodationInfo = serializers.CharField(source="accommodation_info", read_only=True)
    safetyNotes = serializers.CharField(source="safety_notes", read_only=True)

    class Meta:
        model = TourItinerary
        fields = [
            "id",
            "day_number",
            "dayNumber",
            "title",
            "description",
            "descriptionHtml",
            "meals_included",
            "mealsIncluded",
            "accommodation_info",
            "accommodationInfo",
            "safety_notes",
            "safetyNotes",
        ]


class TourPackageSerializer(serializers.ModelSerializer):
    priceDeltaVnd = serializers.IntegerField(source="price_delta_vnd", read_only=True)
    adultPriceVnd = serializers.SerializerMethodField()
    childPriceVnd = serializers.SerializerMethodField()

    class Meta:
        model = TourPackage
        fields = [
            "id",
            "name",
            "code",
            "price_delta_vnd",
            "priceDeltaVnd",
            "adultPriceVnd",
            "childPriceVnd",
            "benefits",
            "is_active",
            "min_party_size",
            "max_party_size",
            "min_age",
            "conditions",
        ]

    def get_adultPriceVnd(self, obj: TourPackage) -> int:
        return unit_prices(obj.tour, obj)[0]

    def get_childPriceVnd(self, obj: TourPackage) -> int:
        return unit_prices(obj.tour, obj)[1]


class SafetyRequirementSerializer(serializers.ModelSerializer):
    verifiedOrganizer = serializers.BooleanField(source="verified_organizer", read_only=True)
    supervisorRatio = serializers.CharField(source="supervisor_ratio", read_only=True)
    insuranceIncluded = serializers.BooleanField(source="insurance_included", read_only=True)
    weatherAlertActive = serializers.BooleanField(source="weather_alert_active", read_only=True)
    emergencyContact = serializers.CharField(source="emergency_contact", read_only=True)
    medicalDisclaimer = serializers.CharField(source="medical_disclaimer", read_only=True)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        confirmed = safety_verified(instance.tour, instance)
        for key in ("verified_organizer", "verifiedOrganizer", "insurance_included", "insuranceIncluded"):
            data[key] = bool(data[key] and confirmed)
        return data

    class Meta:
        model = SafetyRequirement
        fields = [
            "verified_organizer",
            "verifiedOrganizer",
            "supervisor_ratio",
            "supervisorRatio",
            "insurance_included",
            "insuranceIncluded",
            "weather_alert_active",
            "weatherAlertActive",
            "emergency_contact",
            "emergencyContact",
            "medical_disclaimer",
            "medicalDisclaimer",
        ]


class TourListSerializer(serializers.ModelSerializer):
    activities = ActivitySerializer(many=True, read_only=True)
    destination = DestinationSerializer(read_only=True)
    durationDays = serializers.IntegerField(source="duration_days", read_only=True)
    durationNights = serializers.IntegerField(source="duration_nights", read_only=True)
    basePriceVnd = serializers.IntegerField(source="base_price_vnd", read_only=True)
    verifiedRatingAvg = serializers.FloatField(source="rating_avg", read_only=True)
    verifiedReviewCount = serializers.IntegerField(source="review_count", read_only=True)
    isDemoData = serializers.BooleanField(source="is_demo_data", read_only=True)
    isFeatured = serializers.BooleanField(source="is_featured", read_only=True)
    safetySummary = serializers.SerializerMethodField()
    coverImage = serializers.SerializerMethodField()
    nextOpenDeparture = serializers.SerializerMethodField()
    assignedGuides = serializers.SerializerMethodField()

    class Meta:
        model = Tour
        fields = [
            "id",
            "code",
            "activities",
            "title",
            "slug",
            "summary",
            "destination",
            "duration_days",
            "durationDays",
            "duration_nights",
            "durationNights",
            "base_price_vnd",
            "basePriceVnd",
            "min_age",
            "max_age",
            "require_guardian_consent",
            "fitness_level",
            "status",
            "is_featured",
            "isFeatured",
            "rating_avg",
            "verifiedRatingAvg",
            "review_count",
            "verifiedReviewCount",
            "is_demo_data",
            "isDemoData",
            "safetySummary",
            "coverImage",
            "nextOpenDeparture",
            "assignedGuides",
        ]

    @extend_schema_field(schema_fields.SafetySummary)
    def get_safetySummary(self, obj: Tour) -> dict[str, Any]:
        verified = safety_verified(obj)
        return {
            "fitnessLevel": obj.fitness_level,
            "minAge": obj.min_age,
            "maxAge": obj.max_age,
            "requireGuardianConsent": obj.require_guardian_consent,
            "organizerVerified": verified,
        }

    @extend_schema_field(schema_fields.CoverImage)
    def get_coverImage(self, obj: Tour) -> dict[str, Any]:
        img = obj.images.first()
        if img:
            return {
                "url": img.image_url,
                "altText": img.alt_text,
                "width": img.width,
                "height": img.height,
            }
        return {
            "url": obj.destination.hero_image_url if obj.destination else "/assets/images/tours/default.webp",
            "altText": obj.title,
            "width": 1200,
            "height": 800,
        }

    @extend_schema_field(schema_fields.NextDeparture(allow_null=True))
    def get_nextOpenDeparture(self, obj: Tour) -> dict[str, Any] | None:
        from apps.inventory.services import bookable_departures
        dep = (next(iter(obj._open_departures), None) if hasattr(obj, '_open_departures')
               else bookable_departures().filter(tour=obj).order_by("start_date", 'pk').first())
        if not dep:
            return None
        return {
            "departureId": str(dep.id),
            "startDate": str(dep.start_date),
            "remainingSeats": dep.remaining_seats,
        }

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_assignedGuides(self, obj: Tour) -> list[dict[str, Any]]:
        from django.conf import settings
        from apps.inventory.models import DepartureGuide, DepartureGuideStatus
        from apps.inventory.serializers import _serialize_departure_guide
        from apps.inventory.services import bookable_departures
        from apps.partner.models import GuideVerificationStatus

        allow_demo = getattr(settings, "ALLOW_DEMO_DATA", False)
        seen: set[str] = set()
        guides: list[dict[str, Any]] = []

        departures = getattr(obj, "_open_departures", None)
        next_dep = next(iter(departures), None) if departures is not None else (
            bookable_departures().filter(tour=obj).order_by("start_date", "pk").first()
        )
        if not next_dep:
            return guides

        dep_guides = getattr(next_dep, "_active_departure_guides", None)
        if dep_guides is None:
            qs = (
                DepartureGuide.objects.filter(
                    departure=next_dep,
                    status=DepartureGuideStatus.ASSIGNED,
                    guide__is_active=True,
                )
                .exclude(guide__verification_status=GuideVerificationStatus.SUSPENDED)
                .select_related("guide")
            )
            if not allow_demo:
                qs = qs.filter(guide__is_demo_data=False)
            dep_guides = list(qs)

        for a in dep_guides:
            g = a.guide
            gid = str(g.id)
            if gid in seen or not g.is_active or g.verification_status == GuideVerificationStatus.SUSPENDED:
                continue
            if g.is_demo_data and not allow_demo:
                continue
            seen.add(gid)
            guides.append(_serialize_departure_guide(a))
        return guides


class TourDetailSerializer(TourListSerializer):
    activities = ActivitySerializer(many=True, read_only=True)
    images = TourImageSerializer(many=True, read_only=True)
    itineraries = TourItinerarySerializer(many=True, read_only=True)
    packages = TourPackageSerializer(many=True, read_only=True)
    safety_requirement = SafetyRequirementSerializer(read_only=True)
    safetyRequirements = serializers.SerializerMethodField()
    departures = serializers.SerializerMethodField()
    partner = serializers.SerializerMethodField()

    def to_representation(self, instance):
        data = super().to_representation(instance)
        safety = getattr(instance, "safety_requirement", None)
        if not safety or not safety.insurance_included or not safety_verified(instance, safety):
            data["insurance_info"] = ""
        return data

    class Meta(TourListSerializer.Meta):
        fields = TourListSerializer.Meta.fields + [
            "description",
            "max_group_size",
            "pickup_point",
            "departure_city",
            "dropoff_point",
            "max_group_size",
            "inclusions",
            "exclusions",
            "child_policy",
            "cancellation_policy",
            "weather_policy",
            "insurance_info",
            "partner",
            "activities",
            "images",
            "itineraries",
            "packages",
            "safety_requirement",
            "safetyRequirements",
            "departures",
        ]

    @extend_schema_field(schema_fields.TourPartner)
    def get_partner(self, obj: Tour) -> dict[str, Any]:
        return {
            "id": str(obj.partner.id),
            "companyName": obj.partner.company_name,
            "company_name": obj.partner.company_name,
            "travelLicenseNo": obj.partner.legal_registration_number,
            "verificationStatus": obj.partner.verification_status,
        }

    @extend_schema_field(schema_fields.SafetyRequirements)
    def get_safetyRequirements(self, obj: Tour) -> dict[str, Any]:
        sr = getattr(obj, "safety_requirement", None)
        return {
            "fitnessLevel": obj.fitness_level,
            "minAge": obj.min_age,
            "maxAge": obj.max_age,
            "requireGuardianConsent": obj.require_guardian_consent,
            "verifiedOrganizer": bool(sr and sr.verified_organizer and safety_verified(obj, sr)),
            "supervisorRatio": sr.supervisor_ratio if sr else "",
            "insuranceIncluded": bool(sr and sr.insurance_included and safety_verified(obj, sr)),
            "weatherAlertActive": sr.weather_alert_active if sr else False,
            "emergencyContact": sr.emergency_contact if sr else "",
            "weatherCancellationPolicy": obj.weather_policy,
            "medicalDisclaimer": sr.medical_disclaimer if sr else "",
        }

    @extend_schema_field(TourDepartureSerializer(many=True))
    def get_departures(self, obj: Tour) -> list[dict[str, Any]]:
        from apps.inventory.serializers import TourDepartureSerializer

        return TourDepartureSerializer(obj.departures.all(), many=True).data
