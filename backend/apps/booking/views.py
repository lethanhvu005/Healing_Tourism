from apps.booking import schemas as api_schemas
from config.schema_parameters import IDEMPOTENCY
from django.db import transaction
from django.conf import settings
from django.core import signing
from apps.payment.vnpay import configured as payment_configured
from apps.catalog.safety import validate_sale
from apps.booking.services import _validate_guest_eligibility
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.services import calculate_server_quote, create_atomic_booking_hold
from apps.catalog.models import TourPackage
from apps.identity.models import UserRole
from apps.identity.permissions import IsAuthenticatedUser
from apps.inventory.models import TourDeparture
from apps.inventory.services import validate_departure
from config.exceptions import DomainError


class GuestInputSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=150)
    age = serializers.IntegerField(min_value=0, max_value=120)
    guardianName = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    guardianConsentConfirmed = serializers.BooleanField(required=False, default=False)
    medicalNotes = serializers.CharField(required=False, allow_blank=True, default="", max_length=2000)


class QuoteRequestSerializer(serializers.Serializer):
    departureId = serializers.UUIDField()
    packageId = serializers.UUIDField(required=False, allow_null=True)
    guests = GuestInputSerializer(many=True)
    voucherCode = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")


class CreateHoldRequestSerializer(serializers.Serializer):
    departureId = serializers.UUIDField()
    packageId = serializers.UUIDField(required=False, allow_null=True)
    guests = GuestInputSerializer(many=True)
    contactName = serializers.CharField(max_length=150)
    contactEmail = serializers.EmailField()
    contactPhone = serializers.CharField(max_length=30)
    termsAccepted = serializers.BooleanField()
    expectedAmountVnd = serializers.IntegerField(min_value=0, required=False)
    voucherCode = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")


def _serialize_booking(booking: Booking) -> dict:
    return {
        "id": str(booking.id),
        "bookingCode": booking.booking_code,
        "status": booking.status,
        "guestCount": booking.guest_count,
        "totalAmountVnd": booking.total_amount_vnd,
        "discountAmountVnd": booking.discount_amount_vnd,
        "finalAmountVnd": booking.final_amount_vnd,
        "priceSnapshot": booking.price_snapshot_jsonb,
        "policySnapshot": booking.policy_snapshot_jsonb,
        "contactName": booking.contact_name,
        "contactEmail": booking.contact_email,
        "contactPhone": booking.contact_phone,
        "holdExpiresAt": booking.hold.expires_at.isoformat() if booking.hold else None,
        "createdAt": booking.created_at.isoformat(),
        "guests": [{"fullName": g.full_name, "age": g.age, "guardianName": g.guardian_name,
                    "guardianConsentConfirmed": g.guardian_consent_confirmed} for g in booking.guests.all()],
        "history": [{"status": h.to_status, "reason": h.reason, "createdAt": h.created_at.isoformat()} for h in booking.status_history.all()],
        "payments": [
            {
                "id": str(p.id),
                "paymentCode": p.payment_code,
                "amountDueVnd": p.amount_due_vnd,
                "amountPaidVnd": p.amount_paid_vnd,
                "isDeposit": p.is_deposit,
                "status": p.status,
                "checkoutUrl": p.checkout_url,
                "createdAt": p.created_at.isoformat(),
            }
            for p in booking.payments.all()
        ],
        "refunds": [
            {
                "id": str(r.id),
                "amountVnd": r.amount_vnd,
                "status": r.status,
                "reason": r.reason,
                "providerRefundRef": r.provider_refund_ref,
                "createdAt": r.created_at.isoformat(),
            }
            for r in booking.refunds.all()
        ],
        "paymentAvailable": booking.status == "PENDING_PAYMENT" and (payment_configured() or settings.PAYMENT_SANDBOX_ENABLED),
        "paymentSimulation": settings.PAYMENT_SANDBOX_ENABLED and not payment_configured(),
    }


def _confirmation_payload(booking: Booking, token: str, *, public=False) -> dict:
    snapshot = booking.price_snapshot_jsonb or {}
    payload = {
        "bookingCode": booking.booking_code,
        "status": booking.status,
        "tourTitle": snapshot.get("tourTitle", ""),
        "startDate": snapshot.get("startDate"),
        "endDate": snapshot.get("endDate"),
        "guestCount": booking.guest_count,
        "finalAmountVnd": booking.final_amount_vnd,
        "issuedAt": booking.updated_at.isoformat(),
        "verificationToken": token,
    }
    if not public:
        payload.update({
            "bookingId": str(booking.pk),
            "contactName": booking.contact_name,
            "contactEmail": booking.contact_email,
            "contactPhone": booking.contact_phone,
            "guests": [{"fullName": g.full_name, "age": g.age} for g in booking.guests.all()],
        })
    return payload


def _confirmation_token(booking: Booking) -> str:
    return signing.dumps(
        {"bookingId": str(booking.pk), "bookingCode": booking.booking_code, "status": booking.status},
        salt="healing-tourism-confirmation-v1",
        compress=True,
    )


class BookingQuoteView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=QuoteRequestSerializer, responses=api_schemas.QuoteEnvelope)
    @transaction.atomic
    def post(self, request: Request) -> Response:
        ser = QuoteRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        departure = TourDeparture.objects.select_for_update(of=("self",)).select_related("tour").filter(id=d["departureId"]).first()
        if not departure:
            raise DomainError(detail="Không tìm thấy lịch khởi hành.", code="RESOURCE_NOT_FOUND", status_code=404)
        departure.tour = validate_sale(departure.tour)
        _validate_guest_eligibility(departure.tour, d["guests"])
        validate_departure(departure, len(d["guests"]))
        package = None
        if d.get("packageId"):
            package = TourPackage.objects.select_for_update().filter(id=d["packageId"], tour=departure.tour, is_active=True).first()
            if not package:
                raise DomainError(detail="Gói dịch vụ không hợp lệ.", code="INVALID_PACKAGE", status_code=400)
        quote = calculate_server_quote(departure=departure, package=package, guests=d["guests"], user=request.user, voucher_code=d["voucherCode"])
        return Response({"data": quote, **quote})


class BookingHoldCreateView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=CreateHoldRequestSerializer, parameters=[IDEMPOTENCY], responses={200: api_schemas.HoldEnvelope, 201: api_schemas.HoldEnvelope})
    def post(self, request: Request) -> Response:
        ser = CreateHoldRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        idem_key = request.headers.get("Idempotency-Key") or request.headers.get("X-Idempotency-Key") or ""
        booking, replayed = create_atomic_booking_hold(
            user=request.user,
            departure_id=str(d["departureId"]),
            package_id=str(d["packageId"]) if d.get("packageId") else None,
            guests=d["guests"],
            contact_name=d["contactName"],
            contact_email=d["contactEmail"],
            contact_phone=d["contactPhone"],
            idempotency_key=idem_key,
            correlation_id=getattr(request, "correlation_id", None),
            terms_accepted=d["termsAccepted"],
            expected_amount_vnd=d.get("expectedAmountVnd"),
            voucher_code=d["voucherCode"],
        )
        payload = _serialize_booking(booking)
        payload["idempotentReplay"] = replayed
        return Response({"data": payload, **payload}, status=status.HTTP_200_OK if replayed else status.HTTP_201_CREATED)


class BookingDetailView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=api_schemas.BookingEnvelope)
    def get(self, request: Request, booking_id: str) -> Response:
        booking = Booking.objects.select_related("hold", "departure", "departure__tour").prefetch_related("guests", "status_history").filter(id=booking_id).first()
        if not booking:
            raise DomainError(detail="Không tìm thấy đơn đặt tour.", code="RESOURCE_NOT_FOUND", status_code=404)
        if booking.user_id != request.user.id and request.user.role not in (
            UserRole.STAFF,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        ):
            raise DomainError(
                detail="Bạn không có quyền xem đơn đặt tour này.",
                code="FORBIDDEN_OBJECT",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        payload = _serialize_booking(booking)
        return Response({"data": payload, **payload})


class BookingConfirmationView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=api_schemas.BookingConfirmationEnvelope)
    def get(self, request: Request, booking_id: str) -> Response:
        booking = Booking.objects.select_related("departure", "departure__tour").prefetch_related("guests").filter(id=booking_id).first()
        if not booking:
            raise DomainError(detail="Không tìm thấy đơn đặt tour.", code="RESOURCE_NOT_FOUND", status_code=404)
        if booking.user_id != request.user.id and request.user.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.SUPER_ADMIN):
            raise DomainError(detail="Bạn không có quyền xem phiếu xác nhận này.", code="FORBIDDEN_OBJECT", status_code=403)
        if booking.status not in ("CONFIRMED", "IN_PROGRESS", "COMPLETED"):
            raise DomainError(detail="Đơn chưa đủ điều kiện cấp phiếu xác nhận.", code="BOOKING_NOT_CONFIRMED", status_code=409)
        token = _confirmation_token(booking)
        payload = _confirmation_payload(booking, token)
        payload["qrPayload"] = f"{settings.PUBLIC_APP_URL.rstrip('/')}/api/v1/bookings/confirmations/{token}/"
        return Response({"data": payload, **payload})


class PublicBookingConfirmationView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=api_schemas.PublicBookingConfirmationEnvelope)
    def get(self, request: Request, token: str) -> Response:
        try:
            signed = signing.loads(token, salt="healing-tourism-confirmation-v1", max_age=60 * 60 * 24 * 30)
        except signing.BadSignature:
            raise DomainError(detail="Mã xác nhận không hợp lệ hoặc đã hết hạn.", code="INVALID_CONFIRMATION", status_code=404)
        booking = Booking.objects.filter(id=signed.get("bookingId"), booking_code=signed.get("bookingCode")).first()
        if not booking or booking.status not in ("CONFIRMED", "IN_PROGRESS", "COMPLETED"):
            raise DomainError(detail="Phiếu xác nhận không còn hợp lệ.", code="INVALID_CONFIRMATION", status_code=404)
        return Response({"data": _confirmation_payload(booking, token, public=True)})


class MyBookingsListView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=api_schemas.Bookings)
    def get(self, request: Request) -> Response:
        bookings = Booking.objects.select_related("hold", "departure", "departure__tour").prefetch_related("guests", "status_history").filter(user=request.user)
        data = [_serialize_booking(b) for b in bookings]
        return Response({"data": data, "results": data, "count": len(data)})
