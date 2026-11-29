import uuid
from typing import Any

from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.identity.models import AuditLog, Profile, User, UserRole
from config.exceptions import DomainError
from config.middleware import get_correlation_id


@transaction.atomic
def register_customer(
    *,
    email: str,
    password: str,
    full_name: str,
    phone: str = "",
    marketing_consent: bool = False,
    correlation_id: str | None = None,
) -> User:
    normalized = email.strip().lower()
    if User.objects.filter(email=normalized).exists():
        raise DomainError(
            detail="Email này đã được đăng ký tài khoản.",
            code="EMAIL_ALREADY_REGISTERED",
            status_code=status.HTTP_409_CONFLICT,
            title="Email đã tồn tại",
        )
    user = User.objects.create_user(
        email=normalized,
        password=password,
        role=UserRole.CUSTOMER,
    )
    now = timezone.now()
    Profile.objects.create(
        user=user,
        full_name=full_name.strip(),
        phone=phone.strip(),
        marketing_consent=bool(marketing_consent),
        transactional_consent=True,
        marketing_consent_updated_at=now if marketing_consent else None,
    )
    AuditLog.objects.create(
        actor=user,
        action="USER_REGISTERED",
        target_type="User",
        target_id=str(user.id),
        correlation_id=correlation_id or get_correlation_id(),
        metadata_jsonb={"role": user.role, "marketing_consent": bool(marketing_consent)},
    )
    return user


def authenticate_user(*, email: str, password: str) -> User:
    normalized = (email or "").strip().lower()
    user = authenticate(username=normalized, password=password)
    if user is None or not user.is_active or getattr(user, "is_deleted", False):
        raise DomainError(
            detail="Email hoặc mật khẩu không chính xác.",
            code="INVALID_CREDENTIALS",
            status_code=status.HTTP_401_UNAUTHORIZED,
            title="Đăng nhập thất bại",
        )
    return user


@transaction.atomic
def request_account_deletion(*, user: User, reason: str = "", correlation_id: str | None = None) -> dict[str, Any]:
    from apps.booking.models import Booking, BookingStatus
    from apps.payment.models import Refund, RefundStatus

    active_bookings = Booking.objects.filter(
        user=user,
        status__in=[
            BookingStatus.PENDING_PAYMENT,
            BookingStatus.PENDING_CONFIRMATION,
            BookingStatus.CONFIRMED,
            BookingStatus.IN_PROGRESS,
            BookingStatus.EXCEPTION_RECONCILE,
        ],
    ).exists()
    pending_refunds = Refund.objects.filter(
        booking__user=user,
        status__in=[RefundStatus.REQUESTED, RefundStatus.UNDER_REVIEW, RefundStatus.APPROVED],
    ).exists()

    if active_bookings or pending_refunds:
        raise DomainError(
            detail="Không thể xóa tài khoản khi vẫn còn đơn đặt tour đang hoạt động hoặc hoàn tiền chưa tất toán.",
            code="ACTIVE_BOOKINGS_OR_REFUNDS_EXIST",
            status_code=status.HTTP_409_CONFLICT,
            title="Còn giao dịch chưa hoàn tất",
        )

    now = timezone.now()
    anon_suffix = uuid.uuid4().hex[:10]
    user.is_deleted = True
    user.is_active = False
    user.deletion_requested_at = now
    user.email = f"deleted-{anon_suffix}@anonymized.healingtourism.local"
    user.set_unusable_password()
    user.save(update_fields=["is_deleted", "is_active", "deletion_requested_at", "email", "password", "updated_at"])

    if hasattr(user, "profile"):
        profile = user.profile
        profile.full_name = "Tài khoản đã ẩn danh"
        profile.phone = ""
        profile.avatar_url = ""
        profile.emergency_contact_name = ""
        profile.emergency_contact_phone = ""
        profile.marketing_consent = False
        profile.save()

    AuditLog.objects.create(
        actor=user,
        action="USER_ACCOUNT_ANONYMIZED",
        target_type="User",
        target_id=str(user.id),
        correlation_id=correlation_id or get_correlation_id(),
        metadata_jsonb={"reason": reason[:200]},
    )
    return {"status": "ANONYMIZED", "deletedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
