import uuid
from typing import Any

from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Q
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
def request_account_deletion(*, user: User, current_password: str, reason: str = "", correlation_id: str | None = None) -> dict[str, Any]:
    from apps.booking.models import Booking, BookingStatus
    from apps.payment.models import Refund, RefundStatus, Payment, NotificationOutbox
    from apps.identity.models import ProfileAvatar
    from apps.booking.models import BookingGuest, BookingStatusHistory
    from apps.content.models import Favorite, Review
    from apps.support.models import SupportTicket
    user = User.objects.select_for_update().get(pk=user.pk)
    if not user.check_password(current_password):
        raise DomainError(detail='Mật khẩu hiện tại chưa đúng.', code='INVALID_CURRENT_PASSWORD', status_code=400)
    if user.role != UserRole.CUSTOMER:
        raise DomainError(detail='Tài khoản vận hành cần được quản trị viên xử lý.', code='ACCOUNT_REVIEW_REQUIRED', status_code=409)
    old_email = user.email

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
        status__in=[RefundStatus.REQUESTED, RefundStatus.UNDER_REVIEW, RefundStatus.APPROVED,
                    RefundStatus.PROCESSING, RefundStatus.RECONCILE_REQUIRED, RefundStatus.FAILED],
    ).exists()

    pending_payments = Payment.objects.filter(booking__user=user, status__in=['INITIATED', 'PENDING', 'RECONCILE_REQUIRED']).exists()
    if active_bookings or pending_refunds or pending_payments or user.inventory_holds.filter(status='ACTIVE').exists():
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
        profile.birth_date = None
        profile.emergency_contact_name = ""
        profile.emergency_contact_phone = ""
        profile.marketing_consent = False
        profile.transactional_consent = False
        profile.save()

    ProfileAvatar.objects.filter(user=user).delete()
    Favorite.objects.filter(user=user).delete()
    Review.objects.filter(user=user).update(comment='')
    from apps.content.models import ReviewImage, ReviewReport, NewsletterSubscription
    from apps.support.models import TicketMessage
    ReviewImage.objects.filter(review__user=user).delete()
    ReviewReport.objects.filter(reporter=user).update(reason='Nội dung đã ẩn danh')
    Review.objects.filter(replied_by=user).update(provider_reply='')
    for review in Review.objects.filter(user=user).select_related('tour'):
        review.tour.recalculate_rating()
    SupportTicket.objects.filter(user=user).update(subject='Nội dung đã ẩn danh', contact_email='')
    TicketMessage.objects.filter(ticket__user=user).update(body='Nội dung đã ẩn danh')
    if user.email_verified_at:
        NewsletterSubscription.objects.filter(email=old_email).update(status='UNSUBSCRIBED', email=user.email)
    Booking.objects.filter(user=user).update(contact_name='Đã ẩn danh', contact_email='', contact_phone='')
    BookingGuest.objects.filter(booking__user=user).update(full_name='Đã ẩn danh', guardian_name='', medical_notes='')
    BookingStatusHistory.objects.filter(booking__user=user).update(reason='Lịch sử trạng thái được lưu sau khi ẩn danh')
    Refund.objects.filter(booking__user=user).update(reason='Nội dung đã ẩn danh')
    owned_notices = Q(recipient_user=user)
    owned_notices |= Q(payload_jsonb__bookingId__in=[str(pk) for pk in Booking.objects.filter(user=user).values_list('pk', flat=True)])
    owned_notices |= Q(event_type='ACCOUNT_ACTION', payload_jsonb__actionId__in=[str(pk) for pk in user.account_actions.values_list('pk', flat=True)])
    if user.email_verified_at:
        owned_notices |= Q(recipient_email=old_email)
    NotificationOutbox.objects.filter(owned_notices).update(recipient_email='', payload_jsonb={}, status='CANCELLED')
    user.account_actions.filter(used_at__isnull=True).update(used_at=now)
    user.mfa_secret = ''
    user.mfa_enabled = False
    user.email_verified_at = None
    user.save(update_fields=['mfa_secret', 'mfa_enabled', 'email_verified_at'])

    AuditLog.objects.create(
        actor=user,
        action="USER_ACCOUNT_ANONYMIZED",
        target_type="User",
        target_id=str(user.id),
        correlation_id=correlation_id or get_correlation_id(),
        metadata_jsonb={"reasonProvided": bool(reason)},
    )
    return {"status": "ANONYMIZED", "deletedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
