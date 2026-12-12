from apps.payment import schemas as api_schemas
from config.schema_parameters import IDEMPOTENCY, PAYMENT_SIGNATURE, VNPAY_PARAMETERS
import json
import uuid

from django.conf import settings
from django.http import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.identity.permissions import IsAuthenticatedUser, IsStaffOrAdminUser
from apps.payment.models import Payment
from apps.payment.services import (
    cancel_booking_by_customer,
    cancel_departure_for_weather_or_operator,
    create_or_approve_refund,
    execute_refund,
    initiate_sandbox_payment,
    process_payment_webhook,
    reconcile_exception_booking,
    reconcile_payment_with_provider,
    sign_sandbox_webhook_payload,
)
from config.exceptions import DomainError


class InitiatePaymentRequestSerializer(serializers.Serializer):
    bookingId = serializers.UUIDField()
    payDeposit = serializers.BooleanField(required=False, default=False)


class SandboxSimulateWebhookSerializer(serializers.Serializer):
    paymentCode = serializers.CharField(max_length=64)
    outcome = serializers.ChoiceField(choices=["SUCCEEDED", "FAILED", "MISMATCH"], default="SUCCEEDED")
    eventId = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")


class CancelBookingRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RefundRequestSerializer(serializers.Serializer):
    amountVnd = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    approveImmediately = serializers.BooleanField(required=False, default=True)


class WeatherCancelDepartureSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="Hủy do cảnh báo thời tiết / an toàn.")


def serialize_payment(p: Payment) -> dict:
    return {
        "id": str(p.id),
        "bookingId": str(p.booking_id),
        "provider": p.provider,
        "paymentCode": p.payment_code,
        "amountDueVnd": p.amount_due_vnd,
        "amountPaidVnd": p.amount_paid_vnd,
        "currency": p.currency,
        "isDeposit": p.is_deposit,
        "status": p.status,
        "checkoutUrl": p.checkout_url,
        "createdAt": p.created_at.isoformat(),
    }


class PaymentInitiateView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=InitiatePaymentRequestSerializer, parameters=[IDEMPOTENCY], responses={201: api_schemas.PaymentEnvelope})
    def post(self, request: Request) -> Response:
        ser = InitiatePaymentRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        idem_key = request.headers.get("Idempotency-Key") or request.headers.get("X-Idempotency-Key") or ""
        payment = initiate_sandbox_payment(
            user=request.user,
            booking_id=str(d["bookingId"]),
            pay_deposit=bool(d["payDeposit"]),
            idempotency_key=idem_key,
            ip_address=request.META.get("REMOTE_ADDR", "127.0.0.1"),
        )
        payload = serialize_payment(payment)
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_exempt, name="dispatch")
class SandboxPaymentWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=api_schemas.WebhookInput, parameters=[PAYMENT_SIGNATURE], responses=api_schemas.WebhookEnvelope)
    def post(self, request: Request) -> Response:
        sig = (
            request.headers.get("X-Payment-Signature")
            or request.headers.get("X-Webhook-Signature")
            or request.META.get("HTTP_X_PAYMENT_SIGNATURE", "")
        )
        result = process_payment_webhook(raw_body=request.body, signature=sig)
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class SandboxSimulateWebhookView(APIView):
    """Sandbox-only endpoint for local/test UI to trigger a real HMAC-signed webhook callback."""

    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=SandboxSimulateWebhookSerializer, responses=api_schemas.WebhookEnvelope)
    def post(self, request: Request) -> Response:
        if not settings.PAYMENT_SANDBOX_ENABLED:
            raise DomainError(
                detail="Mô phỏng sandbox bị vô hiệu hóa trên môi trường production.",
                code="SANDBOX_DISABLED_IN_PRODUCTION",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        ser = SandboxSimulateWebhookSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        payment = Payment.objects.select_related("booking").filter(payment_code=d["paymentCode"]).first()
        if not payment or payment.booking.user_id != request.user.id or payment.provider != 'INTERNAL_TEST':
            raise DomainError(detail="Không tìm thấy giao dịch thanh toán.", code="PAYMENT_NOT_FOUND", status_code=404)

        outcome = d["outcome"]
        amount = payment.amount_due_vnd if outcome != "MISMATCH" else max(1, payment.amount_due_vnd - 50000)
        event_type = "PAYMENT_FAILED" if outcome == "FAILED" else "PAYMENT_SUCCEEDED"
        raw_payload = {
            "event_id": d["eventId"] or f"evt_sim_{uuid.uuid4().hex[:12]}",
            "payment_code": payment.payment_code,
            "booking_code": payment.booking.booking_code,
            "merchant_id": getattr(settings, "PAYMENT_MERCHANT_ID", "HEALING_TOURISM_VN"),
            "currency": "VND",
            "amount_vnd": amount,
            "event_type": event_type,
            "provider_txn_ref": f"internal-{payment.payment_code}",
        }
        raw_bytes = json.dumps(raw_payload).encode("utf-8")
        sig = sign_sandbox_webhook_payload(raw_bytes)
        result = process_payment_webhook(raw_body=raw_bytes, signature=sig)
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=CancelBookingRequestSerializer, responses=api_schemas.CancellationEnvelope)
    def post(self, request: Request, booking_id: str) -> Response:
        ser = CancelBookingRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = cancel_booking_by_customer(
            user=request.user,
            booking_id=booking_id,
            reason=ser.validated_data.get("reason", ""),
        )
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class BookingRefundCreateView(APIView):
    permission_classes = [IsStaffOrAdminUser]

    @extend_schema(request=RefundRequestSerializer, parameters=[IDEMPOTENCY], responses={201: api_schemas.RefundEnvelope})
    def post(self, request: Request, booking_id: str) -> Response:
        if request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)
        ser = RefundRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        rf = create_or_approve_refund(
            actor=request.user,
            booking_id=booking_id,
            amount_vnd=int(d["amountVnd"]),
            reason=d.get("reason", ""),
            approve_immediately=bool(d.get("approveImmediately", True)),
            idempotency_key=request.headers.get("Idempotency-Key", ""),
        )
        payload = {
            "id": str(rf.id),
            "bookingId": str(rf.booking_id),
            "amountVnd": rf.amount_vnd,
            "status": rf.status,
            "providerRefundRef": rf.provider_refund_ref,
            "reason": rf.reason,
        }
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


class DepartureWeatherCancelView(APIView):
    permission_classes = [IsStaffOrAdminUser]

    @extend_schema(request=WeatherCancelDepartureSerializer, responses=api_schemas.WeatherEnvelope)
    def post(self, request: Request, departure_id: str) -> Response:
        if request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)
        ser = WeatherCancelDepartureSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = cancel_departure_for_weather_or_operator(
            actor=request.user,
            departure_id=departure_id,
            reason=ser.validated_data.get("reason", ""),
        )
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class VNPayIPNView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(parameters=VNPAY_PARAMETERS, responses=api_schemas.IPN)
    def get(self, request):
        from apps.payment.vnpay import handle_ipn
        try:
            if any(len(request.query_params.getlist(k)) != 1 for k in request.query_params):
                return Response({'RspCode': '97', 'Message': 'Ambiguous parameters'})
            result = handle_ipn(request.query_params.dict())
            code = '02' if result['duplicate'] else '00'
            return Response({'RspCode': code, 'Message': 'Recorded'})
        except DomainError as exc:
            code = {'INVALID_WEBHOOK_SIGNATURE': '97', 'PAYMENT_NOT_FOUND': '01', 'INVALID_WEBHOOK_PAYLOAD': '04'}.get(exc.error_code, '99')
            return Response({'RspCode': code, 'Message': 'Unable to accept callback'})


class VNPayReturnView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(parameters=VNPAY_PARAMETERS, responses={302: None})
    def get(self, request):
        from apps.payment.vnpay import verify
        if any(len(request.query_params.getlist(k)) != 1 for k in request.query_params):
            raise DomainError(detail='Phản hồi không hợp lệ.', code='INVALID_WEBHOOK_PAYLOAD', status_code=400)
        params = verify(request.query_params.dict())
        payment = Payment.objects.filter(payment_code=params['vnp_TxnRef'], provider='VNPAY_SANDBOX').first()
        if not payment:
            raise DomainError(detail='Không tìm thấy giao dịch.', code='PAYMENT_NOT_FOUND', status_code=404)
        # Return is navigation only. IPN owns all ledger mutations.
        return HttpResponseRedirect(f'/payment/{payment.booking_id}?returned=1')


class RefundExecuteSerializer(serializers.Serializer):
    providerRefundRef = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")


class ReconcileBookingSerializer(serializers.Serializer):
    resolution = serializers.ChoiceField(choices=["FORCE_CONFIRM", "CREATE_REFUND"])
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RescheduleBookingSerializer(serializers.Serializer):
    newDepartureId = serializers.UUIDField()
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RefundExecuteView(APIView):
    permission_classes = [IsStaffOrAdminUser]

    @extend_schema(request=RefundExecuteSerializer, responses=api_schemas.RefundEnvelope)
    def post(self, request: Request, refund_id: str) -> Response:
        if request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)
        ser = RefundExecuteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        rf = execute_refund(
            actor=request.user,
            refund_id=refund_id,
            provider_refund_ref=ser.validated_data.get("providerRefundRef", ""),
            ip_address=request.META.get("REMOTE_ADDR", "127.0.0.1"),
        )
        payload = {
            "id": str(rf.id),
            "bookingId": str(rf.booking_id),
            "amountVnd": rf.amount_vnd,
            "status": rf.status,
            "providerRefundRef": rf.provider_refund_ref,
            "reason": rf.reason,
        }
        return Response({"data": payload, **payload}, status=status.HTTP_200_OK)


class BookingReconcileView(APIView):
    permission_classes = [IsStaffOrAdminUser]

    @extend_schema(request=ReconcileBookingSerializer, responses=api_schemas.ReconcileEnvelope)
    def post(self, request: Request, booking_id: str) -> Response:
        if request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)
        ser = ReconcileBookingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = reconcile_exception_booking(
            actor=request.user,
            booking_id=booking_id,
            resolution=ser.validated_data["resolution"],
            reason=ser.validated_data.get("reason", ""),
        )
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class PaymentProviderReconcileView(APIView):
    """Admin-only VNPay querydr reconciliation; no browser return trust."""

    permission_classes = [IsStaffOrAdminUser]

    @extend_schema(request=None, responses=api_schemas.ReconcilePaymentEnvelope)
    def post(self, request: Request, payment_id: str) -> Response:
        if request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)
        result = reconcile_payment_with_provider(
            actor=request.user,
            payment_id=payment_id,
            ip_address=request.META.get('REMOTE_ADDR', '127.0.0.1'),
        )
        return Response({'data': result, **result}, status=status.HTTP_200_OK)


class BookingRescheduleView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=RescheduleBookingSerializer, responses=api_schemas.RescheduleEnvelope)
    def post(self, request: Request, booking_id: str) -> Response:
        from apps.booking.operations import reschedule_booking

        if request.user.role in ('STAFF', 'ADMIN', 'SUPER_ADMIN') and request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Yêu cầu xác thực MFA.', code='MFA_REQUIRED', status_code=403)

        ser = RescheduleBookingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = reschedule_booking(
            actor=request.user,
            booking_id=booking_id,
            new_departure_id=str(ser.validated_data["newDepartureId"]),
            reason=ser.validated_data.get("reason", ""),
        )
        return Response({"data": result, **result}, status=status.HTTP_200_OK)
