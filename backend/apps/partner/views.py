from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import (
    IsAdminOrSuperAdminUser,
    IsPartnerUser,
    record_security_audit,
)
from apps.partner.models import Partner, PartnerSettlement, PartnerVerificationStatus
from apps.partner.serializers import PartnerSerializer, PartnerSettlementSerializer
from config.exceptions import DomainError


def get_actor_partner(request: Request) -> Partner:
    partner = Partner.objects.filter(user=request.user).first()
    if not partner:
        raise DomainError(
            detail="Tài khoản chưa được liên kết với hồ sơ Đối tác.",
            code="PARTNER_PROFILE_NOT_FOUND",
            status_code=status.HTTP_403_FORBIDDEN,
            title="Chưa có hồ sơ đối tác",
        )
    return partner


class PartnerProfileView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: PartnerSerializer})
    def get(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})

    @extend_schema(request=PartnerSerializer, responses={200: PartnerSerializer})
    def patch(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        if "company_name" in request.data or "companyName" in request.data:
            partner.company_name = request.data.get("company_name") or request.data.get("companyName")
        if "legal_registration_number" in request.data or "travelLicenseNo" in request.data:
            partner.legal_registration_number = (
                request.data.get("legal_registration_number") or request.data.get("travelLicenseNo")
            )
        partner.save()
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})


class PartnerTourListView(APIView):
    permission_classes = [IsPartnerUser]

    def get(self, request: Request) -> Response:
        from apps.catalog.models import Tour
        from apps.catalog.serializers import TourListSerializer

        partner = get_actor_partner(request)
        tours = Tour.objects.filter(partner=partner).select_related("destination", "partner", "safety_requirement")
        data = TourListSerializer(tours, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})


class PartnerTourDetailView(APIView):
    permission_classes = [IsPartnerUser]

    def get(self, request: Request, tour_id: str) -> Response:
        from apps.catalog.models import Tour
        from apps.catalog.serializers import TourDetailSerializer

        partner = get_actor_partner(request)
        tour = Tour.objects.filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_TOUR_ACCESS_BLOCKED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(tour.partner_id)},
            )
            raise DomainError(
                detail="Bạn không có quyền truy cập tour thuộc đối tác khác.",
                code="TENANT_ACCESS_DENIED",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Truy cập chéo Tenant bị từ chối",
            )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})

    def patch(self, request: Request, tour_id: str) -> Response:
        from apps.catalog.models import Tour, TourStatus
        from apps.catalog.serializers import TourDetailSerializer

        partner = get_actor_partner(request)
        tour = Tour.objects.filter(id=tour_id).first()
        if not tour:
            raise DomainError(
                detail="Không tìm thấy tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_TOUR_EDIT_BLOCKED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(tour.partner_id)},
            )
            raise DomainError(
                detail="Bạn không có quyền chỉnh sửa tour thuộc đối tác khác.",
                code="TENANT_ACCESS_DENIED",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Truy cập chéo Tenant bị từ chối",
            )
        if "title" in request.data:
            tour.title = request.data["title"]
        if "summary" in request.data:
            tour.summary = request.data["summary"]
        if "base_price_vnd" in request.data or "basePriceVnd" in request.data:
            tour.base_price_vnd = int(request.data.get("base_price_vnd") or request.data.get("basePriceVnd"))
        if "safety_requirement" in request.data or "min_age" in request.data:
            tour.status = TourStatus.PENDING_REVIEW
        tour.save()
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})


class PartnerBookingListView(APIView):
    permission_classes = [IsPartnerUser]

    def get(self, request: Request) -> Response:
        from apps.booking.models import Booking
        from apps.booking.serializers import BookingSerializer

        partner = get_actor_partner(request)
        bookings = Booking.objects.filter(departure__tour__partner=partner).select_related(
            "departure", "departure__tour", "package", "user"
        )
        data = BookingSerializer(bookings, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})


class PartnerBookingDetailView(APIView):
    permission_classes = [IsPartnerUser]

    def get(self, request: Request, booking_id: str) -> Response:
        from apps.booking.models import Booking
        from apps.booking.serializers import BookingSerializer

        partner = get_actor_partner(request)
        booking = Booking.objects.select_related("departure__tour").filter(id=booking_id).first()
        if not booking:
            raise DomainError(
                detail="Không tìm thấy đơn đặt tour.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if booking.departure.tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_BOOKING_ACCESS_BLOCKED",
                target_type="Booking",
                target_id=str(booking.id),
                metadata={
                    "actor_partner_id": str(partner.id),
                    "owner_partner_id": str(booking.departure.tour.partner_id),
                },
            )
            raise DomainError(
                detail="Bạn không có quyền truy cập đơn đặt tour thuộc đối tác khác.",
                code="TENANT_ACCESS_DENIED",
                status_code=status.HTTP_403_FORBIDDEN,
                title="Truy cập chéo Tenant bị từ chối",
            )
        data = BookingSerializer(booking).data
        return Response({"data": data, **data})


class PartnerSettlementListView(generics.ListAPIView):
    permission_classes = [IsPartnerUser]
    serializer_class = PartnerSettlementSerializer

    def get_queryset(self):
        partner = get_actor_partner(self.request)
        return PartnerSettlement.objects.filter(partner=partner)


class AdminPartnerListView(generics.ListAPIView):
    permission_classes = [IsAdminOrSuperAdminUser]
    serializer_class = PartnerSerializer
    queryset = Partner.objects.all()


class AdminPartnerVerifyView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    def patch(self, request: Request, partner_id: str) -> Response:
        partner = Partner.objects.filter(id=partner_id).first()
        if not partner:
            raise DomainError(
                detail="Không tìm thấy đối tác.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        new_status = request.data.get("verification_status") or request.data.get("verificationStatus")
        if new_status not in PartnerVerificationStatus.values:
            raise DomainError(
                detail="Trạng thái xác minh không hợp lệ.",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        partner.verification_status = new_status
        partner.save(update_fields=["verification_status", "updated_at"])
        record_security_audit(
            request,
            action="PARTNER_VERIFICATION_UPDATED",
            target_type="Partner",
            target_id=str(partner.id),
            metadata={"verification_status": new_status},
        )
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})
