from config.public_reads import PublicListCacheMixin, PublicReadAuthenticationMixin, cache_public_data
from apps.catalog import schemas as api_schemas
from apps.catalog.safety import publish_tour, destination_verified
from apps.catalog.discovery import public_tours, search_tours, DiscoveryFilters, _active_departure_guides_prefetch
from django.conf import settings
from django.db import transaction
from django.db.models import F, Prefetch, Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from rest_framework import generics, status, serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Activity, Destination, Tour, TourStatus
from apps.catalog.serializers import (
    ActivitySerializer,
    DestinationSerializer,
    TourDetailSerializer,
    TourListSerializer,
)
from apps.identity.permissions import IsAdminOrSuperAdminUser, record_security_audit
from apps.partner.models import PartnerVerificationStatus
from config.exceptions import DomainError
from config.middleware import get_correlation_id


class HomeOverviewView(PublicReadAuthenticationMixin, APIView):
    """Public homepage totals and recent persisted reviews of visible tours."""
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.Home)
    @cache_public_data
    def get(self, request: Request) -> Response:
        from django.db.models import Avg, Count
        from apps.content.models import Review

        tours = public_tours()
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        reviews = Review.objects.filter(tour__in=tours, status='PUBLISHED', user__is_deleted=False)
        counts = tours.aggregate(tours=Count("id", distinct=True),
            destinations=Count("destination_id", distinct=True), activities=Count("activities", distinct=True))
        totals = reviews.aggregate(count=Count("id"), rating=Avg("rating"))
        return Response({"data": {
            "tourCount": counts["tours"],
            "destinationCount": counts["destinations"],
            "activityCount": counts["activities"],
            "reviewCount": totals["count"],
            "ratingAvg": round(float(totals["rating"]), 2) if totals["rating"] else None,
            "reviews": [{
                "id": str(review.id), "rating": review.rating,
                "comment": review.comment, "tourTitle": review.tour.title,
                "tourSlug": review.tour.slug,
                "destinationName": review.tour.destination.name,
            } for review in reviews.select_related("tour__destination").order_by("-created_at")[:12]],
        }})


@extend_schema_view(get=extend_schema(parameters=[DiscoveryFilters]))
class TourListSearchView(PublicReadAuthenticationMixin, generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TourListSerializer

    def get_queryset(self):
        return search_tours(self.request.query_params)

    @cache_public_data
    def list(self, request: Request, *args, **kwargs) -> Response:
        response = super().list(request, *args, **kwargs)
        if isinstance(response.data, dict) and "meta" in response.data:
            total = response.data["meta"].get("totalItems", 0)
            response.data["meta"]["suggestedFilterResets"] = (
                ["q", "destination", "minPriceVnd", "maxPriceVnd"] if total == 0 else []
            )
            response.data["empty_state"] = total == 0
        return response


class TourDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.TourEnvelope)
    def get(self, request: Request, slug_or_id: str) -> Response:
        from apps.inventory.models import TourDeparture
        qs = (
            public_tours().select_related("destination", "partner__user", "safety_requirement")
            .prefetch_related(
                "images",
                "itineraries",
                "packages",
                Prefetch(
                    "departures",
                    queryset=TourDeparture.objects.prefetch_related(_active_departure_guides_prefetch()),
                ),
                "activities",
            )
        )
        tour = qs.filter(slug=slug_or_id).first()
        if not tour:
            try:
                tour = qs.filter(id=slug_or_id).first()
            except Exception:
                tour = None
        if not tour or (
            tour.status != TourStatus.PUBLISHED
            and not (request.user and request.user.is_authenticated and request.user.is_staff)
        ) or (tour.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise DomainError(
                detail="Không tìm thấy hành trình tour yêu cầu.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
                title="Không tìm thấy tour",
            )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})


class TourRelatedView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.Related)
    def get(self, request: Request, slug_or_id: str) -> Response:
        tour = public_tours().filter(slug=slug_or_id).first()
        if not tour:
            try:
                tour = public_tours().filter(id=slug_or_id).first()
            except Exception:
                tour = None
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        related = (
            public_tours().filter(destination=tour.destination)
            .exclude(id=tour.id)
            .select_related("destination", "partner__user", "safety_requirement")
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            related = related.filter(is_demo_data=False)
        related = related[:4]
        data = TourListSerializer(related, many=True).data
        return Response({"data": data, "results": data})


@extend_schema_view(get=extend_schema(parameters=[OpenApiParameter('q', str), OpenApiParameter('region', str)]))
class DestinationListView(PublicListCacheMixin, generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DestinationSerializer

    def get_queryset(self):
        from apps.catalog.discovery import destinations_with_counts
        qs = destinations_with_counts()
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        q = (self.request.query_params.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(province__icontains=q) | Q(summary__icontains=q))
        region = (self.request.query_params.get("region") or "").strip().upper()
        if region:
            qs = qs.filter(region=region)
        return qs


class DestinationDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.DestinationEnvelope)
    def get(self, request: Request, slug: str) -> Response:
        dest = Destination.objects.filter(slug=slug).first()
        if not dest or (dest.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise DomainError(
                detail="Không tìm thấy điểm đến.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        data = DestinationSerializer(dest).data
        tours = public_tours().filter(destination=dest).select_related(
            "destination", "partner__user", "safety_requirement"
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        data["tours"] = TourListSerializer(tours, many=True).data
        return Response({"data": data, **data})


class DestinationMapPoisView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.Pois)
    def get(self, request: Request, slug: str) -> Response:
        qs = Destination.objects.filter(slug=slug, is_verified_safe=True)
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        dest = qs.first()
        if not dest or not destination_verified(dest) or dest.latitude is None or dest.longitude is None:
            return Response({"data": [], "results": []})
        poi = {
            "id": str(dest.id),
            "name": dest.name,
            "slug": dest.slug,
            "province": dest.province,
            "latitude": float(dest.latitude),
            "longitude": float(dest.longitude),
            "isVerifiedSafe": destination_verified(dest),
            "isSafetyVerifiedPoi": destination_verified(dest),
        }
        return Response({"data": [poi], "results": [poi]})


class ActivityListView(PublicListCacheMixin, generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ActivitySerializer

    def get_queryset(self):
        qs = Activity.objects.all()
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        return qs


class ActivityDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.ActivityEnvelope)
    def get(self, request: Request, slug: str) -> Response:
        act = Activity.objects.filter(slug=slug).first()
        if not act or (act.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise DomainError(
                detail="Không tìm thấy danh mục trải nghiệm.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        data = ActivitySerializer(act).data
        tours = public_tours().filter(activities=act).select_related(
            "destination", "partner__user", "safety_requirement"
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        data["tours"] = TourListSerializer(tours, many=True).data
        return Response({"data": data, **data})


class AdminTourListCreateView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(responses=api_schemas.AdminTours)
    def get(self, request: Request) -> Response:
        tours = Tour.objects.select_related("destination", "partner__user", "safety_requirement").all()
        data = TourListSerializer(tours, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})


class AdminTourUpdateSerializer(serializers.Serializer):
    base_price_vnd = serializers.IntegerField(min_value=0, max_value=9223372036854775807, required=False)
    basePriceVnd = serializers.IntegerField(min_value=0, max_value=9223372036854775807, required=False)
    cancellation_policy = serializers.CharField(max_length=10000, required=False, allow_blank=True)
    cancellationPolicy = serializers.CharField(max_length=10000, required=False, allow_blank=True)
    title = serializers.CharField(max_length=255, required=False)
    status = serializers.ChoiceField(choices=TourStatus.choices, required=False)


class AdminTourDetailView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(request=AdminTourUpdateSerializer, responses=api_schemas.TourEnvelope)
    @transaction.atomic
    def patch(self, request: Request, tour_id: str) -> Response:
        form = AdminTourUpdateSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        changes = form.validated_data
        tour = Tour.objects.select_for_update().filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        old_price = tour.base_price_vnd
        for target, aliases in {'base_price_vnd': ('base_price_vnd', 'basePriceVnd'),
                                'cancellation_policy': ('cancellation_policy', 'cancellationPolicy'),
                                'title': ('title',), 'status': ('status',)}.items():
            for key in aliases:
                if key in changes:
                    setattr(tour, target, changes[key])
                    break
        tour.save(actor=request.user)

        record_security_audit(
            request,
            action="ADMIN_TOUR_UPDATED",
            target_type="Tour",
            target_id=str(tour.id),
            metadata={"old_price_vnd": old_price, "new_price_vnd": tour.base_price_vnd},
        )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})


class AdminTourApproveView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(request=None, responses=api_schemas.TourEnvelope)
    def post(self, request: Request, tour_id: str) -> Response:
        tour = Tour.objects.select_related("partner").filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        publish_tour(tour, actor=request.user)
        record_security_audit(
            request,
            action="ADMIN_TOUR_APPROVED",
            target_type="Tour",
            target_id=str(tour.id),
        )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})

