from uuid import UUID

from django.conf import settings
from django.db.models import Count, F, IntegerField, OuterRef, Prefetch, Q, Subquery
from django.db.models.functions import Coalesce
from rest_framework import serializers

from apps.catalog.models import Destination, Tour
from apps.inventory.models import DepartureGuide, DepartureGuideStatus
from apps.inventory.services import bookable_departures
from apps.partner.models import GuideVerificationStatus
from config.text_utils import normalize_vietnamese, parse_multi_param

VALID_FITNESS_LEVELS = {"EASY", "MODERATE", "CHALLENGING"}
VALID_DURATION_BUCKETS = {"day_trip", "2d1n", "3d2n", "4plus"}


def public_tours():
    qs = Tour.objects.filter(
        status="PUBLISHED",
        partner__verification_status="VERIFIED",
        partner__user__is_active=True,
        partner__user__is_deleted=False,
    )
    return qs if settings.ALLOW_DEMO_DATA else qs.filter(is_demo_data=False)


def destinations_with_counts(queryset=None):
    departures = bookable_departures().filter(max_capacity__gt=F("confirmed_seats") + F("active_hold_seats"))
    counts = (
        public_tours()
        .filter(destination_id=OuterRef("pk"), pk__in=departures.values("tour_id"))
        .order_by()
        .values("destination_id")
        .annotate(n=Count("pk"))
        .values("n")
    )
    return (queryset if queryset is not None else Destination.objects.all()).annotate(
        open_tour_count=Coalesce(Subquery(counts, output_field=IntegerField()), 0)
    )


class DiscoveryFilters(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    destination = serializers.CharField(max_length=500, required=False, allow_blank=True)
    province = serializers.CharField(max_length=500, required=False, allow_blank=True)
    departureCity = serializers.CharField(max_length=500, required=False, allow_blank=True)
    activity = serializers.CharField(max_length=500, required=False, allow_blank=True)
    guide = serializers.CharField(max_length=500, required=False, allow_blank=True)
    durationBucket = serializers.CharField(max_length=200, required=False, allow_blank=True)
    minPriceVnd = serializers.IntegerField(min_value=0, max_value=10**12, required=False)
    maxPriceVnd = serializers.IntegerField(min_value=0, max_value=10**12, required=False)
    durationDays = serializers.IntegerField(min_value=1, max_value=365, required=False)
    date = serializers.DateField(required=False)
    age = serializers.IntegerField(min_value=0, max_value=120, required=False)
    rating = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=5, required=False)
    fitnessLevel = serializers.CharField(max_length=200, required=False, allow_blank=True)
    availableOnly = serializers.BooleanField(required=False)
    minSeats = serializers.IntegerField(min_value=1, max_value=1000, required=False)
    featured = serializers.BooleanField(required=False)
    sort = serializers.ChoiceField(
        choices=["popular", "price_asc", "price_desc", "rating_desc", "newest", "departure_asc"],
        default="popular",
    )

    def validate(self, data):
        if data.get("minPriceVnd", 0) > data.get("maxPriceVnd", 10**12):
            raise serializers.ValidationError("Khoảng giá không hợp lệ.")
        return data


def _active_departure_guides_prefetch() -> Prefetch:
    qs = (
        DepartureGuide.objects.filter(
            status=DepartureGuideStatus.ASSIGNED,
            guide__is_active=True,
        )
        .exclude(guide__verification_status=GuideVerificationStatus.SUSPENDED)
        .select_related("guide")
        .prefetch_related("guide__specialties")
    )
    if not getattr(settings, "ALLOW_DEMO_DATA", False):
        qs = qs.filter(guide__is_demo_data=False)
    return Prefetch("departure_guides", queryset=qs, to_attr="_active_departure_guides")


def _try_uuid(value: str) -> UUID | None:
    try:
        return UUID(str(value))
    except (ValueError, TypeError):
        return None


def search_tours(params):
    # Keep existing URL aliases while validating all effective filter values.
    data = params.copy()
    aliases = {
        "search": "q",
        "min_price_vnd": "minPriceVnd",
        "minPrice": "minPriceVnd",
        "max_price_vnd": "maxPriceVnd",
        "maxPrice": "maxPriceVnd",
        "duration_days": "durationDays",
        "duration": "durationDays",
        "duration_bucket": "durationBucket",
        "fitness_level": "fitnessLevel",
        "fitness": "fitnessLevel",
        "min_seats": "minSeats",
        "departure_city": "departureCity",
    }
    for source, target in aliases.items():
        if source in data and target not in data:
            data[target] = data[source]

    form = DiscoveryFilters(data=data)
    form.is_valid(raise_exception=True)
    p = form.validated_data

    # Parse multi-select values from repeated keys or comma-separated strings.
    destinations = parse_multi_param(params, "destination")
    provinces = parse_multi_param(params, "province")
    departure_cities = parse_multi_param(params, "departureCity", "departure_city")
    activities = parse_multi_param(params, "activity")
    fitness_levels = [v.upper() for v in parse_multi_param(params, "fitnessLevel", "fitness_level", "fitness")]
    duration_buckets = [v.lower() for v in parse_multi_param(params, "durationBucket", "duration_bucket")]
    guides = parse_multi_param(params, "guide")

    invalid_fitness = [v for v in fitness_levels if v not in VALID_FITNESS_LEVELS]
    if invalid_fitness:
        raise serializers.ValidationError({"fitnessLevel": f"Mức độ thể lực không hợp lệ: {', '.join(invalid_fitness)}."})

    invalid_buckets = [v for v in duration_buckets if v not in VALID_DURATION_BUCKETS]
    if invalid_buckets:
        raise serializers.ValidationError({"durationBucket": f"Thời lượng không hợp lệ: {', '.join(invalid_buckets)}."})

    qs = public_tours().select_related("partner__user", "safety_requirement").prefetch_related(
        "images",
        "activities",
        Prefetch("destination", queryset=destinations_with_counts()),
        Prefetch(
            "departures",
            queryset=bookable_departures()
            .prefetch_related(_active_departure_guides_prefetch())
            .order_by("start_date", "pk"),
            to_attr="_open_departures",
        ),
    )

    if destinations:
        qs = qs.filter(destination__slug__in=destinations)
    if activities:
        qs = qs.filter(activities__slug__in=activities)
    if fitness_levels:
        qs = qs.filter(fitness_level__in=fitness_levels)
    if p.get("durationDays"):
        qs = qs.filter(duration_days=p["durationDays"])

    if duration_buckets:
        bucket_q = Q()
        for bucket in duration_buckets:
            if bucket == "day_trip":
                bucket_q |= Q(duration_days=1)
            elif bucket == "2d1n":
                bucket_q |= Q(duration_days=2)
            elif bucket == "3d2n":
                bucket_q |= Q(duration_days=3)
            elif bucket == "4plus":
                bucket_q |= Q(duration_days__gte=4)
        qs = qs.filter(bucket_q)

    if guides:
        guide_uuids = [u for g in guides if (u := _try_uuid(g)) is not None]
        guide_slugs = [g for g in guides if _try_uuid(g) is None]
        guide_filter = Q()
        if guide_uuids:
            guide_filter |= Q(guide_id__in=guide_uuids)
        if guide_slugs:
            guide_filter |= Q(guide__slug__in=guide_slugs)
        guide_tour_ids = (
            DepartureGuide.objects.filter(
                guide_filter,
                status=DepartureGuideStatus.ASSIGNED,
                guide__is_active=True,
            )
            .exclude(guide__verification_status=GuideVerificationStatus.SUSPENDED)
            .values_list("departure__tour_id", flat=True)
            .distinct()
        )
        qs = qs.filter(id__in=guide_tour_ids)

    for key, field in [
        ("minPriceVnd", "base_price_vnd__gte"),
        ("maxPriceVnd", "base_price_vnd__lte"),
        ("rating", "rating_avg__gte"),
    ]:
        if key in p:
            qs = qs.filter(**{field: p[key]})

    if "age" in p:
        qs = qs.filter(min_age__lte=p["age"], max_age__gte=p["age"])
    if p.get("featured"):
        qs = qs.filter(is_featured=True)

    if p.get("date") or p.get("availableOnly") or p.get("minSeats"):
        valid = bookable_departures().filter(
            max_capacity__gte=F("confirmed_seats") + F("active_hold_seats") + p.get("minSeats", 1)
        )
        if p.get("date"):
            valid = valid.filter(start_date=p["date"])
        qs = qs.filter(pk__in=valid.values("tour_id"))

    # Vietnamese diacritic-insensitive matching for q, province, and departureCity.
    q_norm = normalize_vietnamese(p.get("q"))
    prov_norms = [normalize_vietnamese(v) for v in provinces if normalize_vietnamese(v)]
    city_norms = [normalize_vietnamese(v) for v in departure_cities if normalize_vietnamese(v)]
    if q_norm or prov_norms or city_norms:
        # The accent-insensitive pass only needs text. Fetch photos, safety,
        # itineraries and guides once for the resulting page, not every match.
        candidate_qs = (
            qs.select_related(None).prefetch_related(None).select_related("destination")
            .only("id", "title", "summary", "code", "departure_city", "destination__name", "destination__province")
            .distinct()
        )
        if q_norm:
            candidate_qs = candidate_qs.prefetch_related("activities")
        matched_ids = []
        for tour in candidate_qs:
            dest_name = tour.destination.name if tour.destination_id and tour.destination else ""
            dest_prov = tour.destination.province if tour.destination_id and tour.destination else ""
            if prov_norms:
                norm_prov = normalize_vietnamese(dest_prov)
                if not any(pn in norm_prov for pn in prov_norms):
                    continue
            if city_norms:
                norm_city = normalize_vietnamese(tour.departure_city)
                if not any(cn in norm_city for cn in city_norms):
                    continue
            if q_norm:
                haystack = " ".join(
                    [
                        normalize_vietnamese(tour.title),
                        normalize_vietnamese(tour.summary),
                        normalize_vietnamese(tour.code),
                        normalize_vietnamese(dest_name),
                        normalize_vietnamese(dest_prov),
                        normalize_vietnamese(tour.departure_city),
                        " ".join(normalize_vietnamese(a.name) for a in tour.activities.all()),
                    ]
                )
                if q_norm not in haystack:
                    continue
            matched_ids.append(tour.id)
        qs = qs.filter(id__in=matched_ids)

    if p["sort"] == "departure_asc":
        departures = bookable_departures().filter(tour_id=OuterRef("pk")).order_by("start_date", "pk")
        qs = qs.annotate(next_date=Subquery(departures.values("start_date")[:1]))
    elif p["sort"] == "popular":
        qs = qs.annotate(
            popularity=Count(
                "departures__bookings",
                filter=Q(departures__bookings__status__in=["CONFIRMED", "IN_PROGRESS", "COMPLETED"]),
                distinct=True,
            )
        )
    sorts = {
        "popular": ["-popularity", "-review_count", "-rating_avg", "id"],
        "price_asc": ["base_price_vnd", "id"],
        "price_desc": ["-base_price_vnd", "id"],
        "rating_desc": ["-rating_avg", "-review_count", "id"],
        "newest": ["-created_at", "id"],
        "departure_asc": [F("next_date").asc(nulls_last=True), "id"],
    }
    return qs.order_by(*sorts[p["sort"]]).distinct()
