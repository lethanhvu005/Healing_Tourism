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


@transaction.atomic
def reschedule_booking(*, actor, booking_id, new_departure_id, reason=''):
    from apps.booking.models import Booking, BookingStatusHistory
    from apps.booking.pricing import calculate_server_quote
    from apps.inventory.models import TourDeparture, InventoryHold

    ref = Booking.objects.filter(pk=booking_id).values('departure_id', 'hold_id', 'user_id').first()
    if not ref:
        reject('Không tìm thấy đơn đặt tour.', 'BOOKING_NOT_FOUND', 404)
    if actor.role not in ('STAFF', 'ADMIN', 'SUPER_ADMIN') and ref['user_id'] != actor.pk:
        reject('Bạn không có quyền đổi lịch đơn hàng này.', 'FORBIDDEN_ROLE', 403)
    if str(ref['departure_id']) == str(new_departure_id):
        reject('Lịch khởi hành mới phải khác lịch hiện tại.', 'SAME_DEPARTURE', 400)

    dep_ids = sorted([str(ref['departure_id']), str(new_departure_id)])
    locked_deps = {str(d.pk): d for d in TourDeparture.objects.select_for_update().filter(pk__in=dep_ids).order_by('pk')}
    old_dep = locked_deps.get(str(ref['departure_id']))
    new_dep = locked_deps.get(str(new_departure_id))
    hold = InventoryHold.objects.select_for_update().filter(pk=ref['hold_id']).first()
    booking = Booking.objects.select_for_update().select_related('user').get(pk=booking_id)

    if booking.departure_id != ref['departure_id'] or booking.hold_id != ref['hold_id']:
        reject('Lịch của đơn vừa thay đổi. Vui lòng tải lại.', 'STALE_BOOKING', 409)

    if not new_dep or not old_dep or new_dep.tour_id != old_dep.tour_id:
        reject('Lịch khởi hành mới không hợp lệ hoặc không thuộc cùng tour.', 'INVALID_DEPARTURE', 422)
    if booking.status != 'CONFIRMED':
        reject('Chỉ có thể đổi lịch cho đơn đã xác nhận (CONFIRMED).', 'INVALID_BOOKING_STATUS', 409)
    if not hold or hold.status != 'CONVERTED' or hold.departure_id != old_dep.pk or hold.seats != booking.guest_count:
        reject('Dữ liệu giữ chỗ không nhất quán.', 'INVENTORY_INCONSISTENCY', 409)
    if old_dep.start_date <= timezone.localdate() or new_dep.start_date <= timezone.localdate():
        reject('Không thể đổi lịch đã đến ngày khởi hành.', 'DEPARTURE_CLOSED', 409)
    if new_dep.status != 'OPEN' or (new_dep.booking_cutoff_at and new_dep.booking_cutoff_at <= timezone.now()):
        reject('Lịch khởi hành mới đã đóng nhận khách.', 'DEPARTURE_CLOSED', 409)
    if new_dep.confirmed_seats + new_dep.active_hold_seats + booking.guest_count > new_dep.max_capacity:
        reject('Lịch khởi hành mới không đủ chỗ trống.', 'SOLD_OUT', 409)
    if old_dep.confirmed_seats < booking.guest_count:
        reject('Dữ liệu tồn chỗ lịch cũ không nhất quán.', 'INVENTORY_INCONSISTENCY', 409)

    guests = list(booking.guests.values('age'))
    if len(guests) != booking.guest_count:
        reject('Cần đủ thông tin hành khách để tính giá đổi lịch.', 'GUEST_DETAILS_REQUIRED', 422)
    new_quote = calculate_server_quote(
        departure=new_dep,
        package=booking.package,
        guests=guests,
        user=booking.user,
    )
    old_final = booking.final_amount_vnd
    new_final = max(0, int(new_quote['totalAmountVnd']) - int(booking.discount_amount_vnd))
    price_delta = new_final - old_final
    if price_delta:
        reject('Lịch mới có chênh lệch giá. Vui lòng liên hệ hỗ trợ để xử lý thanh toán trước khi đổi lịch.', 'RESCHEDULE_PRICE_REVIEW_REQUIRED', 409)

    old_dep.confirmed_seats -= booking.guest_count
    new_dep.confirmed_seats += booking.guest_count
    old_dep.save(update_fields=['confirmed_seats', 'updated_at'])
    new_dep.save(update_fields=['confirmed_seats', 'updated_at'])

    booking.departure = new_dep
    hold.departure = new_dep
    hold.package = booking.package
    hold.save(update_fields=['departure', 'package', 'updated_at'])
    # Only an explicitly approved schedule change updates dates; contracted
    # prices and cancellation terms remain frozen against catalog edits.
    booking.price_snapshot_jsonb = {**booking.price_snapshot_jsonb,
        'startDate': new_dep.start_date.isoformat(), 'endDate': new_dep.end_date.isoformat()}
    booking.save(update_fields=['departure', 'price_snapshot_jsonb', 'updated_at'])
    note = f"Đổi lịch từ {old_dep.start_date} sang {new_dep.start_date} (chênh lệch: {price_delta:+,} VND). {reason}".strip()
    BookingStatusHistory.objects.create(
        booking=booking,
        from_status='CONFIRMED',
        to_status='CONFIRMED',
        reason=note,
        changed_by=actor,
    )
    AuditLog.objects.create(
        actor=actor,
        action='BOOKING_RESCHEDULED',
        target_type='Booking',
        target_id=str(booking.pk),
        metadata_jsonb={
            'oldDepartureId': str(old_dep.pk),
            'newDepartureId': str(new_dep.pk),
            'oldAmountVnd': old_final,
            'newEstimatedAmountVnd': new_final,
            'priceDeltaVnd': price_delta,
        },
    )
    notify(booking, 'BOOKING_RESCHEDULED')
    return {
        'bookingId': str(booking.pk),
        'oldDepartureId': str(old_dep.pk),
        'newDepartureId': str(new_dep.pk),
        'newStartDate': new_dep.start_date.isoformat(),
        'priceDeltaVnd': price_delta,
        'status': booking.status,
    }
