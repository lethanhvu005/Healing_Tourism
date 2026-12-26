from config.public_reads import PublicReadAuthenticationMixin, cache_public_data
from collections import Counter
from typing import Any

from django.conf import settings
from django.db.models import Count, Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from config.schema_helpers import shape, Text, Integer, Boolean
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.catalog.discovery import destinations_with_counts, public_tours
from apps.catalog.models import Activity, Destination
from apps.content.experiences_views import public_community_posts_queryset
from apps.partner.guide_services import public_guides_queryset
from config.text_utils import normalize_vietnamese

FITNESS_LABELS = {
    "EASY": "Nhẹ nhàng",
    "MODERATE": "Trung bình",
    "CHALLENGING": "Thử thách",
}

PRICE_BUCKETS = [
    {"id": "under_500k", "key": "under_500k", "label": "Dưới 500.000đ", "minPriceVnd": 0, "maxPriceVnd": 499_999},
    {"id": "500k_1m", "key": "500k_1m", "label": "500.000đ – 1.000.000đ", "minPriceVnd": 500_000, "maxPriceVnd": 1_000_000},
    {"id": "1m_2m", "key": "1m_2m", "label": "1.000.000đ – 2.000.000đ", "minPriceVnd": 1_000_001, "maxPriceVnd": 2_000_000},
    {"id": "2m_5m", "key": "2m_5m", "label": "2.000.000đ – 5.000.000đ", "minPriceVnd": 2_000_001, "maxPriceVnd": 5_000_000},
    {"id": "over_5m", "key": "over_5m", "label": "Trên 5.000.000đ", "minPriceVnd": 5_000_001, "maxPriceVnd": None},
]


TourFilterOptionsResponse = shape(
    "TourFilterOptionsResponse",
    data=serializers.DictField(),
    provinces=serializers.ListField(child=serializers.CharField()),
    destinations=serializers.ListField(child=serializers.DictField()),
    departureCities=serializers.ListField(child=serializers.CharField()),
    activities=serializers.ListField(child=serializers.DictField()),
    guides=serializers.ListField(child=serializers.DictField()),
    fitnessLevels=serializers.ListField(child=serializers.DictField()),
    priceRanges=serializers.ListField(child=serializers.DictField()),
    minPriceVnd=Integer(),
    maxPriceVnd=Integer(),
    durationOptions=serializers.ListField(child=serializers.DictField()),
)

GlobalSearchResponse = shape(
    "GlobalSearchResponse",
    data=serializers.DictField(),
    query=Text(),
    tours=serializers.ListField(child=serializers.DictField()),
    destinations=serializers.ListField(child=serializers.DictField()),
    guides=serializers.ListField(child=serializers.DictField()),
    communityPosts=serializers.ListField(child=serializers.DictField()),
)


class TourFilterOptionsView(PublicReadAuthenticationMixin, APIView):
    """Real PostgreSQL-backed filter facets for tour discovery."""

    permission_classes = [AllowAny]

    @extend_schema(responses={200: TourFilterOptionsResponse})
    @cache_public_data
    def get(self, request: Request) -> Response:
        tours_qs = public_tours().select_related("destination")
        tours_rows = list(
            tours_qs.values(
                "id",
                "base_price_vnd",
                "duration_days",
                "fitness_level",
                "departure_city",
                "destination__id",
                "destination__slug",
                "destination__name",
                "destination__province",
                "destination__region",
            )
        )

        province_counts: Counter[str] = Counter()
        city_counts: Counter[str] = Counter()
        fitness_counts: Counter[str] = Counter()
        dest_counts: Counter[str] = Counter()
        dest_meta: dict[str, dict[str, Any]] = {}
        duration_counts: Counter[str] = Counter()
        prices: list[int] = []

        for row in tours_rows:
            prov = (row["destination__province"] or "").strip()
            if prov:
                province_counts[prov] += 1

            city = (row["departure_city"] or "").strip()
            if city:
                city_counts[city] += 1

            fl = row["fitness_level"]
            if fl:
                fitness_counts[fl] += 1

            d_slug = row["destination__slug"]
            if d_slug:
                dest_counts[d_slug] += 1
                if d_slug not in dest_meta:
                    dest_meta[d_slug] = {
                        "id": str(row["destination__id"]),
                        "slug": d_slug,
                        "name": row["destination__name"],
                        "province": prov,
                        "region": row["destination__region"],
                    }

            days = row["duration_days"] or 0
            if days == 1:
                duration_counts["day_trip"] += 1
            elif days == 2:
                duration_counts["2d1n"] += 1
            elif days == 3:
                duration_counts["3d2n"] += 1
            elif days >= 4:
                duration_counts["4plus"] += 1

            if row["base_price_vnd"] is not None:
                prices.append(int(row["base_price_vnd"]))

        provinces = [
            {"value": prov, "label": prov, "count": count}
            for prov, count in sorted(province_counts.items(), key=lambda x: x[0])
        ]
        departure_cities = [
            {"value": city, "label": city, "count": count}
            for city, count in sorted(city_counts.items(), key=lambda x: x[0])
        ]
        destinations = [
            {**meta, "count": dest_counts[slug]}
            for slug, meta in sorted(dest_meta.items(), key=lambda x: x[1]["name"])
        ]

        activities_qs = (
            Activity.objects.filter(tours__in=tours_qs)
            .annotate(tour_count=Count("tours", filter=Q(tours__in=tours_qs), distinct=True))
            .distinct()
            .order_by("name")
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            activities_qs = activities_qs.filter(is_demo_data=False)
        activities = [
            {
                "id": str(act.id),
                "slug": act.slug,
                "name": act.name,
                "iconName": act.icon_name,
                "count": act.tour_count,
            }
            for act in activities_qs
        ]

        guides = [
            {
                "id": str(g.id),
                "slug": g.slug,
                "fullName": g.full_name,
                "title": g.title,
                "avatarUrl": g.avatar_url,
                "ratingAvg": float(g.rating_avg),
            }
            for g in public_guides_queryset()[:50]
        ]

        fitness_levels = [
            {"value": code, "label": label, "count": fitness_counts.get(code, 0)}
            for code, label in FITNESS_LABELS.items()
        ]

        price_ranges = []
        for bucket in PRICE_BUCKETS:
            lo = bucket["minPriceVnd"]
            hi = bucket["maxPriceVnd"]
            cnt = sum(1 for pr in prices if pr >= lo and (hi is None or pr <= hi))
            price_ranges.append({**bucket, "count": cnt})

        duration_options = [
            {"key": "day_trip", "value": "day_trip", "label": "Trong ngày (1N)", "count": duration_counts.get("day_trip", 0)},
            {"key": "2d1n", "value": "2d1n", "label": "2 ngày 1 đêm", "count": duration_counts.get("2d1n", 0)},
            {"key": "3d2n", "value": "3d2n", "label": "3 ngày 2 đêm", "count": duration_counts.get("3d2n", 0)},
            {"key": "4plus", "value": "4plus", "label": "Từ 4 ngày trở lên", "count": duration_counts.get("4plus", 0)},
        ]

        payload = {
            "provinces": [item["value"] for item in provinces],
            "destinations": destinations,
            "departureCities": [item["value"] for item in departure_cities],
            "activities": activities,
            "guides": guides,
            "fitnessLevels": fitness_levels,
            "priceRanges": [{**item, "key": item["id"]} for item in price_ranges],
            "minPriceVnd": min(prices) if prices else 0,
            "maxPriceVnd": max(prices) if prices else 0,
            "durationOptions": [{**item, "key": item["value"]} for item in duration_options],
        }
        return Response({"data": payload, **payload})


class GlobalSearchView(APIView):
    """Unified public search across Tours, Destinations, Guides, and Community Posts."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "global_search"

    @extend_schema(
        parameters=[OpenApiParameter("q", str), OpenApiParameter("limit", int)],
        responses={200: GlobalSearchResponse},
    )
    def get(self, request: Request) -> Response:
        raw_q = (request.query_params.get("q") or "").strip()[:200]
        q_norm = normalize_vietnamese(raw_q)
        try:
            limit = max(1, min(int(request.query_params.get("limit", 6)), 20))
        except (TypeError, ValueError):
            limit = 6

        if not q_norm:
            empty = {"tours": [], "destinations": [], "guides": [], "communityPosts": [], "query": raw_q}
            return Response({"data": empty, **empty})

        # 1. Public Tours
        tours_qs = public_tours().select_related("destination").prefetch_related("images", "activities")
        matched_tours = []
        for tour in tours_qs:
            dest_name = tour.destination.name if tour.destination_id and tour.destination else ""
            dest_prov = tour.destination.province if tour.destination_id and tour.destination else ""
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
            if q_norm in haystack:
                first_img = tour.images.first()
                cover = (
                    first_img.image_url
                    if first_img
                    else (tour.destination.hero_image_url if tour.destination else "")
                )
                matched_tours.append(
                    {
                        "id": str(tour.id),
                        "slug": tour.slug,
                        "title": tour.title,
                        "summary": tour.summary,
                        "basePriceVnd": tour.base_price_vnd,
                        "durationDays": tour.duration_days,
                        "fitness_level": tour.fitness_level,
                        "destinationName": dest_name,
                        "province": dest_prov,
                        "destination": (
                            {
                                "id": str(tour.destination.id),
                                "slug": tour.destination.slug,
                                "name": dest_name,
                                "province": dest_prov,
                                "heroImageUrl": tour.destination.hero_image_url,
                            }
                            if tour.destination_id and tour.destination
                            else {"id": "", "slug": "", "name": dest_name, "province": dest_prov, "heroImageUrl": ""}
                        ),
                        "coverImageUrl": cover,
                        "coverImage": {"url": cover, "altText": first_img.alt_text if first_img else tour.title},
                        "ratingAvg": float(tour.rating_avg),
                        "verifiedRatingAvg": float(tour.rating_avg),
                        "verifiedReviewCount": tour.review_count,
                    }
                )
                if len(matched_tours) >= limit:
                    break

        # 2. Destinations
        dest_qs = destinations_with_counts()
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            dest_qs = dest_qs.filter(is_demo_data=False)
        matched_destinations = []
        for dest in dest_qs:
            haystack = " ".join(
                [
                    normalize_vietnamese(dest.name),
                    normalize_vietnamese(dest.province),
                    normalize_vietnamese(dest.summary),
                ]
            )
            if q_norm in haystack:
                matched_destinations.append(
                    {
                        "id": str(dest.id),
                        "slug": dest.slug,
                        "name": dest.name,
                        "province": dest.province,
                        "region": dest.region,
                        "summary": dest.summary,
                        "heroImageUrl": dest.hero_image_url,
                        "openTourCount": getattr(dest, "open_tour_count", 0),
                    }
                )
                if len(matched_destinations) >= limit:
                    break

        # 3. Public Guides (strictly safe fields only)
        matched_guides = []
        for guide in public_guides_queryset():
            haystack = " ".join(
                [
                    normalize_vietnamese(guide.full_name),
                    normalize_vietnamese(guide.title),
                    normalize_vietnamese(guide.short_bio),
                    " ".join(normalize_vietnamese(r) for r in (guide.operating_regions or [])),
                    " ".join(normalize_vietnamese(s.name) for s in guide.specialties.all()),
                ]
            )
            if q_norm in haystack:
                matched_guides.append(
                    {
                        "id": str(guide.id),
                        "slug": guide.slug,
                        "fullName": guide.full_name,
                        "title": guide.title,
                        "shortBio": guide.short_bio,
                        "avatarUrl": guide.avatar_url,
                        "operatingRegions": guide.operating_regions or [],
                        "languages": guide.languages or [],
                        "specialties": [s.name for s in guide.specialties.all()],
                        "ratingAvg": float(guide.rating_avg),
                        "reviewCount": guide.review_count,
                        "experienceYears": guide.experience_years,
                        "verificationStatus": guide.verification_status,
                    }
                )
                if len(matched_guides) >= limit:
                    break

        # 4. Published Community Posts
        matched_posts = []
        q_compact = q_norm.replace(" ", "")
        for post in public_community_posts_queryset():
            normalized_tags = [normalize_vietnamese(h) for h in (post.hashtags or [])]
            haystack = " ".join(
                [
                    normalize_vietnamese(post.title),
                    normalize_vietnamese(post.body),
                    normalize_vietnamese(post.topic),
                    " ".join(normalized_tags),
                    normalize_vietnamese(post.destination.name if post.destination_id and post.destination else ""),
                    normalize_vietnamese(post.destination.province if post.destination_id and post.destination else ""),
                    normalize_vietnamese(post.tour.title if post.tour_id and post.tour else ""),
                ]
            )
            tag_match = bool(q_compact) and any(q_compact in t.replace(" ", "") for t in normalized_tags)
            if q_norm in haystack or tag_match:
                profile = getattr(post.author, "profile", None)
                author_name = (profile.full_name if profile and profile.full_name else post.author.email.split("@")[0])
                matched_posts.append(
                    {
                        "id": str(post.id),
                        "title": post.title,
                        "body": post.body[:240],
                        "topic": post.topic,
                        "hashtags": post.hashtags or [],
                        "authorName": author_name,
                        "author": {
                            "id": str(post.author_id),
                            "fullName": author_name,
                        },
                        "likesCount": post.likes_count,
                        "commentsCount": post.comments_count,
                        "createdAt": post.created_at.isoformat(),
                    }
                )
                if len(matched_posts) >= limit:
                    break

        payload = {
            "query": raw_q,
            "tours": matched_tours,
            "destinations": matched_destinations,
            "guides": matched_guides,
            "communityPosts": matched_posts,
        }
        return Response({"data": payload, **payload})

