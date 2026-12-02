"""Operational transitions preserve financial snapshots and inventory lock order."""
from django.db import transaction
from django.utils import timezone
from apps.identity.models import User, AuditLog
from apps.payment.services import lock_booking, history, release, notify, paid, refund_percent, create_or_approve_refund
from apps.payment.models import Refund
from django.db.models import Sum
from config.exceptions import DomainError


def reject(message, code='INVALID_TRANSITION', status=409):
    raise DomainError(detail=message, code=code, status_code=status)


@transaction.atomic
def transition_order(request, pk, action, expected_status, reason=''):
    if request.user.role not in ('STAFF', 'ADMIN', 'SUPER_ADMIN'):
        reject('Không đủ quyền vận hành.', 'FORBIDDEN_ROLE', 403)
    booking, departure, hold = lock_booking(pk)
    if booking.status != expected_status:
        reject('Đơn đã thay đổi. Tải lại trước khi thao tác.', 'STALE_BOOKING')
    previous = booking.status
    today = timezone.localdate()
    if action == 'CANCEL':
        if request.user.role == 'STAFF':
            reject('Hủy đơn cần quản trị viên duyệt.', 'FORBIDDEN_ROLE', 403)
        if booking.status not in ('PENDING_PAYMENT', 'CONFIRMED'):
            reject('Trạng thái không cho phép hủy.')
        release(booking, departure, hold)
        history(booking, 'CANCELLED', reason, request.user)
        percent = refund_percent(booking)
        reserved = Refund.objects.filter(booking=booking).exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
        amount = max(0, paid(booking) * percent // 100 - reserved) if percent is not None else 0
        if amount:
            create_or_approve_refund(actor=request.user, booking_id=booking.pk, amount_vnd=amount,
                reason=reason, approve_immediately=False, idempotency_key=f'operator-cancel:{booking.pk}')
        notify(booking, 'BOOKING_CANCELLED')
    elif action == 'CONFIRM':
        if request.user.role == 'STAFF':
            reject('Xác nhận đơn cần quản trị viên duyệt.', 'FORBIDDEN_ROLE', 403)
        minimum = booking.price_snapshot_jsonb.get('depositAmountVnd', booking.final_amount_vnd)
        if type(minimum) is not int or minimum <= 0 or booking.status != 'PENDING_CONFIRMATION' or not hold or hold.status != 'CONVERTED' or not departure or departure.status != 'OPEN' or paid(booking) < minimum:
            reject('Chỉ xác nhận sau khi đã kiểm chứng tiền và chỗ; dùng đối soát cho ngoại lệ.')
        history(booking, 'CONFIRMED', reason, request.user)
        notify(booking, 'BOOKING_CONFIRMED')
    elif action == 'START':
        if booking.status != 'CONFIRMED' or not departure or departure.status != 'OPEN' or today < departure.start_date:
            reject('Chỉ bắt đầu đơn đã xác nhận khi đến ngày khởi hành.')
        history(booking, 'IN_PROGRESS', reason, request.user)
    elif action == 'COMPLETE':
        if booking.status != 'IN_PROGRESS' or not departure or today < departure.end_date:
            reject('Chỉ hoàn tất hành trình đang diễn ra và đã đến ngày kết thúc.')
        history(booking, 'COMPLETED', reason, request.user)
    else:
        reject('Thao tác không hợp lệ.', status=400)
    AuditLog.objects.create(actor=request.user, action='BOOKING_OPERATION', target_type='Booking', target_id=str(booking.pk),
        metadata_jsonb={'from': previous, 'to': booking.status, 'reasonProvided': bool(reason)})
    return booking


@transaction.atomic
def set_customer_active(request, pk, active, expected_active):
    if request.user.role not in ('ADMIN', 'SUPER_ADMIN'):
        reject('Không đủ quyền.', 'FORBIDDEN_ROLE', 403)
    user = User.objects.select_for_update().filter(pk=pk, role='CUSTOMER', is_deleted=False).first()
    if not user:
        reject('Không tìm thấy khách hàng.', 'NOT_FOUND', 404)
    if user.is_active != expected_active:
        reject('Khách hàng đã thay đổi. Tải lại trước khi thao tác.', 'STALE_CUSTOMER')
    user.is_active = active
    user.save(update_fields=['is_active', 'updated_at'])
    AuditLog.objects.create(actor=request.user, action='CUSTOMER_ACCESS_CHANGED', target_type='User', target_id=str(user.pk),
        metadata_jsonb={'fromActive': expected_active, 'toActive': active})
    return user
