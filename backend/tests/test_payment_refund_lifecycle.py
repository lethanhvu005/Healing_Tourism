import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from urllib.parse import urlparse, parse_qs
import pytest
from django.db import connections
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from apps.booking.models import Booking
from apps.booking.services import release_expired_holds
from apps.identity.models import User, UserRole
from apps.inventory.models import InventoryHold
from apps.payment.models import Payment, PaymentTransaction, Refund, NotificationOutbox
from apps.payment.services import sign_sandbox_webhook_payload, record_payment_event, create_or_approve_refund
from apps.payment.vnpay import sign
from tests.test_checkout_recovery_and_worker import booking_context, hold


@pytest.fixture
def payment_context(booking_context):
    user, departure, payload, client = booking_context
    result = hold(client, payload)
    assert result.status_code == 201, result.json()
    booking = Booking.objects.get()
    response = client.post('/api/v1/payments/initiate/', {'bookingId': str(booking.pk)}, format='json', HTTP_IDEMPOTENCY_KEY='payment-attempt')
    assert response.status_code == 201, response.json()
    payment = Payment.objects.get()
    data = dict(event_id='event-success', payment_code=payment.payment_code, booking_code=booking.booking_code,
        merchant_id='HEALING_TOURISM_VN', currency='VND', amount_vnd=payment.amount_due_vnd,
        event_type='PAYMENT_SUCCEEDED', provider_txn_ref='synthetic-txn')
    return user, departure, booking, payment, data, client


def webhook(data, signature=None):
    raw = json.dumps(data).encode()
    return APIClient().post('/api/v1/payments/webhooks/sandbox/', raw, content_type='application/json',
        HTTP_X_PAYMENT_SIGNATURE=signature or sign_sandbox_webhook_payload(raw))


def test_failed_then_success_and_reordered_duplicate_do_not_downgrade(payment_context):
    _, dep, booking, payment, data, _ = payment_context
    assert webhook(data, 'invalid').status_code == 401
    assert webhook({**data, 'event_id': 'failure', 'event_type': 'PAYMENT_FAILED'}).json()['paymentStatus'] == 'FAILED'
    assert webhook(data).json()['bookingStatus'] == 'CONFIRMED'
    assert webhook(data).json()['duplicate']
    assert webhook({**data, 'event_id': 'reordered', 'event_type': 'PAYMENT_FAILED'}).json()['paymentStatus'] == 'SUCCEEDED'
    dep.refresh_from_db()
    assert dep.confirmed_seats == 1 and dep.active_hold_seats == 0
    assert sorted(NotificationOutbox.objects.values_list('event_type', flat=True)) == ['BOOKING_CONFIRMED', 'BOOKING_CREATED', 'PAYMENT_CONFIRMED']
    assert webhook({**data, 'amount_vnd': 1}).status_code == 409


@pytest.mark.parametrize('changes', [{'amount_vnd': 1}, {'currency': 'USD'}, {'merchant_id': 'wrong'}, {'booking_code': 'wrong'}])
def test_mismatch_reconciles_and_releases_inventory_without_blocking_expiry(payment_context, changes):
    _, dep, _, _, data, _ = payment_context
    assert webhook({**data, **changes}).json()['bookingStatus'] == 'EXCEPTION_RECONCILE'
    dep.refresh_from_db()
    assert dep.confirmed_seats == dep.active_hold_seats == 0
    assert release_expired_holds() == 0


def test_expiry_racing_callback_is_safe_and_concurrent_duplicate_processed_once(payment_context):
    _, dep, booking, payment, data, _ = payment_context
    InventoryHold.objects.filter(pk=booking.hold_id).update(expires_at=timezone.now()-timedelta(seconds=1))
    barrier = Barrier(3)
    def run(index):
        try:
            barrier.wait(timeout=5)
            return release_expired_holds() if index == 0 else record_payment_event(data, provider='INTERNAL_TEST')
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run, range(3)))
    assert sorted(r['duplicate'] for r in results[1:]) == [False, True]
    assert PaymentTransaction.objects.count() == 1
    dep.refresh_from_db()
    assert dep.confirmed_seats == dep.active_hold_seats == 0
    booking.refresh_from_db()
    assert booking.status == 'EXCEPTION_RECONCILE'


def test_cancel_policy_snapshot_refund_cap_and_no_fake_completion(payment_context):
    user, dep, booking, payment, data, client = payment_context
    assert webhook(data).status_code == 200
    booking.policy_snapshot_jsonb['cancellationTiers'] = [{'minDaysBefore': 7, 'refundPercent': 50}]
    booking.save(update_fields=['policy_snapshot_jsonb'])
    response = client.post(f'/api/v1/bookings/{booking.pk}/cancel/', {'reason': 'Synthetic cancel'}, format='json')
    assert response.status_code == 200 and response.json()['expectedRefundVnd'] == 500000
    refund = Refund.objects.get()
    assert refund.status == 'REQUESTED' and not refund.provider_refund_ref
    actor = User.objects.create_user(email='refund-reviewer@example.test', role=UserRole.STAFF)
    other = create_or_approve_refund(actor=actor, booking_id=booking.pk, amount_vnd=500000, approve_immediately=True, idempotency_key='staff-1')
    assert other.status == 'APPROVED' and not other.provider_refund_ref
    assert create_or_approve_refund(actor=actor, booking_id=booking.pk, amount_vnd=500000, approve_immediately=True, idempotency_key='staff-1').pk == other.pk
    from config.exceptions import DomainError
    with pytest.raises(DomainError, match='Vượt'):
        create_or_approve_refund(actor=actor, booking_id=booking.pk, amount_vnd=1, idempotency_key='staff-2')
    dep.refresh_from_db()
    assert dep.confirmed_seats == 0 and InventoryHold.objects.get().status == 'RELEASED'


@pytest.mark.parametrize('payload', [[], {}, {'event_id': 'x'}, {'amount_vnd': 'bad'}])
def test_invalid_signed_payload_is_a_client_error(payment_context, payload):
    assert webhook(payload).status_code == 400


def test_internal_simulation_is_off_when_disabled(payment_context):
    with override_settings(PAYMENT_SANDBOX_ENABLED=False):
        assert webhook(payment_context[4]).status_code == 403


@override_settings(VNPAY_TMN_CODE='TESTCODE', VNPAY_HASH_SECRET='synthetic-vnpay-key', VNPAY_RETURN_URL='http://testserver/api/v1/payments/vnpay/return/')
def test_vnpay_signed_url_return_is_readonly_and_ipn_confirms(booking_context):
    user, dep, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    booking = Booking.objects.get()
    booking.price_snapshot_jsonb['depositAmountVnd'] = 300000
    booking.save(update_fields=['price_snapshot_jsonb'])
    from apps.payment.services import initiate_sandbox_payment
    initiate_sandbox_payment(user=user, booking_id=booking.pk, pay_deposit=True, idempotency_key='vnp-attempt')
    response = client.post('/api/v1/payments/initiate/', {'bookingId': str(booking.pk), 'payDeposit': True}, format='json', HTTP_IDEMPOTENCY_KEY='vnp-attempt')
    assert response.status_code == 201, response.json()
    payment = Payment.objects.get()
    assert payment.provider == 'VNPAY_SANDBOX' and payment.amount_due_vnd == 300000
    url = response.json()['checkoutUrl']
    assert urlparse(url).netloc == 'sandbox.vnpayment.vn'
    params = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    assert params['vnp_Amount'] == '30000000' and params['vnp_SecureHash'] == sign(params)
    callback = dict(vnp_TmnCode='TESTCODE', vnp_TxnRef=payment.payment_code, vnp_OrderInfo=booking.booking_code,
        vnp_Amount='30000000', vnp_ResponseCode='00', vnp_TransactionStatus='00', vnp_TransactionNo='123456')
    callback['vnp_SecureHash'] = sign(callback)
    browser_return = APIClient().get('/api/v1/payments/vnpay/return/', callback)
    assert browser_return.status_code == 302
    booking.refresh_from_db()
    assert booking.status == 'PENDING_PAYMENT'
    assert APIClient().get('/api/v1/payments/vnpay/ipn/', {**callback, 'vnp_Amount': '10000'}).json()['RspCode'] == '97'
    assert APIClient().get('/api/v1/payments/vnpay/ipn/', callback).json()['RspCode'] == '00'
    assert APIClient().get('/api/v1/payments/vnpay/ipn/', callback).json()['RspCode'] == '02'
    booking.refresh_from_db()
    assert booking.status == 'CONFIRMED'
