from datetime import datetime, time, timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.schemas import BookingEnvelope, Bookings
from apps.catalog import schemas as catalog_schemas
from apps.catalog.safety import invalidate_changed_safety
from apps.identity.permissions import (
    IsAdminOrSuperAdminUser,
    IsPartnerUser,
    record_security_audit,
)
from apps.partner import schemas as partner_schemas
from apps.partner.models import (
    Partner,
    PartnerSettlement,
    PartnerVerificationStatus,
    SettlementStatus,
)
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


def _require_verified_partner(partner: Partner) -> None:
    if partner.verification_status != PartnerVerificationStatus.VERIFIED:
        raise DomainError(
            detail="Hồ sơ đối tác chưa được xác minh hoặc đang bị tạm ngừng.",
            code="PARTNER_NOT_VERIFIED",
            status_code=status.HTTP_403_FORBIDDEN,
        )


def _require_admin_mfa(request: Request) -> None:
    if request.session.get("mfa_verified") is not True:
        raise DomainError(detail="Yêu cầu xác thực MFA.", code="MFA_REQUIRED", status_code=403)


def _serialize_departure(dep) -> dict:
    return {
        "id": str(dep.id),
        "tourId": str(dep.tour_id),
        "tourTitle": dep.tour.title,
        "startDate": dep.start_date.isoformat(),
        "endDate": dep.end_date.isoformat(),
        "maxCapacity": dep.max_capacity,
        "confirmedSeats": dep.confirmed_seats,
        "activeHoldSeats": dep.active_hold_seats,
        "remainingSeats": dep.remaining_seats,
        "priceModifierVnd": dep.price_modifier_vnd,
        "status": dep.status,
    }


def _serialize_review(review) -> dict:
    author_name = ""
    if hasattr(review.user, "profile") and review.user.profile:
        author_name = review.user.profile.full_name
    return {
        "id": str(review.id),
        "tourId": str(review.tour_id),
        "tourTitle": review.tour.title,
        "authorName": author_name or review.user.email,
        "rating": review.rating,
        "comment": review.comment,
        "partnerReply": review.provider_reply,
        "status": review.status,
        "createdAt": review.created_at.isoformat(),
    }


def _partner_ledger_totals(partner: Partner, start_date=None, end_date=None) -> tuple[int, int, int, int]:
    from apps.payment.models import PaymentTransaction, Refund

    tx_qs = PaymentTransaction.objects.filter(
        payment__booking__departure__tour__partner=partner,
        outcome="CONFIRMED",
        event_type="PAYMENT_SUCCEEDED",
        currency="VND",
    )
    rf_qs = Refund.objects.filter(
        booking__departure__tour__partner=partner,
        status="COMPLETED",
    ).exclude(provider_refund_ref="")

    if start_date and end_date:
        start_dt = timezone.make_aware(datetime.combine(start_date, time.min))
        end_dt = timezone.make_aware(datetime.combine(end_date + timedelta(days=1), time.min))
        tx_qs = tx_qs.filter(created_at__gte=start_dt, created_at__lt=end_dt)
        rf_qs = rf_qs.filter(updated_at__gte=start_dt, updated_at__lt=end_dt)

    gross = int(tx_qs.aggregate(total=Sum("amount_vnd"))["total"] or 0)
    refunded = int(rf_qs.aggregate(total=Sum("amount_vnd"))["total"] or 0)
    net_base = max(0, gross - refunded)
    commission = (net_base * partner.commission_rate_bps) // 10000
    net_payable = max(0, net_base - commission)
    return gross, refunded, commission, net_payable


class PartnerProfileView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: partner_schemas.PartnerEnvelope})
    def get(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})

    @extend_schema(request=PartnerSerializer, responses={200: partner_schemas.PartnerEnvelope})
    def patch(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        sensitive_changed = False
        if "company_name" in request.data or "companyName" in request.data:
            new_name = (request.data.get("company_name") or request.data.get("companyName") or "").strip()
            if new_name and new_name != partner.company_name:
                partner.company_name = new_name
                sensitive_changed = True
        if "tax_code" in request.data or "taxCode" in request.data:
            new_tax = (request.data.get("tax_code") or request.data.get("taxCode") or "").strip()
            if new_tax and new_tax != partner.tax_code:
                partner.tax_code = new_tax
                sensitive_changed = True
        if "legal_registration_number" in request.data or "travelLicenseNo" in request.data:
            new_lic = (
                request.data.get("legal_registration_number") or request.data.get("travelLicenseNo") or ""
            ).strip()
            if new_lic != partner.legal_registration_number:
                partner.legal_registration_number = new_lic
                sensitive_changed = True
        if sensitive_changed and partner.verification_status == PartnerVerificationStatus.VERIFIED:
            partner.verification_status = PartnerVerificationStatus.PENDING
        partner.save()
        if sensitive_changed:
            record_security_audit(
                request,
                action="PARTNER_PROFILE_SENSITIVE_UPDATED",
                target_type="Partner",
                target_id=str(partner.id),
                metadata={"verification_status": partner.verification_status},
            )
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})


class PartnerDashboardSummaryView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: partner_schemas.PartnerDashboardSummary})
    def get(self, request: Request) -> Response:
        from apps.booking.models import Booking
        from apps.catalog.models import Tour, TourStatus

        partner = get_actor_partner(request)
        gross, refunded, commission, net_payable = _partner_ledger_totals(partner)
        tours = Tour.objects.filter(partner=partner)
        bookings = Booking.objects.filter(departure__tour__partner=partner)
        pending_settlements = PartnerSettlement.objects.filter(
            partner=partner,
            status__in=[SettlementStatus.DRAFT, SettlementStatus.PENDING_APPROVAL, SettlementStatus.APPROVED],
        ).count()
        return Response(
            {
                "verificationStatus": partner.verification_status,
                "commissionRateBps": partner.commission_rate_bps,
                "tourCount": tours.count(),
                "publishedTourCount": tours.filter(status=TourStatus.PUBLISHED).count(),
                "bookingCount": bookings.count(),
                "grossReceivedVnd": gross,
                "refundedVnd": refunded,
                "commissionAmountVnd": commission,
                "netPayableVnd": net_payable,
                "pendingSettlementCount": pending_settlements,
            }
        )


class PartnerTourListView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(operation_id="partner_tours_list", responses={200: catalog_schemas.AdminTours})
    def get(self, request: Request) -> Response:
        from apps.catalog.models import Tour
        from apps.catalog.serializers import TourListSerializer

        partner = get_actor_partner(request)
        tours = Tour.objects.filter(partner=partner).select_related("destination", "partner", "safety_requirement")
        data = TourListSerializer(tours, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})

    @extend_schema(request=partner_schemas.PartnerTourCreateRequest, responses={201: catalog_schemas.TourEnvelope})
    def post(self, request: Request) -> Response:
        from apps.catalog.models import Destination, SafetyRequirement, Tour, TourStatus
        from apps.catalog.serializers import TourDetailSerializer

        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        ser = partner_schemas.PartnerTourCreateRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        dest = Destination.objects.filter(id=d["destinationId"]).first()
        if not dest:
            raise DomainError(detail="Không tìm thấy điểm đến.", code="RESOURCE_NOT_FOUND", status_code=404)
        base_slug = slugify(d["title"]) or "tour"
        slug = base_slug
        if Tour.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{str(partner.id)[:4]}-{Tour.objects.count() + 1}"
        with transaction.atomic():
            tour = Tour.objects.create(
                partner=partner,
                destination=dest,
                title=d["title"],
                slug=slug,
                summary=d.get("summary") or d["title"],
                description=d.get("description") or d.get("summary") or d["title"],
                duration_days=d["durationDays"],
                duration_nights=d["durationNights"],
                base_price_vnd=d["basePriceVnd"],
                fitness_level=d["fitnessLevel"],
                min_age=d["minAge"],
                max_age=d["maxAge"],
                max_group_size=d["maxGroupSize"],
                departure_city=d.get("departureCity", ""),
                pickup_point=d.get("pickupPoint", "Trung tâm thành phố"),
                dropoff_point=d.get("dropoffPoint", "Trung tâm thành phố"),
                status=TourStatus.DRAFT,
            )
            SafetyRequirement.objects.create(tour=tour, verified_organizer=False)
            record_security_audit(
                request,
                action="PARTNER_TOUR_CREATED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"partner_id": str(partner.id), "status": tour.status},
            )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data}, status=status.HTTP_201_CREATED)


class PartnerTourDetailView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(operation_id="partner_tours_detail", responses={200: catalog_schemas.TourEnvelope})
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

    @extend_schema(request=partner_schemas.PartnerTourCreateRequest, responses={200: catalog_schemas.TourEnvelope})
    def patch(self, request: Request, tour_id: str) -> Response:
        from apps.catalog.models import Tour, TourStatus
        from apps.catalog.serializers import TourDetailSerializer

        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        with transaction.atomic():
            tour = Tour.objects.select_for_update().filter(id=tour_id).first()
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
                tour.title = str(request.data["title"]).strip()
            if "summary" in request.data:
                tour.summary = str(request.data["summary"]).strip()
            if "description" in request.data:
                tour.description = str(request.data["description"]).strip()
            if "base_price_vnd" in request.data or "basePriceVnd" in request.data:
                raw_price = request.data.get("base_price_vnd") if "base_price_vnd" in request.data else request.data.get("basePriceVnd")
                tour.base_price_vnd = int(raw_price)
            if "minAge" in request.data or "min_age" in request.data:
                tour.min_age = int(request.data.get("minAge") if "minAge" in request.data else request.data.get("min_age"))
            if "maxAge" in request.data or "max_age" in request.data:
                tour.max_age = int(request.data.get("maxAge") if "maxAge" in request.data else request.data.get("max_age"))
            if "fitnessLevel" in request.data or "fitness_level" in request.data:
                tour.fitness_level = request.data.get("fitnessLevel") or request.data.get("fitness_level")

            requested_status = request.data.get("status")
            if requested_status == TourStatus.PUBLISHED:
                raise DomainError(
                    detail="Đối tác không thể tự xuất bản tour; vui lòng gửi kiểm duyệt.",
                    code="MODERATION_REQUIRED",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            if requested_status == TourStatus.PENDING_REVIEW or tour.status == TourStatus.PUBLISHED:
                tour.status = TourStatus.PENDING_REVIEW
                invalidate_changed_safety(tour, actor=request.user)
            tour.save(actor=request.user)
            record_security_audit(
                request,
                action="PARTNER_TOUR_UPDATED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"partner_id": str(partner.id), "status": tour.status},
            )
        data = TourDetailSerializer(tour).data
        return Response({"data": data, **data})


class PartnerTourDepartureListCreateView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: partner_schemas.PartnerDepartureList})
    def get(self, request: Request, tour_id: str) -> Response:
        from apps.catalog.models import Tour
        from apps.inventory.models import TourDeparture

        partner = get_actor_partner(request)
        tour = Tour.objects.filter(id=tour_id).first()
        if not tour:
            raise DomainError(detail="Không tìm thấy tour.", code="RESOURCE_NOT_FOUND", status_code=404)
        if tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_DEPARTURE_ACCESS_BLOCKED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(tour.partner_id)},
            )
            raise DomainError(detail="Bạn không có quyền truy cập lịch của đối tác khác.", code="TENANT_ACCESS_DENIED", status_code=403)
        deps = TourDeparture.objects.filter(tour=tour).select_related("tour").order_by("start_date")
        data = [_serialize_departure(dep) for dep in deps]
        return Response({"data": data, "results": data, "count": len(data)})

    @extend_schema(request=partner_schemas.PartnerDepartureCreateRequest, responses={201: partner_schemas.PartnerDepartureEnvelope})
    def post(self, request: Request, tour_id: str) -> Response:
        from apps.catalog.models import Tour
        from apps.inventory.models import TourDeparture

        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        tour = Tour.objects.filter(id=tour_id).first()
        if not tour:
            raise DomainError(detail="Không tìm thấy tour.", code="RESOURCE_NOT_FOUND", status_code=404)
        if tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_DEPARTURE_CREATE_BLOCKED",
                target_type="Tour",
                target_id=str(tour.id),
                metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(tour.partner_id)},
            )
            raise DomainError(detail="Bạn không có quyền tạo lịch cho tour của đối tác khác.", code="TENANT_ACCESS_DENIED", status_code=403)
        ser = partner_schemas.PartnerDepartureCreateRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d["endDate"] < d["startDate"]:
            raise DomainError(detail="Ngày kết thúc phải sau hoặc bằng ngày bắt đầu.", code="VALIDATION_ERROR", status_code=400)
        dep = TourDeparture.objects.create(
            tour=tour,
            start_date=d["startDate"],
            end_date=d["endDate"],
            max_capacity=d["maxCapacity"],
            price_modifier_vnd=d.get("priceModifierVnd", 0),
        )
        data = _serialize_departure(dep)
        return Response({"data": data, **data}, status=status.HTTP_201_CREATED)


class PartnerDepartureUpdateView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(request=partner_schemas.PartnerDepartureUpdateRequest, responses={200: partner_schemas.PartnerDepartureEnvelope})
    def patch(self, request: Request, departure_id: str) -> Response:
        from apps.inventory.models import TourDeparture

        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        with transaction.atomic():
            dep = TourDeparture.objects.select_for_update().select_related("tour").filter(id=departure_id).first()
            if not dep:
                raise DomainError(detail="Không tìm thấy lịch khởi hành.", code="RESOURCE_NOT_FOUND", status_code=404)
            if dep.tour.partner_id != partner.id:
                record_security_audit(
                    request,
                    action="CROSS_TENANT_DEPARTURE_EDIT_BLOCKED",
                    target_type="TourDeparture",
                    target_id=str(dep.id),
                    metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(dep.tour.partner_id)},
                )
                raise DomainError(detail="Bạn không có quyền sửa lịch của đối tác khác.", code="TENANT_ACCESS_DENIED", status_code=403)
            ser = partner_schemas.PartnerDepartureUpdateRequest(data=request.data)
            ser.is_valid(raise_exception=True)
            d = ser.validated_data
            if "maxCapacity" in d:
                new_cap = int(d["maxCapacity"])
                used = dep.confirmed_seats + dep.active_hold_seats
                if new_cap < used:
                    raise DomainError(
                        detail=f"Sức chứa mới ({new_cap}) không được nhỏ hơn số chỗ đã giữ/xác nhận ({used}).",
                        code="CAPACITY_BELOW_RESERVED",
                        status_code=422,
                    )
                dep.max_capacity = new_cap
            if "priceModifierVnd" in d:
                dep.price_modifier_vnd = int(d["priceModifierVnd"])
            if "status" in d:
                dep.status = d["status"]
            dep.save()
        data = _serialize_departure(dep)
        return Response({"data": data, **data})


class PartnerBookingListView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(operation_id="partner_bookings_list", responses={200: Bookings})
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

    @extend_schema(operation_id="partner_bookings_detail", responses={200: BookingEnvelope})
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


class PartnerReviewListView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: partner_schemas.PartnerReviewList})
    def get(self, request: Request) -> Response:
        from apps.content.models import Review

        partner = get_actor_partner(request)
        reviews = (
            Review.objects.filter(tour__partner=partner)
            .select_related("tour", "user", "user__profile")
            .order_by("-created_at")
        )
        data = [_serialize_review(rv) for rv in reviews]
        return Response({"data": data, "results": data, "count": len(data)})


class PartnerReviewReplyView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(request=partner_schemas.PartnerReviewReplyRequest, responses={200: partner_schemas.PartnerReviewEnvelope})
    def post(self, request: Request, review_id: str) -> Response:
        from apps.content.models import Review

        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        review = Review.objects.select_related("tour", "user", "user__profile").filter(id=review_id).first()
        if not review:
            raise DomainError(detail="Không tìm thấy đánh giá.", code="RESOURCE_NOT_FOUND", status_code=404)
        if review.tour.partner_id != partner.id:
            record_security_audit(
                request,
                action="CROSS_TENANT_REVIEW_REPLY_BLOCKED",
                target_type="Review",
                target_id=str(review.id),
                metadata={"actor_partner_id": str(partner.id), "owner_partner_id": str(review.tour.partner_id)},
            )
            raise DomainError(detail="Bạn không có quyền phản hồi đánh giá của đối tác khác.", code="TENANT_ACCESS_DENIED", status_code=403)
        ser = partner_schemas.PartnerReviewReplyRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        review.provider_reply = ser.validated_data["replyText"].strip()
        review.replied_by = request.user
        review.save(update_fields=["provider_reply", "replied_by"])
        data = _serialize_review(review)
        return Response({"data": data, **data})


class PartnerSettlementListCreateView(APIView):
    permission_classes = [IsPartnerUser]

    @extend_schema(responses={200: partner_schemas.PartnerSettlementList})
    def get(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        qs = PartnerSettlement.objects.filter(partner=partner)
        data = PartnerSettlementSerializer(qs, many=True).data
        return Response({"data": data, "results": data, "count": len(data)})

    @extend_schema(request=partner_schemas.PartnerSettlementRequest, responses={201: partner_schemas.PartnerSettlementEnvelope})
    def post(self, request: Request) -> Response:
        partner = get_actor_partner(request)
        _require_verified_partner(partner)
        ser = partner_schemas.PartnerSettlementRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        start_d = ser.validated_data["periodStart"]
        end_d = ser.validated_data["periodEnd"]
        if end_d < start_d:
            raise DomainError(detail="Ngày kết thúc kỳ phải sau hoặc bằng ngày bắt đầu.", code="VALIDATION_ERROR", status_code=400)
        with transaction.atomic():
            Partner.objects.select_for_update().get(pk=partner.pk)
            overlapping = PartnerSettlement.objects.filter(
                partner=partner,
                period_start__lte=end_d,
                period_end__gte=start_d,
            ).exclude(status=SettlementStatus.DRAFT)
            if overlapping.exists():
                raise DomainError(
                    detail="Kỳ đối soát giao nhau với một yêu cầu đối soát đã gửi trước đó.",
                    code="SETTLEMENT_PERIOD_OVERLAP",
                    status_code=409,
                )
            gross, refunded, commission, net_payable = _partner_ledger_totals(partner, start_d, end_d)
            settlement = PartnerSettlement.objects.create(
                partner=partner,
                period_start=start_d,
                period_end=end_d,
                gross_amount_vnd=gross,
                refund_amount_vnd=refunded,
                commission_amount_vnd=commission,
                net_amount_vnd=net_payable,
                status=SettlementStatus.PENDING_APPROVAL,
            )
            record_security_audit(
                request,
                action="PARTNER_SETTLEMENT_REQUESTED",
                target_type="PartnerSettlement",
                target_id=str(settlement.id),
                metadata={"gross": gross, "refunded": refunded, "commission": commission, "net": net_payable},
            )
        data = PartnerSettlementSerializer(settlement).data
        return Response({"data": data, **data}, status=status.HTTP_201_CREATED)


class AdminPartnerListView(generics.ListAPIView):
    permission_classes = [IsAdminOrSuperAdminUser]
    serializer_class = PartnerSerializer
    queryset = Partner.objects.all()


class AdminPartnerVerifyView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(request=partner_schemas.AdminPartnerVerifyRequest, responses={200: partner_schemas.PartnerEnvelope})
    def patch(self, request: Request, partner_id: str) -> Response:
        _require_admin_mfa(request)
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
        reason = str(request.data.get("reason") or "").strip()
        partner.verification_status = new_status
        partner.save(update_fields=["verification_status", "updated_at"])
        record_security_audit(
            request,
            action="PARTNER_VERIFICATION_UPDATED",
            target_type="Partner",
            target_id=str(partner.id),
            metadata={"verification_status": new_status, "reason": reason},
        )
        data = PartnerSerializer(partner).data
        return Response({"data": data, **data})


class AdminPartnerSettlementListView(generics.ListAPIView):
    permission_classes = [IsAdminOrSuperAdminUser]
    serializer_class = PartnerSettlementSerializer
    queryset = PartnerSettlement.objects.select_related("partner").all()


class AdminPartnerSettlementActionView(APIView):
    permission_classes = [IsAdminOrSuperAdminUser]

    @extend_schema(request=partner_schemas.AdminSettlementActionRequest, responses={200: partner_schemas.PartnerSettlementEnvelope})
    def patch(self, request: Request, settlement_id: str) -> Response:
        _require_admin_mfa(request)
        ser = partner_schemas.AdminSettlementActionRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        action = ser.validated_data["action"]
        note = ser.validated_data.get("note", "")
        with transaction.atomic():
            settlement = PartnerSettlement.objects.select_for_update().filter(id=settlement_id).first()
            if not settlement:
                raise DomainError(detail="Không tìm thấy kỳ đối soát.", code="RESOURCE_NOT_FOUND", status_code=404)
            allowed = {
                "APPROVE": (SettlementStatus.PENDING_APPROVAL, SettlementStatus.APPROVED),
                "MARK_PAID": (SettlementStatus.APPROVED, SettlementStatus.PAID),
                "REJECT": (SettlementStatus.PENDING_APPROVAL, SettlementStatus.DRAFT),
            }
            expected_from, target_to = allowed[action]
            if settlement.status != expected_from:
                raise DomainError(
                    detail=f"Không thể thực hiện {action} khi kỳ đối soát đang ở trạng thái {settlement.status}.",
                    code="INVALID_SETTLEMENT_TRANSITION",
                    status_code=409,
                )
            settlement.status = target_to
            settlement.save(update_fields=["status", "updated_at"])
            record_security_audit(
                request,
                action=f"PARTNER_SETTLEMENT_{action}",
                target_type="PartnerSettlement",
                target_id=str(settlement.id),
                metadata={"from": expected_from, "to": target_to, "note": note},
            )
        data = PartnerSettlementSerializer(settlement).data
        return Response({"data": data, **data})
