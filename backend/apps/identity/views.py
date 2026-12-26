from uuid import uuid4
from apps.identity import schemas as api_schemas
from config.schema_helpers import StatusResponse
from django.contrib.auth import login, logout
from django.db import transaction
from config.exceptions import DomainError
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.identity.mfa import build_otpauth_uri, generate_totp_secret, verify_totp_code
from apps.identity.models import AuditLog, Profile, User, UserRole
from apps.identity.permissions import (
    IsAdminOrSuperAdminUser,
    IsAuthenticatedUser,
    IsStaffOrAdminUser,
)
from apps.identity.serializers import (
    AuditLogSerializer,
    DeleteAccountRequestSerializer,
    LoginRequestSerializer,
    MfaVerifyRequestSerializer,
    ProfilePatchSerializer,
    RegisterRequestSerializer,
    UserMeSerializer,
)
from apps.identity.services import (
    authenticate_user,
    register_customer,
    request_account_deletion,
)
from config.middleware import get_correlation_id


class CsrfTokenView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(summary='Issue CSRF token for SPA session authentication', responses=api_schemas.Csrf)
    def get(self, request: Request) -> Response:
        token = get_token(request)
        return Response({"csrfToken": token, "csrf_token": token})


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    @extend_schema(request=RegisterRequestSerializer, responses={201: api_schemas.UserEnvelope})
    def post(self, request: Request) -> Response:
        serializer = RegisterRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        full_name = data.get("full_name") or data.get("fullName") or data["email"].split("@")[0]
        marketing_consent = bool(data.get("marketing_consent") or data.get("marketingConsentAccepted", False))
        user = register_customer(
            email=data["email"],
            password=data["password"],
            full_name=full_name,
            phone=data.get("phone", ""),
            marketing_consent=marketing_consent,
            correlation_id=getattr(request, "correlation_id", None),
        )
        login(request, user)
        request.session["mfa_verified"] = False
        payload = UserMeSerializer(user).data
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    @extend_schema(request=LoginRequestSerializer, responses=api_schemas.LoginEnvelope)
    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        login(request, user)
        request.session["mfa_verified"] = False
        AuditLog.objects.create(
            actor=user,
            action="USER_LOGIN",
            target_type="User",
            target_id=str(user.id),
            correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
            ip_address=request.META.get("REMOTE_ADDR", "") or "",
            metadata_jsonb={"role": user.role, "mfa_verified": False},
        )
        payload = UserMeSerializer(user).data
        return Response({"data": payload, "mfa_verified": False, **payload}, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(summary='Revoke session and clear cookies', request=None, responses=StatusResponse)
    def post(self, request: Request) -> Response:
        if request.user and request.user.is_authenticated:
            AuditLog.objects.create(
                actor=request.user,
                action="USER_LOGOUT",
                target_type="User",
                target_id=str(request.user.id),
                correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
            )
        logout(request)
        return Response({"status": "LOGGED_OUT"}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses=api_schemas.UserEnvelope)
    def get(self, request: Request) -> Response:
        payload = UserMeSerializer(request.user).data
        return Response({"data": payload, **payload})

    @extend_schema(request=ProfilePatchSerializer, responses=api_schemas.UserEnvelope)
    @transaction.atomic
    def patch(self, request: Request) -> Response:
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if not user.is_active or user.is_deleted:
            raise DomainError(detail='Tài khoản không còn hoạt động.', code='ACCOUNT_INACTIVE', status_code=403)
        serializer = ProfilePatchSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        profile, _ = Profile.objects.get_or_create(
            user=request.user,
            defaults={"full_name": request.user.email.split("@")[0]},
        )
        if "full_name" in data or "fullName" in data:
            profile.full_name = data.get("full_name") or data.get("fullName") or profile.full_name
        if "phone" in data:
            profile.phone = data["phone"]
        if "publishAvatar" in data:
            from apps.identity.models import ProfileAvatar
            prefix = f"/api/v1/auth/avatars/{user.pk}/"
            if data["publishAvatar"]:
                if not ProfileAvatar.objects.filter(user=user).exists():
                    raise DomainError(detail="Hãy tải ảnh đại diện trước.", code="NO_AVATAR", status_code=400)
                if not profile.avatar_url.startswith(prefix):
                    profile.avatar_url = f"{prefix}{uuid4()}/"
            elif profile.avatar_url.startswith(prefix):
                profile.avatar_url = ""
        elif "avatar_url" in data:
            profile.avatar_url = data["avatar_url"]
        if "birth_date" in data or "birthDate" in data:
            profile.birth_date = data.get("birth_date") or data.get("birthDate")
        if "emergency_contact_name" in data:
            profile.emergency_contact_name = data["emergency_contact_name"]
        if "emergency_contact_phone" in data:
            profile.emergency_contact_phone = data["emergency_contact_phone"]
        if "marketing_consent" in data or "marketingConsentAccepted" in data:
            consent_val = data.get("marketing_consent")
            if consent_val is None:
                consent_val = data.get("marketingConsentAccepted")
            profile.marketing_consent = bool(consent_val)
            profile.marketing_consent_updated_at = timezone.now()
        profile.save()
        request.user.refresh_from_db()
        payload = UserMeSerializer(request.user).data
        return Response({"data": payload, **payload})


class DeleteAccountRequestView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(request=DeleteAccountRequestSerializer, responses=api_schemas.DeletionEnvelope)
    def post(self, request: Request) -> Response:
        serializer = DeleteAccountRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = request_account_deletion(
            user=request.user,
            current_password=serializer.validated_data['currentPassword'],
            reason=serializer.validated_data.get("reason", ""),
            correlation_id=getattr(request, "correlation_id", None),
        )
        logout(request)
        return Response({"data": result, **result}, status=status.HTTP_200_OK)


class PrivacyExportView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(summary='Export personal data and booking history for account owner', responses=api_schemas.ExportEnvelope)
    def get(self, request: Request) -> Response:
        from apps.booking.models import Booking
        from apps.content.models import Review
        from apps.support.models import SupportTicket

        user = request.user
        bookings = list(
            Booking.objects.filter(user=user).values(
                "booking_code",
                "status",
                "total_amount_vnd",
                "final_amount_vnd",
                "created_at",
                "contact_name", "contact_email", "contact_phone", "price_snapshot_jsonb", "policy_snapshot_jsonb",
            )
        )
        reviews = list(Review.objects.filter(user=user).values("id", "rating", "comment", "created_at"))
        tickets = list(SupportTicket.objects.filter(user=user).values("id", "subject", "status", "created_at"))
        export_data = {
            "user": UserMeSerializer(user).data,
            "bookings": bookings,
            "reviews": reviews,
            "supportTickets": tickets,
            "exportedAt": timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        from apps.booking.models import BookingGuest
        from apps.payment.models import Refund
        from apps.identity.models import ProfileAvatar
        import base64
        export_data['guests'] = list(BookingGuest.objects.filter(booking__user=user).values('booking__booking_code', 'full_name', 'age', 'guardian_name', 'guardian_consent_confirmed', 'medical_notes'))
        export_data['refunds'] = list(Refund.objects.filter(booking__user=user).values('booking__booking_code', 'amount_vnd', 'status', 'created_at'))
        avatar = ProfileAvatar.objects.filter(user=user).first()
        export_data['avatarJpegBase64'] = base64.b64encode(bytes(avatar.data)).decode() if avatar else None
        from apps.support.models import TicketMessage
        from apps.content.models import ReviewImage, ReviewReport, NewsletterSubscription
        export_data['ticketMessages'] = list(TicketMessage.objects.filter(ticket__user=user).values('ticket_id', 'body', 'from_status', 'to_status', 'created_at'))
        export_data['reviewImages'] = [{'reviewId': str(image.review_id), 'contentType': image.content_type, 'base64': base64.b64encode(bytes(image.data)).decode()} for image in ReviewImage.objects.filter(review__user=user)]
        export_data['reviewReports'] = list(ReviewReport.objects.filter(reporter=user).values('review_id', 'reason', 'status', 'created_at'))
        export_data['newsletter'] = list(NewsletterSubscription.objects.filter(email=user.email).values('status', 'consent_at', 'confirmed_at')) if user.email_verified_at else []
        return Response({"data": export_data, **export_data})


class AdminCustomerListView(generics.ListAPIView):
    permission_classes = [IsStaffOrAdminUser]
    serializer_class = UserMeSerializer

    def get_queryset(self):
        return User.objects.select_related("profile").filter(role=UserRole.CUSTOMER, is_deleted=False)


class AdminAuditLogListView(generics.ListAPIView):
    permission_classes = [IsAdminOrSuperAdminUser]
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor").all()
        action = self.request.query_params.get("action")
        correlation_id = self.request.query_params.get("correlation_id") or self.request.query_params.get("correlationId")
        if action:
            qs = qs.filter(action=action)
        if correlation_id:
            qs = qs.filter(correlation_id=correlation_id)
        return qs


class MfaEnrollView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth_mfa'

    @extend_schema(summary='Generate TOTP secret and otpauth URI for MFA enrollment', request=None, responses=api_schemas.MfaEnrollment)
    @transaction.atomic
    def post(self, request: Request) -> Response:
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if user.mfa_secret and request.session.get('mfa_verified') is not True:
            raise DomainError(detail='Xác minh MFA hiện tại trước khi thay thiết bị.', code='MFA_REQUIRED', status_code=403)
        secret = generate_totp_secret()
        user.mfa_secret = secret
        user.mfa_enabled = False
        user.mfa_last_timestep = None
        user.save(update_fields=["mfa_secret", "mfa_enabled", "mfa_last_timestep", "updated_at"])
        request.session["mfa_verified"] = False
        AuditLog.objects.create(
            actor=user,
            action="MFA_ENROLL_INITIATED",
            target_type="User",
            target_id=str(user.id),
            correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
            ip_address=request.META.get("REMOTE_ADDR", "") or "",
        )
        return Response(
            {
                "secret": secret,
                "otpauthUri": build_otpauth_uri(user.email, secret),
                "mfaEnabled": False,
            },
            status=status.HTTP_200_OK,
        )


class MfaVerifyView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_mfa"

    @extend_schema(request=MfaVerifyRequestSerializer, summary='Verify TOTP code to complete MFA challenge', responses=api_schemas.MfaVerified)
    @transaction.atomic
    def post(self, request: Request) -> Response:
        serializer = MfaVerifyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.select_for_update().get(pk=request.user.pk)
        ok, matched_step = verify_totp_code(
            user.mfa_secret,
            serializer.validated_data["code"],
            last_timestep=user.mfa_last_timestep,
        )
        if not ok or matched_step is None:
            AuditLog.objects.create(
                actor=user,
                action="MFA_VERIFY_FAILED",
                target_type="User",
                target_id=str(user.id),
                correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
                ip_address=request.META.get("REMOTE_ADDR", "") or "",
            )
            return Response(
                {
                    "code": "INVALID_MFA_CODE",
                    "title": "Mã MFA không hợp lệ",
                    "detail": "Mã xác thực TOTP không đúng hoặc đã được sử dụng.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        user.mfa_enabled = True
        user.mfa_last_timestep = matched_step
        user.save(update_fields=["mfa_enabled", "mfa_last_timestep", "updated_at"])
        request.session["mfa_verified"] = True
        AuditLog.objects.create(
            actor=user,
            action="MFA_VERIFIED",
            target_type="User",
            target_id=str(user.id),
            correlation_id=getattr(request, "correlation_id", None) or get_correlation_id(),
            ip_address=request.META.get("REMOTE_ADDR", "") or "",
        )
        return Response({"mfaVerified": True, "mfaEnabled": True}, status=status.HTTP_200_OK)
