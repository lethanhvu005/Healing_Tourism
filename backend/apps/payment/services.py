"""Ledger transitions lock departure -> hold -> booking -> payment, matching expiry."""
import hashlib
import hmac
import json
import uuid
from django.conf import settings
from django.db import connection, transaction
from django.db.models import F, Sum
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
    booking = Booking.objects.select_for_update().get(pk=pk)
    if booking.departure_id != ref['departure_id'] or booking.hold_id != ref['hold_id']:
        fail('Lịch của đơn vừa thay đổi. Vui lòng tải lại.', 'STALE_BOOKING')
    return booking, departure, hold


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


def reconcile_payment_with_provider(*, actor, payment_id, ip_address='127.0.0.1', transport=None):
    """Query VNPay for an uncertain payment and feed only verified results back.

    A query response is never trusted just because it says ``00``: the VNPay
    adapter verifies the HMAC and binds merchant, transaction, order and amount
    before this function creates a normal payment event. Non-success responses
    are retained as an immutable reconciliation record and remain operator
    work; this endpoint cannot manufacture a paid booking.
    """
    from apps.payment.vnpay import query_dr

    if actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Chỉ quản trị viên mới được đối soát giao dịch.', 'FORBIDDEN_ROLE', 403)
    payment = Payment.objects.select_related('booking').filter(pk=payment_id).first()
    if not payment:
        fail('Không tìm thấy giao dịch thanh toán.', 'PAYMENT_NOT_FOUND', 404)
    if payment.provider != 'VNPAY_SANDBOX':
        fail('Giao dịch này không thuộc cổng VNPay.', 'UNSUPPORTED_PAYMENT_PROVIDER', 422)
    if payment.status not in ('PENDING', 'FAILED', 'RECONCILE_REQUIRED'):
        return {'status': payment.status, 'outcome': 'ALREADY_TERMINAL', 'paymentId': str(payment.pk)}

    response = query_dr(payment, ip_address=ip_address, transport=transport)
    response_hash = hashlib.sha256(json.dumps(response, sort_keys=True).encode()).hexdigest()
    event_id = f'VNPAY:query:{payment.pk}:{response_hash[:32]}'
    successful = str(response.get('vnp_ResponseCode')) == str(response.get('vnp_TransactionStatus')) == '00'
    amount_matches = str(response.get('vnp_Amount', '')) == str(payment.amount_due_vnd * 100)
    if not successful or not amount_matches:
        PaymentTransaction.objects.get_or_create(
            provider_event_id=event_id,
            defaults={
                'payment': payment,
                'booking': payment.booking,
                'payload_hash': response_hash,
                'provider_txn_ref': str(response.get('vnp_TransactionNo', ''))[:128],
                'event_type': 'PAYMENT_QUERY',
                'amount_vnd': int(response.get('vnp_Amount', 0) or 0) // 100,
                'currency': 'VND',
                'outcome': 'RECONCILE_REQUIRED',
                'raw_payload_jsonb': {k: str(v)[:256] for k, v in response.items() if k.startswith('vnp_')},
            },
        )
        AuditLog.objects.create(actor=actor, action='PAYMENT_QUERY_RECONCILE_REQUIRED', target_type='Payment',
            target_id=str(payment.pk), metadata_jsonb={'responseCode': str(response.get('vnp_ResponseCode', ''))[:2]})
        return {'status': payment.status, 'outcome': 'RECONCILE_REQUIRED', 'paymentId': str(payment.pk)}

    event = {
        'event_id': f'query-{response_hash[:32]}',
        'payment_code': payment.payment_code,
        'booking_code': payment.booking.booking_code,
        'merchant_id': str(response.get('vnp_TmnCode', '')),
        'currency': 'VND',
        'amount_vnd': payment.amount_due_vnd,
        'event_type': 'PAYMENT_SUCCEEDED',
        'provider_txn_ref': str(response.get('vnp_TransactionNo', '')),
    }
    result = record_payment_event(event, provider='VNPAY_SANDBOX')
    AuditLog.objects.create(actor=actor, action='PAYMENT_QUERY_CONFIRMED', target_type='Payment',
        target_id=str(payment.pk), metadata_jsonb={'providerTxnRef': event['provider_txn_ref'][:128]})
    return {'status': result['paymentStatus'], 'outcome': result['outcome'], 'paymentId': str(payment.pk), **result}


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


def execute_refund(*, actor, refund_id, provider_refund_ref='', ip_address='127.0.0.1', transport=None):
    """Commit the claim before calling the provider; ambiguous outcomes never resend."""
    from apps.payment.vnpay import configured as vnpay_configured, refund_transaction

    if actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Chỉ quản trị viên mới được thực thi hoàn tiền.', 'FORBIDDEN_ROLE', 403)
    if provider_refund_ref:
        fail('Mã nhập tay không thay thế xác nhận từ cổng thanh toán.', 'PROVIDER_CONFIRMATION_REQUIRED', 422)
    reference = Refund.objects.filter(pk=refund_id).values('booking_id').first()
    if not reference:
        fail('Không tìm thấy yêu cầu hoàn tiền.', 'REFUND_NOT_FOUND', 404)

    # Durable prevents a caller from wrapping the network request in an outer
    # transaction, rolling back the claim after money may have moved.
    with transaction.atomic(durable=True):
        booking, _, _ = lock_booking(reference['booking_id'])
        refund = Refund.objects.select_for_update().get(pk=refund_id)
        if refund.status in ('COMPLETED', 'PROCESSING', 'RECONCILE_REQUIRED'):
            return refund
        if refund.status != 'APPROVED' or refund.provider_requested_at:
            fail('Yêu cầu hoàn tiền cần được xét duyệt trước khi thực thi.', 'INVALID_REFUND_STATE')
        reserved = booking.refunds.exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
        if reserved > paid(booking):
            fail('Tổng tiền hoàn vượt quá số tiền đã thu.', 'REFUND_EXCEEDS_PAID_AMOUNT')
        if booking.refunds.filter(status='COMPLETED', payment__isnull=True).exists():
            fail('Cần đối soát khoản hoàn cũ với giao dịch gốc.', 'REFUND_RECONCILIATION_REQUIRED')
        candidates = booking.payments.select_for_update().filter(status__in=['SUCCEEDED', 'PARTIALLY_REFUNDED']).order_by('created_at')
        if refund.payment_id:
            candidates = candidates.filter(pk=refund.payment_id)
        payment = None
        for candidate in candidates:
            allocated = candidate.refunds.exclude(pk=refund.pk).exclude(status='REJECTED').aggregate(n=Sum('amount_vnd'))['n'] or 0
            if candidate.amount_paid_vnd - allocated >= refund.amount_vnd:
                payment = candidate
                break
        if not payment:
            fail('Khoản hoàn vượt số dư còn được hoàn của một giao dịch đã xác minh.', 'REFUND_EXCEEDS_PAYMENT_BALANCE')
        if payment.provider == 'VNPAY_SANDBOX':
            if not vnpay_configured():
                fail('Chưa cấu hình VNPay sandbox.', 'PAYMENT_NOT_CONFIGURED', 503)
            if not payment.transactions.filter(outcome__in=['CONFIRMED', 'EXCEPTION_RECONCILE'],
                    event_type='PAYMENT_SUCCEEDED', amount_vnd=payment.amount_paid_vnd,
                    currency=payment.currency).exclude(provider_txn_ref='').exists():
                fail('Thiếu mã giao dịch thanh toán gốc đã xác minh.', 'REFUND_RECONCILIATION_REQUIRED')
        elif payment.provider != 'INTERNAL_TEST' or not settings.PAYMENT_SANDBOX_ENABLED:
            fail('Cổng hoàn tiền chưa được cấu hình.', 'PAYMENT_NOT_CONFIGURED', 503)
        refund.payment = payment
        refund.provider_requested_at = timezone.now()
        refund.status = 'PROCESSING'
        refund.save(update_fields=['payment', 'provider_requested_at', 'status', 'updated_at'])
        AuditLog.objects.create(actor=actor, action='REFUND_SUBMITTED', target_type='Refund', target_id=str(refund.pk),
            metadata_jsonb={'requestId': refund.pk.hex, 'amountVnd': refund.amount_vnd})

    response = {}
    error_code = ''
    try:
        if payment.provider == 'VNPAY_SANDBOX':
            response = refund_transaction(refund, payment, ip_address=ip_address, actor_email=actor.email, transport=transport)
            complete = str(response.get('vnp_ResponseCode')) == str(response.get('vnp_TransactionStatus')) == '00'
            resolved_ref = str(response.get('vnp_TransactionNo', '')) if complete else ''
        else:
            complete, resolved_ref = True, f'internal-rf-{refund.pk.hex}'
    except (DomainError, OSError, ValueError) as exc:
        # A timeout, invalid signature or malformed response does not prove that
        # VNPay rejected the transfer. Retain its reservation and require review.
        complete, resolved_ref = False, ''
        error_code = type(exc).__name__

    with transaction.atomic():
        booking, _, _ = lock_booking(reference['booking_id'])
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        refund = Refund.objects.select_for_update().get(pk=refund_id)
        if refund.status != 'PROCESSING':
            return refund
        refund.status = 'COMPLETED' if complete else 'RECONCILE_REQUIRED'
        refund.provider_refund_ref = resolved_ref
        refund.save(update_fields=['status', 'provider_refund_ref', 'updated_at'])
        if complete:
            PaymentTransaction.objects.create(payment=payment, booking=booking,
                provider_event_id=f'refund:{refund.pk}', provider_txn_ref=resolved_ref,
                payload_hash=hashlib.sha256(json.dumps(response, sort_keys=True).encode()).hexdigest(),
                event_type='REFUND_SUCCEEDED', amount_vnd=refund.amount_vnd, currency=payment.currency, outcome='CONFIRMED')
            refunded = payment.refunds.filter(status='COMPLETED').aggregate(n=Sum('amount_vnd'))['n'] or 0
            payment.status = 'REFUNDED' if refunded == payment.amount_paid_vnd else 'PARTIALLY_REFUNDED'
            payment.save(update_fields=['status', 'updated_at'])
        AuditLog.objects.create(actor=actor, action=f'REFUND_{refund.status}', target_type='Refund', target_id=str(refund.pk),
            metadata_jsonb={'amountVnd': refund.amount_vnd, 'responseCode': str(response.get('vnp_ResponseCode', ''))[:2],
                            'transactionStatus': str(response.get('vnp_TransactionStatus', ''))[:2], 'errorType': error_code})
        return refund


@transaction.atomic
def reconcile_exception_booking(*, actor, booking_id, resolution, reason=''):
    if actor.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        fail('Chỉ quản trị viên mới được đối soát ngoại lệ.', 'FORBIDDEN_ROLE', 403)
    booking, departure, hold = lock_booking(booking_id)
    if booking.status != 'EXCEPTION_RECONCILE':
        fail('Đơn không ở trạng thái chờ đối soát ngoại lệ.', 'INVALID_RECONCILE_STATE')

    if resolution == 'FORCE_CONFIRM':
        if not hold or hold.status not in ('RELEASED', 'EXPIRED'):
            fail('Cần đối soát dữ liệu giữ chỗ trước khi xác nhận.', 'INVENTORY_INCONSISTENCY')
        if hold.departure_id != booking.departure_id or hold.seats != booking.guest_count:
            fail('Dữ liệu giữ chỗ không khớp đơn.', 'INVENTORY_INCONSISTENCY')
        if booking.refunds.exclude(status='REJECTED').exists():
            fail('Đơn đã có yêu cầu hoàn tiền.', 'REFUND_RECONCILIATION_REQUIRED')
        if not departure or departure.status != 'OPEN' or (departure.confirmed_seats + departure.active_hold_seats + booking.guest_count > departure.max_capacity):
            fail('Lịch khởi hành không còn đủ chỗ để xác nhận bổ sung.', 'SOLD_OUT', 409)
        if departure.start_date <= timezone.localdate():
            fail('Lịch khởi hành đã đến hạn.', 'DEPARTURE_CLOSED')
        from apps.booking.pricing import validate_package
        validate_package(departure, booking.package, list(booking.guests.values('age')))
        booking.payments.filter(status='RECONCILE_REQUIRED', amount_paid_vnd__gt=0,
            amount_paid_vnd=F('amount_due_vnd')).update(status='SUCCEEDED')
        required = max(1, int(booking.price_snapshot_jsonb.get('depositAmountVnd', booking.final_amount_vnd)))
        if paid(booking) < required:
            fail('Đơn chưa có giao dịch thanh toán thành công để xác nhận.', 'PAYMENT_REQUIRED', 422)
        departure.confirmed_seats += booking.guest_count
        departure.save(update_fields=['confirmed_seats', 'updated_at'])
        if hold:
            hold.status = 'CONVERTED'
            hold.package = booking.package
            hold.save(update_fields=['status', 'package', 'updated_at'])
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
        release(booking, departure, hold)
        booking.payments.filter(status='RECONCILE_REQUIRED', amount_paid_vnd__gt=0,
            amount_paid_vnd=F('amount_due_vnd')).update(status='SUCCEEDED')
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
