from datetime import date, timedelta
import uuid
import hashlib
import hmac

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingGuest, BookingStatus
from apps.catalog.models import Destination, SafetyRequirement, Tour, TourPackage, TourStatus
from apps.catalog.safety import publish_tour, verify_destination, verify_safety
from apps.identity.models import User, UserRole
from apps.inventory.models import InventoryHold, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus
from apps.payment.models import Payment, PaymentTransaction, Refund
from apps.payment.services import execute_refund
from config.exceptions import DomainError


@pytest.mark.django_db
class TestPaymentRescheduleReconcileAndRefundExecution:
    def _setup_booking(self):
        admin = User.objects.create_user(email="admin_pay@test.local", role=UserRole.ADMIN, mfa_enabled=True)
        customer = User.objects.create_user(email="cust_pay@test.local", role=UserRole.CUSTOMER)
        partner_user = User.objects.create_user(email="part_pay@test.local", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="Eco Pay Partner",
            tax_code=f"TAX-{uuid.uuid4().hex[:6]}",
            legal_registration_number="GP-PAY-01",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(
            name="Mộc Châu",
            slug=f"moc-chau-{uuid.uuid4().hex[:6]}",
            province="Sơn La",
            latitude="20.840000",
            longitude="104.640000",
        )
        verify_destination(dest, actor=admin, evidence="GPS OK")
        tour = Tour.objects.create(
            partner=partner,
            destination=dest,
            title="Săn Mây Mộc Châu",
            slug=f"moc-chau-{uuid.uuid4().hex[:6]}",
            base_price_vnd=2000000,
            status=TourStatus.DRAFT,
        )
        SafetyRequirement.objects.create(
            tour=tour,
            verified_organizer=True,
            supervisor_ratio="1:8",
            emergency_contact="19009999",
        )
        verify_safety(tour, actor=admin, evidence="Safety OK")
        publish_tour(tour, actor=admin)

        dep1 = TourDeparture.objects.create(
            tour=tour,
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=12),
            max_capacity=10,
            confirmed_seats=2,
        )
        dep2 = TourDeparture.objects.create(
            tour=tour,
            start_date=date.today() + timedelta(days=20),
            end_date=date.today() + timedelta(days=22),
            max_capacity=10,
            confirmed_seats=0,
            price_modifier_vnd=500000,
        )
        pkg = TourPackage.objects.create(tour=tour, code="STD", name="Chuẩn", price_delta_vnd=0)
        hold = InventoryHold.objects.create(
            departure=dep1,
            user=customer,
            seats=2,
            status="CONVERTED",
            expires_at=timezone.now() + timedelta(days=1),
        )
        booking = Booking.objects.create(
            user=customer,
            booking_code=f"HT-R-{uuid.uuid4().hex[:6].upper()}",
            departure=dep1,
            package=pkg,
            hold=hold,
            guest_count=2,
            total_amount_vnd=4000000,
            final_amount_vnd=4000000,
            status=BookingStatus.CONFIRMED,
            price_snapshot_jsonb={"tourTitle": tour.title, "pricingRules": {"childMaxAge": 17}},
        )
        payment = Payment.objects.create(
            booking=booking,
            provider="VNPAY_SANDBOX",
            payment_code=f"PAY-{uuid.uuid4().hex[:8]}",
            amount_due_vnd=4000000,
            amount_paid_vnd=4000000,
            status="SUCCEEDED",
        )
        BookingGuest.objects.bulk_create([
            BookingGuest(booking=booking, full_name='Test Guest One', age=25),
            BookingGuest(booking=booking, full_name='Test Guest Two', age=25),
        ])
        PaymentTransaction.objects.create(
            payment=payment,
            provider_event_id=f"evt-{uuid.uuid4().hex[:8]}",
            event_type="PAYMENT_SUCCEEDED",
            provider_txn_ref="14500011",
            amount_vnd=4000000,
            currency="VND",
            outcome="CONFIRMED",
        )
        return admin, customer, tour, dep1, dep2, booking, payment

    def test_reschedule_booking_moves_inventory_and_cancellation_dates(self):
        _, customer, _, dep1, dep2, booking, _ = self._setup_booking()
        dep2.price_modifier_vnd = 0
        dep2.save(update_fields=['price_modifier_vnd'])
        client = APIClient()
        client.force_authenticate(user=customer)

        res = client.post(
            f"/api/v1/bookings/{booking.id}/reschedule/",
            {"newDepartureId": str(dep2.id), "reason": "Đổi sang cuối tuần sau"},
            format="json",
        )
        assert res.status_code == 200
        assert res.data["newDepartureId"] == str(dep2.id)
        assert res.data["priceDeltaVnd"] == 0

        dep1.refresh_from_db()
        dep2.refresh_from_db()
        booking.refresh_from_db()
        assert dep1.confirmed_seats == 0
        assert dep2.confirmed_seats == 2
        assert booking.departure_id == dep2.id
        assert booking.hold.departure_id == dep2.id
        assert booking.hold.package_id == booking.package_id
        assert booking.price_snapshot_jsonb['startDate'] == dep2.start_date.isoformat()
        assert booking.final_amount_vnd == 4000000
        from apps.payment.services import cancel_booking_by_customer
        cancel_booking_by_customer(user=customer, booking_id=booking.pk)
        dep2.refresh_from_db()
        assert dep2.confirmed_seats == 0

    def test_reschedule_price_change_leaves_booking_and_inventory_unchanged(self):
        _, customer, _, dep1, dep2, booking, _ = self._setup_booking()
        client = APIClient()
        client.force_authenticate(user=customer)
        response = client.post(f'/api/v1/bookings/{booking.pk}/reschedule/',
            {'newDepartureId': str(dep2.pk)}, format='json')
        assert response.status_code == 409
        booking.refresh_from_db()
        dep1.refresh_from_db()
        dep2.refresh_from_db()
        assert booking.departure_id == dep1.pk
        assert booking.hold.departure_id == dep1.pk
        assert (dep1.confirmed_seats, dep2.confirmed_seats) == (2, 0)

    def _refund_context(self):
        admin, customer, _, _, _, booking, payment = self._setup_booking()
        refund = Refund.objects.create(booking=booking, amount_vnd=2000000,
            requested_by=customer, reviewed_by=admin, status='APPROVED')
        return admin, booking, payment, refund

    @staticmethod
    def _signed_response(payload, **overrides):
        response = {
            'vnp_ResponseId': 'provider-response-1', 'vnp_Command': 'refund',
            'vnp_ResponseCode': '00', 'vnp_Message': 'Success',
            'vnp_TmnCode': payload['vnp_TmnCode'], 'vnp_TxnRef': payload['vnp_TxnRef'],
            'vnp_Amount': payload['vnp_Amount'], 'vnp_BankCode': 'NCB',
            'vnp_PayDate': '20261203120000', 'vnp_TransactionNo': '998877',
            'vnp_TransactionType': payload['vnp_TransactionType'],
            'vnp_TransactionStatus': '00', 'vnp_OrderInfo': payload['vnp_OrderInfo'],
        }
        response.update(overrides)
        # Independent protocol fixture, not the implementation's field constant.
        fields = ('vnp_ResponseId', 'vnp_Command', 'vnp_ResponseCode', 'vnp_Message',
            'vnp_TmnCode', 'vnp_TxnRef', 'vnp_Amount', 'vnp_BankCode', 'vnp_PayDate',
            'vnp_TransactionNo', 'vnp_TransactionType', 'vnp_TransactionStatus', 'vnp_OrderInfo')
        raw = '|'.join(str(response.get(k, '')) for k in fields)
        response['vnp_SecureHash'] = hmac.new(b'A' * 32, raw.encode(), hashlib.sha512).hexdigest()
        return response

    @override_settings(VNPAY_TMN_CODE='TESTTMN', VNPAY_HASH_SECRET='A' * 32, VNPAY_RETURN_URL='https://example.test/ret')
    def test_verified_partial_and_full_refund_update_ledger_once(self):
        admin, booking, payment, refund = self._refund_context()
        calls = []

        def transport(url, payload):
            calls.append(payload)
            repeated = execute_refund(actor=admin, refund_id=refund.pk, transport=transport)
            assert repeated.status == 'PROCESSING'
            return self._signed_response(payload)

        result = execute_refund(actor=admin, refund_id=refund.pk, transport=transport)
        assert result.status == 'COMPLETED'
        assert result.provider_refund_ref == '998877'
        payment.refresh_from_db()
        assert payment.status == 'PARTIALLY_REFUNDED'
        assert payment.amount_paid_vnd == 4000000
        assert calls[0]['vnp_RequestId'] == refund.pk.hex
        execute_refund(actor=admin, refund_id=refund.pk, transport=transport)
        assert len(calls) == 1
        assert payment.transactions.filter(event_type='REFUND_SUCCEEDED').count() == 1
        second = Refund.objects.create(booking=booking, amount_vnd=2000000, status='APPROVED')
        execute_refund(actor=admin, refund_id=second.pk,
            transport=lambda url, payload: self._signed_response(payload, vnp_TransactionNo='998878'))
        payment.refresh_from_db()
        assert payment.status == 'REFUNDED'
        third = Refund.objects.create(booking=booking, amount_vnd=1, status='APPROVED')
        with pytest.raises(DomainError):
            execute_refund(actor=admin, refund_id=third.pk, transport=transport)
        assert len(calls) == 1

    @pytest.mark.parametrize('outcome', ['unsigned', 'tampered', 'amount', 'merchant', 'order', 'type',
        'pending', 'bank_processing', 'failed', 'duplicate', 'timeout', 'malformed'])
    @override_settings(VNPAY_TMN_CODE='TESTTMN', VNPAY_HASH_SECRET='A' * 32, VNPAY_RETURN_URL='https://example.test/ret')
    def test_uncertain_refunds_require_reconciliation_without_resending(self, outcome):
        admin, booking, payment, refund = self._refund_context()
        calls = []

        def transport(url, payload):
            calls.append(payload)
            if outcome == 'timeout':
                raise TimeoutError('response lost')
            if outcome == 'malformed':
                return ['invalid']
            changes = {
                'amount': {'vnp_Amount': '1'}, 'merchant': {'vnp_TmnCode': 'OTHER'},
                'order': {'vnp_OrderInfo': 'another refund'}, 'type': {'vnp_TransactionType': '01'},
                'pending': {'vnp_TransactionStatus': '05'}, 'bank_processing': {'vnp_TransactionStatus': '06'},
                'failed': {'vnp_TransactionStatus': '09'}, 'duplicate': {'vnp_ResponseCode': '94'},
            }.get(outcome, {})
            response = self._signed_response(payload, **changes)
            if outcome == 'unsigned':
                response.pop('vnp_SecureHash')
            if outcome == 'tampered':
                response['vnp_TransactionNo'] = '666666'
            return response

        result = execute_refund(actor=admin, refund_id=refund.pk, transport=transport)
        assert result.status == 'RECONCILE_REQUIRED'
        assert not result.provider_refund_ref
        assert result.provider_requested_at is not None
        assert result.payment_id == payment.pk
        execute_refund(actor=admin, refund_id=refund.pk, transport=transport)
        assert len(calls) == 1
        payment.refresh_from_db()
        assert payment.status == 'SUCCEEDED'
        assert not payment.transactions.filter(event_type='REFUND_SUCCEEDED').exists()
        assert not booking.user.notifications.filter(event_type='REFUND_COMPLETED').exists()

    def test_manual_reference_cannot_complete_refund(self):
        admin, _, _, refund = self._refund_context()
        with pytest.raises(DomainError):
            execute_refund(actor=admin, refund_id=refund.pk, provider_refund_ref='made-up')
        refund.refresh_from_db()
        assert refund.status == 'APPROVED'
        assert refund.provider_requested_at is None

    @override_settings(PAYMENT_SANDBOX_ENABLED=False)
    def test_internal_refunds_disabled_outside_local_sandbox(self):
        admin, _, payment, refund = self._refund_context()
        payment.provider = 'INTERNAL_TEST'
        payment.save(update_fields=['provider'])
        with pytest.raises(DomainError):
            execute_refund(actor=admin, refund_id=refund.pk)
        refund.refresh_from_db()
        assert refund.status == 'APPROVED'

    @pytest.mark.django_db(transaction=True)
    @override_settings(VNPAY_TMN_CODE='TESTTMN', VNPAY_HASH_SECRET='A' * 32, VNPAY_RETURN_URL='https://example.test/ret')
    def test_refund_claim_survives_worker_crash_and_is_visible_to_other_connections(self):
        from concurrent.futures import ThreadPoolExecutor
        from django.db import connection, connections
        admin, _, _, refund = self._refund_context()

        def read_committed_claim():
            try:
                return Refund.objects.get(pk=refund.pk).status
            finally:
                connections.close_all()

        def crash_after_send(url, payload):
            assert not connection.in_atomic_block
            with ThreadPoolExecutor(max_workers=1) as executor:
                assert executor.submit(read_committed_claim).result(timeout=10) == 'PROCESSING'
            raise RuntimeError('worker terminated after sending request')

        with pytest.raises(RuntimeError):
            execute_refund(actor=admin, refund_id=refund.pk, transport=crash_after_send)
        refund.refresh_from_db()
        assert refund.status == 'PROCESSING'
        assert refund.provider_requested_at is not None
        result = execute_refund(actor=admin, refund_id=refund.pk,
            transport=lambda *args: pytest.fail('must not resend after an uncertain crash'))
        assert result.status == 'PROCESSING'

    def test_reconcile_exception_booking_force_confirm_and_refund(self):
        admin, _, _, dep1, _, booking, payment = self._setup_booking()
        dep1.confirmed_seats = 0
        dep1.save(update_fields=["confirmed_seats"])
        booking.status = BookingStatus.EXCEPTION_RECONCILE
        booking.save(update_fields=["status"])
        payment.status = "RECONCILE_REQUIRED"
        payment.save(update_fields=["status"])
        booking.hold.status = 'RELEASED'
        booking.hold.save(update_fields=['status'])

        client = APIClient()
        client.force_authenticate(user=admin)
        sess = client.session
        sess["mfa_verified"] = True
        sess.save()

        # Force confirm when capacity is available
        res = client.post(
            f"/api/v1/payments/bookings/{booking.id}/reconcile/",
            {"resolution": "FORCE_CONFIRM", "reason": "Còn chỗ sau kiểm tra"},
            format="json",
        )
        assert res.status_code == 200
        assert res.data["bookingStatus"] == BookingStatus.CONFIRMED
        dep1.refresh_from_db()
        assert dep1.confirmed_seats == 2

        # Create refund path when booking is in EXCEPTION_RECONCILE
        booking.status = BookingStatus.EXCEPTION_RECONCILE
        booking.save(update_fields=["status"])
        res2 = client.post(
            f"/api/v1/payments/bookings/{booking.id}/reconcile/",
            {"resolution": "CREATE_REFUND", "reason": "Hết chỗ, hoàn tiền"},
            format="json",
        )
        assert res2.status_code == 200
        assert res2.data["bookingStatus"] == BookingStatus.CANCELLED
        assert res2.data["refundId"] is not None
        dep1.refresh_from_db()
        booking.hold.refresh_from_db()
        assert dep1.confirmed_seats == 0
        assert booking.hold.status == 'RELEASED'
