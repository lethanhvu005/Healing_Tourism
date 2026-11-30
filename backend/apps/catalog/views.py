from django.conf import settings
from django.db.models import F, Q
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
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


class HomeOverviewView(APIView):
    """Public homepage totals and recent persisted reviews of visible tours."""
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        from django.db.models import Avg, Count
        from apps.content.models import Review

        tours = Tour.objects.filter(status=TourStatus.PUBLISHED)
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        reviews = Review.objects.filter(tour__in=tours)
        totals = reviews.aggregate(count=Count("id"), rating=Avg("rating"))
        return Response({"data": {
            "tourCount": tours.count(),
            "destinationCount": tours.values("destination_id").distinct().count(),
            "activityCount": Activity.objects.filter(tours__in=tours).distinct().count(),
            "reviewCount": totals["count"],
            "ratingAvg": round(float(totals["rating"]), 2) if totals["rating"] else None,
            "reviews": [{
                "id": str(review.id), "rating": review.rating,
                "comment": review.comment, "tourTitle": review.tour.title,
                "tourSlug": review.tour.slug,
                "destinationName": review.tour.destination.name,
            } for review in reviews.select_related("tour__destination").order_by("-created_at")[:12]],
        }})


class TourListSearchView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TourListSerializer

    def get_queryset(self):
        qs = (
            Tour.objects.filter(status=TourStatus.PUBLISHED)
            .select_related("destination", "partner", "safety_requirement")
            .prefetch_related("images", "departures", "activities")
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        params = self.request.query_params
        q = (params.get("q") or params.get("search") or "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(destination__name__icontains=q)
                | Q(destination__province__icontains=q)
                | Q(code__icontains=q)
            )

        dest = (params.get("destination") or "").strip()
        if dest:
            qs = qs.filter(Q(destination__slug=dest) | Q(destination__name__icontains=dest))

        activity = (params.get("activity") or "").strip()
        if activity:
            qs = qs.filter(activities__slug=activity)

        min_price = params.get("minPriceVnd") or params.get("min_price_vnd")
        if min_price is not None and str(min_price).isdigit():
            qs = qs.filter(base_price_vnd__gte=int(min_price))

        max_price = params.get("maxPriceVnd") or params.get("max_price_vnd")
        if max_price is not None and str(max_price).isdigit():
            qs = qs.filter(base_price_vnd__lte=int(max_price))

        duration = params.get("durationDays") or params.get("duration_days")
        if duration is not None and str(duration).isdigit():
            qs = qs.filter(duration_days=int(duration))

        fitness = (params.get("fitnessLevel") or params.get("fitness_level") or "").strip().upper()
        if fitness:
            qs = qs.filter(fitness_level=fitness)

        featured = (params.get("featured") or "").strip().lower()
        if featured in ("true", "1"):
            qs = qs.filter(is_featured=True)

        min_seats = params.get("minSeats") or params.get("min_seats")
        if min_seats is not None and str(min_seats).isdigit():
            needed = int(min_seats)
            qs = qs.filter(
                departures__status="OPEN",
                departures__max_capacity__gte=F("departures__confirmed_seats") + F("departures__active_hold_seats") + needed,
            )

        sort = (params.get("sort") or "popular").strip()
        sort_map = {
            "popular": ["-is_featured", "-rating_avg", "-review_count"],
            "price_asc": ["base_price_vnd", "id"],
            "price_desc": ["-base_price_vnd", "id"],
            "rating_desc": ["-rating_avg", "-review_count"],
            "newest": ["-created_at"],
            "departure_asc": ["departures__start_date", "id"],
        }
        qs = qs.order_by(*sort_map.get(sort, ["-is_featured", "-rating_avg"])).distinct()
        return qs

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

    @extend_schema(responses={200: TourDetailSerializer})
    def get(self, request: Request, slug_or_id: str) -> Response:
        qs = (
            Tour.objects.select_related("destination", "partner", "safety_requirement")
            .prefetch_related("images", "itineraries", "packages", "departures", "activities")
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

    def get(self, request: Request, slug_or_id: str) -> Response:
        tour = Tour.objects.filter(slug=slug_or_id).first()
        if not tour:
            try:
                tour = Tour.objects.filter(id=slug_or_id).first()
            except Exception:
                tour = None
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        related = (
            Tour.objects.filter(status=TourStatus.PUBLISHED, destination=tour.destination)
            .exclude(id=tour.id)
            .select_related("destination", "partner", "safety_requirement")
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            related = related.filter(is_demo_data=False)
        related = related[:4]
        data = TourListSerializer(related, many=True).data
        return Response({"data": data, "results": data})


class DestinationListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DestinationSerializer

    def get_queryset(self):
        qs = Destination.objects.all()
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

    def get(self, request: Request, slug: str) -> Response:
        dest = Destination.objects.filter(slug=slug).first()
        if not dest or (dest.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise DomainError(
                detail="Không tìm thấy điểm đến.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        data = DestinationSerializer(dest).data
        tours = Tour.objects.filter(destination=dest, status=TourStatus.PUBLISHED).select_related(
            "destination", "partner", "safety_requirement"
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        data["tours"] = TourListSerializer(tours, many=True).data
        return Response({"data": data, **data})


class DestinationMapPoisView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, slug: str) -> Response:
        qs = Destination.objects.filter(slug=slug, is_verified_safe=True)
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        dest = qs.first()
        if not dest:
            return Response({"data": [], "results": []})
        poi = {
            "id": str(dest.id),
            "name": dest.name,
            "slug": dest.slug,
            "province": dest.province,
            "latitude": float(dest.latitude),
            "longitude": float(dest.longitude),
            "isVerifiedSafe": dest.is_verified_safe,
            "isSafetyVerifiedPoi": dest.is_verified_safe,
        }
        return Response({"data": [poi], "results": [poi]})


class ActivityListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ActivitySerializer

    def get_queryset(self):
        qs = Activity.objects.all()
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        return qs


class ActivityDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, slug: str) -> Response:
        act = Activity.objects.filter(slug=slug).first()
        if not act or (act.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise DomainError(
                detail="Không tìm thấy danh mục trải nghiệm.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        data = ActivitySerializer(act).data
        tours = Tour.objects.filter(activities=act, status=TourStatus.PUBLISHED).select_related(
            "destination", "partner", "safety_requirement"
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            tours = tours.filter(is_demo_data=False)
        data["tours"] = TourListSerializer(tours, many=True).data
        return Response({"data": data, **data})


class AdminTourListCreateView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    def get(self, request: Request) -> Response:
        tours = Tour.objects.select_related("destination", "partner", "safety_requirement").all()
        data = TourListSerializer(tours, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})


class AdminTourDetailView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    def patch(self, request: Request, tour_id: str) -> Response:
        tour = Tour.objects.filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        old_price = tour.base_price_vnd
        if "base_price_vnd" in request.data or "basePriceVnd" in request.data:
            new_price = int(request.data.get("base_price_vnd") or request.data.get("basePriceVnd"))
            if new_price < 0:
                raise DomainError(detail="Giá tour không được âm.", code="VALIDATION_ERROR", status_code=400)
            tour.base_price_vnd = new_price
        if "cancellation_policy" in request.data or "cancellationPolicy" in request.data:
            tour.cancellation_policy = str(
                request.data.get("cancellation_policy") or request.data.get("cancellationPolicy")
            )
        if "title" in request.data:
            tour.title = request.data["title"]
        if "status" in request.data:
            tour.status = request.data["status"]
        tour.save()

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

    def post(self, request: Request, tour_id: str) -> Response:
        tour = Tour.objects.select_related("partner").filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if tour.partner.verification_status != PartnerVerificationStatus.VERIFIED:
            raise DomainError(
                detail="Đối tác chưa được xác minh pháp lý (VERIFIED), không thể xuất bản tour.",
                code="PARTNER_NOT_VERIFIED",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        tour.status = TourStatus.PUBLISHED
        tour.save(update_fields=["status", "updated_at"])
        record_security_audit(
            request,
            action="ADMIN_TOUR_APPROVED",
            target_type="Tour",
            target_id=str(tour.id),
        )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})
