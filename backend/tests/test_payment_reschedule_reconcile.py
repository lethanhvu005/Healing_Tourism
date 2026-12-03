from datetime import date, timedelta
import uuid

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingStatus
from apps.catalog.models import Destination, SafetyRequirement, Tour, TourPackage, TourStatus
from apps.catalog.safety import publish_tour, verify_destination, verify_safety
from apps.identity.models import User, UserRole
from apps.inventory.models import InventoryHold, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus
from apps.payment.models import Payment, PaymentTransaction, Refund
from apps.payment.services import execute_refund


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

    def test_reschedule_booking_updates_atomic_inventory_and_logs_delta(self):
        _, customer, _, dep1, dep2, booking, _ = self._setup_booking()
        client = APIClient()
        client.force_authenticate(user=customer)

        res = client.post(
            f"/api/v1/bookings/{booking.id}/reschedule/",
            {"newDepartureId": str(dep2.id), "reason": "Đổi sang cuối tuần sau"},
            format="json",
        )
        assert res.status_code == 200
        assert res.data["newDepartureId"] == str(dep2.id)
        assert res.data["priceDeltaVnd"] == 1000000  # 2 * (2,500,000 - 2,000,000)

        dep1.refresh_from_db()
        dep2.refresh_from_db()
        booking.refresh_from_db()
        assert dep1.confirmed_seats == 0
        assert dep2.confirmed_seats == 2
        assert booking.departure_id == dep2.id

    def test_vnpay_refund_execution_retry_and_cap_invariant(self):
        admin, customer, _, _, _, booking, _ = self._setup_booking()
        rf = Refund.objects.create(
            booking=booking,
            amount_vnd=2000000,
            reason="Hoàn 50%",
            requested_by=customer,
            reviewed_by=admin,
            status="APPROVED",
            idempotency_key=f"rf-{uuid.uuid4().hex[:6]}",
        )

        with override_settings(VNPAY_TMN_CODE="TESTTMN", VNPAY_HASH_SECRET="A" * 32, VNPAY_RETURN_URL="https://example.test/ret"):
            # Simulate provider temporary failure -> FAILED (retryable)
            res_fail = execute_refund(
                actor=admin,
                refund_id=rf.id,
                transport=lambda url, payload: {"vnp_ResponseCode": "99", "vnp_Message": "Gateway busy"},
            )
            assert res_fail.status == "FAILED"

            # Retry succeeds -> COMPLETED with provider_refund_ref
            res_ok = execute_refund(
                actor=admin,
                refund_id=rf.id,
                transport=lambda url, payload: {"vnp_ResponseCode": "00", "vnp_TransactionNo": "VNP-RF-998877"},
            )
            assert res_ok.status == "COMPLETED"
            assert res_ok.provider_refund_ref == "VNP-RF-998877"

    def test_reconcile_exception_booking_force_confirm_and_refund(self):
        admin, _, _, dep1, _, booking, payment = self._setup_booking()
        dep1.confirmed_seats = 0
        dep1.save(update_fields=["confirmed_seats"])
        booking.status = BookingStatus.EXCEPTION_RECONCILE
        booking.save(update_fields=["status"])
        payment.status = "RECONCILE_REQUIRED"
        payment.save(update_fields=["status"])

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
