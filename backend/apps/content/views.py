from apps.content import schemas as api_schemas
from config.schema_helpers import StatusResponse
from apps.catalog import schemas as catalog_schemas
from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Tour, TourStatus
from apps.catalog.serializers import TourListSerializer
from apps.content.models import Favorite
from apps.identity.permissions import IsAuthenticatedUser
from config.exceptions import DomainError


class FavoriteCreateSerializer(serializers.Serializer):
    tourId = serializers.UUIDField(required=False)
    tourSlug = serializers.SlugField(required=False)


class FavoriteListCreateView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=catalog_schemas.AdminTours)
    def get(self, request: Request) -> Response:
        qs = Favorite.objects.filter(user=request.user).select_related(
            "tour", "tour__destination", "tour__partner", "tour__safety_requirement"
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(tour__is_demo_data=False)
        tours = [fav.tour for fav in qs]
        data = TourListSerializer(tours, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})

    @extend_schema(request=FavoriteCreateSerializer, responses={201: catalog_schemas.TourListEnvelope})
    def post(self, request: Request) -> Response:
        ser = FavoriteCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        tour_id = ser.validated_data.get("tourId")
        tour_slug = ser.validated_data.get("tourSlug")
        if not tour_id and not tour_slug:
            raise DomainError(detail="Cần cung cấp tourId hoặc tourSlug.", code="VALIDATION_ERROR", status_code=400)

        qs = Tour.objects.filter(status=TourStatus.PUBLISHED)
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            qs = qs.filter(is_demo_data=False)
        tour = qs.filter(id=tour_id).first() if tour_id else qs.filter(slug=tour_slug).first()
        if not tour:
            raise DomainError(detail="Không tìm thấy tour.", code="RESOURCE_NOT_FOUND", status_code=404)

        Favorite.objects.get_or_create(user=request.user, tour=tour)
        data = TourListSerializer(tour).data
        return Response({"data": data, **data}, status=status.HTTP_201_CREATED)


class FavoriteDeleteView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=StatusResponse)
    def delete(self, request: Request, tour_id: str) -> Response:
        deleted, _ = Favorite.objects.filter(user=request.user, tour_id=tour_id).delete()
        if not deleted:
            raise DomainError(detail="Tour không có trong danh sách yêu thích.", code="RESOURCE_NOT_FOUND", status_code=404)
        return Response({"status": "REMOVED"}, status=status.HTTP_200_OK)
