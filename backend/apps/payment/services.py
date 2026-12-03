"""Ledger transitions lock departure -> hold -> booking -> payment, matching expiry."""
import hashlib
import hmac
import json
import uuid
from django.conf import settings
from django.db import connection, transaction
from django.db.models import Sum
from django.utils import timezone
from apps.booking.models import Booking, BookingStatusHistory
from apps.booking.pricing import transition_voucher
from apps.booking.services import convert_active_hold_inventory
from apps.identity.models import AuditLog, UserRole
from apps.inventory.models import TourDeparture, InventoryHold
from apps.payment.models import Payment, PaymentTransaction, Refund, NotificationOutbox
from config.exceptions import DomainError


def fail(message, code, http=409):
    raise DomainError(detail=message, code=code, status_code=http)


def lock_booking(pk):
    ref = Booking.objects.filter(pk=pk).values('departure_id', 'hold_id').first()
    if not ref:
        fail('Không tìm thấy đơn.', 'BOOKING_NOT_FOUND', 404)
    departure = TourDeparture.objects.select_for_update().filter(pk=ref['departure_id']).first()
    hold = InventoryHold.objects.select_for_update().filter(pk=ref['hold_id']).first()
    return Booking.objects.select_for_update().get(pk=pk), departure, hold


def history(booking, target, reason, actor=None):
    if booking.status != target:
        BookingStatusHistory.objects.create(booking=booking, from_status=booking.status, to_status=target, reason=reason, changed_by=actor)
        booking.status = target
        booking.save(update_fields=['status', 'updated_at'])


def notify(booking, event):
    NotificationOutbox.objects.get_or_create(dedup_key=f'{event}:{booking.pk}', defaults={
        'recipient_user': booking.user, 'recipient_email': booking.contact_email, 'event_type': event,
        'payload_jsonb': {'bookingCode': booking.booking_code, 'bookingId': str(booking.pk)}})


def release(booking, departure, hold):
    if not hold or hold.status not in ('ACTIVE', 'CONVERTED'):
        return
    field = 'active_hold_seats' if hold.status == 'ACTIVE' else 'confirmed_seats'
    if not departure or getattr(departure, field) < hold.seats:
        fail('Cần đối soát số chỗ.', 'INVENTORY_INCONSISTENCY')
    setattr(departure, field, getattr(departure, field) - hold.seats)
    departure.save(update_fields=[field, 'updated_at'])
    hold.status = 'RELEASED'
    hold.save(update_fields=['status', 'updated_at'])
    transition_voucher(booking.pk, 'RELEASED')


@transaction.atomic
def initiate_sandbox_payment(*, user, booking_id, pay_deposit=False, idempotency_key='', ip_address='127.0.0.1'):
    from apps.payment.vnpay import configured, checkout_url
    if not configured() and not settings.PAYMENT_SANDBOX_ENABLED:
        fail('Cổng thanh toán chưa được cấu hình.', 'PAYMENT_NOT_CONFIGURED', 503)
    if not idempotency_key.strip() or len(idempotency_key) > 128:
        fail('Thiếu mã thử thanh toán hợp lệ.', 'IDEMPOTENCY_KEY_REQUIRED', 400)
    booking, departure, hold = lock_booking(booking_id)
    if booking.user_id != user.pk:
        fail('Không tìm thấy đơn.', 'BOOKING_NOT_FOUND', 404)
    previous = Payment.objects.filter(booking=booking, idempotency_key=idempotency_key).first()
    if previous:
        if previous.is_deposit != pay_deposit:
            fail('Yêu cầu đã thay đổi.', 'IDEMPOTENCY_CONFLICT')
        return previous
    if booking.status != 'PENDING_PAYMENT' or not hold or hold.status != 'ACTIVE' or hold.expires_at <= timezone.now():
        fail('Đơn không còn đủ điều kiện thanh toán.', 'HOLD_EXPIRED')
    amount = int(booking.price_snapshot_jsonb.get('depositAmountVnd', booking.final_amount_vnd)) if pay_deposit else booking.final_amount_vnd
    if amount <= 0 or amount > booking.final_amount_vnd:
        fail('Số tiền thanh toán không hợp lệ.', 'INVALID_PAYMENT_AMOUNT', 422)
    pending = Payment.objects.filter(booking=booking, status='PENDING').first()
    if pending:
        if pending.amount_due_vnd != amount:
            fail('Đã có giao dịch chờ với số tiền khác.', 'PAYMENT_PENDING')
        return pending
    payment = Payment.objects.create(booking=booking, provider='VNPAY_SANDBOX' if configured() else 'INTERNAL_TEST',
        payment_code=uuid.uuid4().hex, amount_due_vnd=amount, is_deposit=pay_deposit,
        idempotency_key=idempotency_key, status='PENDING')
    payment.checkout_url = checkout_url(payment, hold.expires_at, ip_address) if configured() else ''
    payment.save(update_fields=['checkout_url'])
    AuditLog.objects.create(actor=user, action='PAYMENT_INITIATED', target_type='Payment', target_id=str(payment.pk),
        metadata_jsonb={'provider': payment.provider, 'amountVnd': amount}, correlation_id='')
    return payment


def sign_sandbox_webhook_payload(raw_body, secret=None):
    key = secret or settings.PAYMENT_WEBHOOK_SECRET_SANDBOX
    if not key:
        fail('Chưa cấu hình chữ ký kiểm thử.', 'PAYMENT_NOT_CONFIGURED', 503)
    return hmac.new(key.encode(), raw_body, hashlib.sha256).hexdigest()


def process_payment_webhook(*, raw_body, signature):
    if not settings.PAYMENT_SANDBOX_ENABLED:
        fail('Mô phỏng nội bộ đã tắt.', 'SANDBOX_DISABLED', 403)
    if not hmac.compare_digest(sign_sandbox_webhook_payload(raw_body), signature or ''):
        fail('Chữ ký không hợp lệ.', 'INVALID_WEBHOOK_SIGNATURE', 401)
    try:
        data = json.loads(raw_body)
    except (ValueError, UnicodeError):
        fail('Nội dung không hợp lệ.', 'INVALID_WEBHOOK_PAYLOAD', 400)
    return record_payment_event(data, provider='INTERNAL_TEST')


@transaction.atomic
def record_payment_event(data, *, provider):
    required = ['event_id', 'payment_code', 'booking_code', 'merchant_id', 'currency', 'amount_vnd', 'event_type', 'provider_txn_ref']
    if not isinstance(data, dict) or any(k not in data for k in required):
        fail('Thiếu dữ liệu phản hồi.', 'INVALID_WEBHOOK_PAYLOAD', 400)
    if type(data['amount_vnd']) is not int or not 0 <= data['amount_vnd'] < 10**15 or data['event_type'] not in ('PAYMENT_SUCCEEDED', 'PAYMENT_FAILED'):
        fail('Sai định dạng phản hồi.', 'INVALID_WEBHOOK_PAYLOAD', 400)
    if any(not isinstance(data[k], str) or not data[k] or len(data[k]) > 128 for k in required if k != 'amount_vnd'):
        fail('Sai định dạng mã phản hồi.', 'INVALID_WEBHOOK_PAYLOAD', 400)
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    event_id = f"{provider}:{data['event_id']}"
    if len(event_id) > 128:
        fail('Mã phản hồi quá dài.', 'INVALID_WEBHOOK_PAYLOAD', 400)
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s)', [int.from_bytes(hashlib.sha256(event_id.encode()).digest()[:8], 'big', signed=True)])
    previous = PaymentTransaction.objects.filter(provider_event_id=event_id).first()
    if previous:
        if previous.payload_hash != digest:
            fail('Mã phản hồi đã dùng cho nội dung khác.', 'EVENT_CONFLICT')
        return {'duplicate': True, 'outcome': previous.outcome, 'bookingStatus': previous.booking.status, 'paymentStatus': previous.payment.status}
    ref = Payment.objects.filter(payment_code=data['payment_code'], provider=provider).first()
    if not ref:
        fail('Không tìm thấy giao dịch.', 'PAYMENT_NOT_FOUND', 404)
    booking, departure, hold = lock_booking(ref.booking_id)
    payment = Payment.objects.select_for_update().get(pk=ref.pk)
    merchant = settings.VNPAY_TMN_CODE if provider == 'VNPAY_SANDBOX' else settings.PAYMENT_MERCHANT_ID
    matching = data['booking_code'] == booking.booking_code and data['merchant_id'] == merchant and data['currency'] == 'VND' and data['amount_vnd'] == payment.amount_due_vnd
    if payment.status in ('SUCCEEDED', 'REFUNDED', 'PARTIALLY_REFUNDED'):
        outcome = 'IGNORED_TERMINAL'
    elif not matching:
        payment.status = 'RECONCILE_REQUIRED'
        release(booking, departure, hold)
        history(booking, 'EXCEPTION_RECONCILE', 'Phản hồi không khớp đơn/merchant/tiền tệ/số tiền.')
        outcome = 'EXCEPTION_RECONCILE'
    elif data['event_type'] == 'PAYMENT_FAILED':
        payment.status = 'FAILED'
        outcome = 'FAILED_RETRYABLE'
    elif booking.status != 'PENDING_PAYMENT' or not hold or hold.status != 'ACTIVE' or hold.expires_at <= timezone.now() or not departure or departure.status != 'OPEN':
        payment.status = 'RECONCILE_REQUIRED'
        payment.amount_paid_vnd = data['amount_vnd']
        release(booking, departure, hold)
        history(booking, 'EXCEPTION_RECONCILE', 'Tiền đến khi đơn không còn đủ điều kiện xác nhận; cần đối soát.')
        outcome = 'EXCEPTION_RECONCILE'
    else:
        if not convert_active_hold_inventory(str(hold.pk)):
            fail('Giữ chỗ không còn hiệu lực.', 'HOLD_EXPIRED')
        payment.status = 'SUCCEEDED'
        payment.amount_paid_vnd = data['amount_vnd']
        history(booking, 'CONFIRMED', 'Máy chủ đã xác minh thanh toán và chuyển chỗ giữ thành chỗ xác nhận.')
        notify(booking, 'BOOKING_CONFIRMED')
        notify(booking, 'PAYMENT_CONFIRMED')
        outcome = 'CONFIRMED'
    payment.save(update_fields=['status', 'amount_paid_vnd', 'updated_at'])
    PaymentTransaction.objects.create(payment=payment, booking=booking, provider_event_id=event_id, payload_hash=digest,
        provider_txn_ref=data['provider_txn_ref'], event_type=data['event_type'], amount_vnd=data['amount_vnd'],
        currency=data['currency'], outcome=outcome, raw_payload_jsonb={})
    return {'duplicate': False, 'outcome': outcome, 'bookingStatus': booking.status, 'paymentStatus': payment.status}


def refund_percent(booking):
    tiers = booking.policy_snapshot_jsonb.get('cancellationTiers')
    if not isinstance(tiers, list) or not tiers or any(not isinstance(t, dict) or type(t.get('minDaysBefore')) is not int or type(t.get('refundPercent')) is not int or not 0 <= t['refundPercent'] <= 100 for t in tiers):
        return None
    from datetime import date
    try:
        days = (date.fromisoformat(booking.price_snapshot_jsonb.get('startDate')) - timezone.localdate()).days
    except (TypeError, ValueError):
        return None
    return next((t['refundPercent'] for t in sorted(tiers, key=lambda t: t['minDaysBefore'], reverse=True) if days >= t['minDaysBefore']), 0)


def paid(booking):
    return booking.payments.filter(status__in=['SUCCEEDED', 'PARTIALLY_REFUNDED', 'REFUNDED']).aggregate(n=Sum('amount_paid_vnd'))['n'] or 0


@transaction.atomic
def cancel_booking_by_customer(*, user, booking_id, reason=''):
    booking, departure, hold = lock_booking(booking_id)
    if booking.user_id != user.pk:
        fail('Không tìm thấy đơn.', 'BOOKING_NOT_FOUND', 404)
    if booking.status == 'CANCELLED':
        return {'status': booking.status, 'refundPercent': refund_percent(booking), 'expectedRefundVnd': 0, 'refundReviewRequired': True}
    if booking.status not in ('PENDING_PAYMENT', 'CONFIRMED'):
        fail('Trạng thái đơn không cho phép hủy.', 'INVALID_BOOKING_CANCEL_STATE')
    release(booking, departure, hold)
    history(booking, 'CANCELLED', reason or 'Khách yêu cầu hủy.', user)
    percent = refund_percent(booking)
    reserved = booking.refunds.exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
    amount = max(0, paid(booking) * percent // 100 - reserved) if percent is not None else 0
    if amount:
        create_or_approve_refund(actor=user, booking_id=booking_id, amount_vnd=amount, reason=reason,
            approve_immediately=False, idempotency_key=f'cancel:{booking.pk}', customer_request=True)
    notify(booking, 'BOOKING_CANCELLED')
    return {'status': booking.status, 'refundPercent': percent, 'expectedRefundVnd': amount, 'refundReviewRequired': percent is None}


@transaction.atomic
def create_or_approve_refund(*, actor, booking_id, amount_vnd, reason='', approve_immediately=False, idempotency_key='', customer_request=False):
    booking, _, _ = lock_booking(booking_id)
    if customer_request:
        if actor.pk != booking.user_id or approve_immediately:
            fail('Không đủ quyền.', 'FORBIDDEN_ROLE', 403)
    elif actor.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Không đủ quyền.', 'FORBIDDEN_ROLE', 403)
    if not idempotency_key or len(idempotency_key) > 128:
        fail('Thiếu mã yêu cầu.', 'IDEMPOTENCY_KEY_REQUIRED', 400)
    previous = booking.refunds.filter(idempotency_key=idempotency_key).first()
    if previous:
        if previous.amount_vnd != amount_vnd:
            fail('Yêu cầu đã thay đổi.', 'IDEMPOTENCY_CONFLICT')
        return previous
    reserved = booking.refunds.exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
    if amount_vnd <= 0 or amount_vnd + reserved > paid(booking):
        fail('Vượt số tiền còn được hoàn.', 'REFUND_EXCEEDS_PAID_AMOUNT')
    refund = Refund.objects.create(booking=booking, amount_vnd=amount_vnd, reason=reason, requested_by=actor,
        reviewed_by=actor if approve_immediately else None, status='APPROVED' if approve_immediately else 'REQUESTED', idempotency_key=idempotency_key)
    AuditLog.objects.create(actor=actor, action='REFUND_REQUESTED', target_type='Refund', target_id=str(refund.pk),
        correlation_id='', metadata_jsonb={'amountVnd': amount_vnd, 'status': refund.status})
    return refund  # Provider confirmation is required before COMPLETED.


@transaction.atomic
def cancel_departure_for_weather_or_operator(*, actor, departure_id, reason):
    if actor.role not in (UserRole.STAFF, UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Không đủ quyền.', 'FORBIDDEN_ROLE', 403)
    departure = TourDeparture.objects.select_for_update().filter(pk=departure_id).first()
    if not departure:
        fail('Không tìm thấy lịch.', 'DEPARTURE_NOT_FOUND', 404)
    departure.status = 'CANCELLED'
    departure.save(update_fields=['status', 'updated_at'])
    count = refunds = 0
    ids = list(Booking.objects.filter(departure=departure, status__in=['PENDING_PAYMENT', 'CONFIRMED']).order_by('id').values_list('id', flat=True))
    for pk in ids:
        booking, _, hold = lock_booking(pk)
        release(booking, departure, hold)
        history(booking, 'CANCELLED', reason, actor)
        reserved = booking.refunds.exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
        amount = paid(booking) - reserved
        if amount > 0:
            create_or_approve_refund(actor=actor, booking_id=pk, amount_vnd=amount, reason=reason,
                approve_immediately=True, idempotency_key=f'weather:{pk}')
            refunds += 1
        notify(booking, 'DEPARTURE_WEATHER_CANCELLED')
        count += 1
    return {'departureId': str(departure.pk), 'status': departure.status, 'cancelledBookingsCount': count, 'refundsCreatedCount': refunds}


@transaction.atomic
def execute_refund(*, actor, refund_id, provider_refund_ref='', ip_address='127.0.0.1', transport=None):
    from apps.payment.vnpay import configured as vnpay_configured, refund_transaction

    if actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Chỉ quản trị viên mới được thực thi hoàn tiền.', 'FORBIDDEN_ROLE', 403)
    refund = Refund.objects.select_for_update().select_related('booking').filter(pk=refund_id).first()
    if not refund:
        fail('Không tìm thấy yêu cầu hoàn tiền.', 'REFUND_NOT_FOUND', 404)
    booking, _, _ = lock_booking(refund.booking_id)
    if refund.status == 'COMPLETED':
        return refund
    if refund.status not in ('APPROVED', 'FAILED'):
        fail('Yêu cầu hoàn tiền chưa được duyệt.', 'INVALID_REFUND_STATE')
    completed_sum = booking.refunds.filter(status='COMPLETED').aggregate(n=Sum('amount_vnd'))['n'] or 0
    if completed_sum + refund.amount_vnd > paid(booking):
        fail('Tổng tiền hoàn vượt quá số tiền đã thu.', 'REFUND_EXCEEDS_PAID_AMOUNT')

    payment = booking.payments.filter(status='SUCCEEDED').order_by('-created_at').first()
    resolved_ref = (provider_refund_ref or '').strip()
    if not resolved_ref and payment and payment.provider == 'VNPAY_SANDBOX' and (vnpay_configured() or transport):
        resp = refund_transaction(refund, payment, ip_address=ip_address, actor_email=actor.email, transport=transport)
        if str(resp.get('vnp_ResponseCode', '')) != '00':
            refund.status = 'FAILED'
            refund.save(update_fields=['status', 'updated_at'])
            AuditLog.objects.create(
                actor=actor,
                action='REFUND_EXECUTION_FAILED',
                target_type='Refund',
                target_id=str(refund.pk),
                correlation_id='',
                metadata_jsonb={'responseCode': resp.get('vnp_ResponseCode'), 'message': resp.get('vnp_Message', '')},
            )
            return refund
        resolved_ref = str(resp.get('vnp_TransactionNo') or resp.get('vnp_RequestId') or f'vnpay-rf-{refund.pk}')

    if not resolved_ref:
        if payment and payment.provider == 'INTERNAL_TEST':
            resolved_ref = f'internal-rf-{str(refund.pk)[:12]}'
        else:
            fail('Cần mã tham chiếu hoàn tiền từ cổng thanh toán.', 'PROVIDER_REFUND_REF_REQUIRED', 422)

    refund.provider_refund_ref = resolved_ref
    refund.status = 'COMPLETED'
    refund.reviewed_by = refund.reviewed_by or actor
    refund.save(update_fields=['provider_refund_ref', 'status', 'reviewed_by', 'updated_at'])
    AuditLog.objects.create(
        actor=actor,
        action='REFUND_COMPLETED',
        target_type='Refund',
        target_id=str(refund.pk),
        correlation_id='',
        metadata_jsonb={'amountVnd': refund.amount_vnd, 'providerRefundRef': resolved_ref},
    )
    notify(booking, 'REFUND_PROCESSED')
    return refund


@transaction.atomic
def reconcile_exception_booking(*, actor, booking_id, resolution, reason=''):
    if actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Chỉ quản trị viên mới được đối soát ngoại lệ.', 'FORBIDDEN_ROLE', 403)
    booking, departure, hold = lock_booking(booking_id)
    if booking.status != 'EXCEPTION_RECONCILE':
        fail('Đơn không ở trạng thái chờ đối soát ngoại lệ.', 'INVALID_RECONCILE_STATE')

    if resolution == 'FORCE_CONFIRM':
        if not departure or departure.status != 'OPEN' or (departure.confirmed_seats + departure.active_hold_seats + booking.guest_count > departure.max_capacity):
            fail('Lịch khởi hành không còn đủ chỗ để xác nhận bổ sung.', 'SOLD_OUT', 409)
        booking.payments.filter(status='RECONCILE_REQUIRED').update(status='SUCCEEDED')
        if paid(booking) <= 0:
            fail('Đơn chưa có giao dịch thanh toán thành công để xác nhận.', 'PAYMENT_REQUIRED', 422)
        departure.confirmed_seats += booking.guest_count
        departure.save(update_fields=['confirmed_seats', 'updated_at'])
        if hold:
            hold.status = 'CONVERTED'
            hold.save(update_fields=['status', 'updated_at'])
        history(booking, 'CONFIRMED', reason or 'Đối soát xác nhận bổ sung.', actor)
        notify(booking, 'BOOKING_CONFIRMED')
        AuditLog.objects.create(
            actor=actor,
            action='EXCEPTION_RECONCILED_CONFIRM',
            target_type='Booking',
            target_id=str(booking.pk),
            correlation_id='',
            metadata_jsonb={'reason': reason},
        )
        return {'bookingStatus': booking.status, 'resolution': resolution, 'refundId': None}

    if resolution == 'CREATE_REFUND':
        booking.payments.filter(status='RECONCILE_REQUIRED').update(status='SUCCEEDED')
        history(booking, 'CANCELLED', reason or 'Đối soát hủy & hoàn tiền do thanh toán muộn/sai lệch.', actor)
        reserved = booking.refunds.exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
        amount = max(0, paid(booking) - reserved)
        rf = None
        if amount > 0:
            rf = create_or_approve_refund(
                actor=actor,
                booking_id=booking.pk,
                amount_vnd=amount,
                reason=reason or 'Hoàn tiền từ đối soát ngoại lệ.',
                approve_immediately=True,
                idempotency_key=f'reconcile:{booking.pk}',
            )
        notify(booking, 'BOOKING_CANCELLED')
        AuditLog.objects.create(
            actor=actor,
            action='EXCEPTION_RECONCILED_REFUND',
            target_type='Booking',
            target_id=str(booking.pk),
            correlation_id='',
            metadata_jsonb={'reason': reason, 'refundAmountVnd': amount},
        )
        return {'bookingStatus': booking.status, 'resolution': resolution, 'refundId': str(rf.pk) if rf else None}

    fail('Phương án đối soát không hợp lệ.', 'VALIDATION_ERROR', 400)
