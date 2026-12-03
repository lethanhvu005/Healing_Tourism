from datetime import date, timedelta
import uuid

import pytest
from django.test import override_settings
from rest_framework.test import APIClient

from apps.booking.models import Booking, BookingStatus
from apps.catalog.models import Destination, SafetyRequirement, Tour, TourPackage, TourStatus
from apps.catalog.safety import publish_tour, verify_destination, verify_safety
from apps.content.models import Review
from apps.identity.models import AuditLog, User, UserRole
from apps.inventory.models import TourDeparture
from apps.partner.models import Partner, PartnerSettlement, PartnerVerificationStatus, SettlementStatus
from apps.payment.models import Payment, PaymentTransaction


@pytest.mark.django_db
class TestPartnerPortalAndTenantIsolation:
    def _setup_partners(self):
        admin = User.objects.create_user(email="admin_p@test.local", role=UserRole.ADMIN, mfa_enabled=True)
        user_a = User.objects.create_user(email="partner_a@test.local", role=UserRole.PARTNER)
        user_b = User.objects.create_user(email="partner_b@test.local", role=UserRole.PARTNER)
        customer = User.objects.create_user(email="cust_p@test.local", role=UserRole.CUSTOMER)

        partner_a = Partner.objects.create(
            user=user_a,
            company_name="Partner Alpha",
            tax_code="TAX-ALPHA-001",
            legal_registration_number="GP-ALPHA-01",
            verification_status=PartnerVerificationStatus.VERIFIED,
            commission_rate_bps=1000,
        )
        partner_b = Partner.objects.create(
            user=user_b,
            company_name="Partner Beta",
            tax_code="TAX-BETA-002",
            legal_registration_number="GP-BETA-02",
            verification_status=PartnerVerificationStatus.VERIFIED,
            commission_rate_bps=1200,
        )
        dest = Destination.objects.create(
            name="Đà Lạt",
            slug=f"da-lat-{uuid.uuid4().hex[:6]}",
            province="Lâm Đồng",
            latitude="11.940400",
            longitude="108.458300",
        )
        verify_destination(dest, actor=admin, evidence="Verified coordinates")

        tour_a = Tour.objects.create(
            partner=partner_a,
            destination=dest,
            title="Tour Alpha",
            slug=f"tour-alpha-{uuid.uuid4().hex[:6]}",
            base_price_vnd=2000000,
            status=TourStatus.DRAFT,
        )
        SafetyRequirement.objects.create(
            tour=tour_a,
            verified_organizer=True,
            supervisor_ratio="1:8",
            emergency_contact="19001111",
        )
        verify_safety(tour_a, actor=admin, evidence="Safety ok")
        publish_tour(tour_a, actor=admin)

        tour_b = Tour.objects.create(
            partner=partner_b,
            destination=dest,
            title="Tour Beta",
            slug=f"tour-beta-{uuid.uuid4().hex[:6]}",
            base_price_vnd=3000000,
            status=TourStatus.DRAFT,
        )
        SafetyRequirement.objects.create(
            tour=tour_b,
            verified_organizer=True,
            supervisor_ratio="1:8",
            emergency_contact="19002222",
        )
        verify_safety(tour_b, actor=admin, evidence="Safety ok B")
        publish_tour(tour_b, actor=admin)

        dep_a = TourDeparture.objects.create(
            tour=tour_a,
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=12),
            max_capacity=10,
            confirmed_seats=2,
        )
        dep_b = TourDeparture.objects.create(
            tour=tour_b,
            start_date=date.today() + timedelta(days=15),
            end_date=date.today() + timedelta(days=17),
            max_capacity=10,
            confirmed_seats=1,
        )
        pkg_a = TourPackage.objects.create(tour=tour_a, code="STD", name="Chuẩn", price_delta_vnd=0)
        pkg_b = TourPackage.objects.create(tour=tour_b, code="STD", name="Chuẩn", price_delta_vnd=0)

        booking_a = Booking.objects.create(
            user=customer,
            booking_code=f"HT-A-{uuid.uuid4().hex[:6].upper()}",
            departure=dep_a,
            package=pkg_a,
            guest_count=2,
            final_amount_vnd=4000000,
            status=BookingStatus.CONFIRMED,
            price_snapshot_jsonb={"tourTitle": tour_a.title},
        )
        booking_b = Booking.objects.create(
            user=customer,
            booking_code=f"HT-B-{uuid.uuid4().hex[:6].upper()}",
            departure=dep_b,
            package=pkg_b,
            guest_count=1,
            final_amount_vnd=3000000,
            status=BookingStatus.CONFIRMED,
            price_snapshot_jsonb={"tourTitle": tour_b.title},
        )
        pay_a = Payment.objects.create(
            booking=booking_a,
            payment_code=f"PAY-A-{uuid.uuid4().hex[:8]}",
            amount_due_vnd=4000000,
            amount_paid_vnd=4000000,
            status="SUCCEEDED",
        )
        PaymentTransaction.objects.create(
            payment=pay_a,
            provider_event_id=f"evt-a-{uuid.uuid4().hex[:8]}",
            event_type="PAYMENT_SUCCEEDED",
            amount_vnd=4000000,
            currency="VND",
            outcome="CONFIRMED",
        )
        return admin, user_a, user_b, customer, partner_a, partner_b, dest, tour_a, tour_b, dep_a, dep_b, booking_a, booking_b

    def test_tc11_cross_tenant_isolation_and_audit(self):
        _, user_a, _, customer, _, _, _, _, tour_b, _, dep_b, _, booking_b = self._setup_partners()
        client = APIClient()

        # Customer blocked from /api/v1/partner/
        client.force_authenticate(user=customer)
        assert client.get("/api/v1/partner/tours/").status_code == 403

        # Partner A cannot read or edit Partner B's tour, departure, or booking
        client.force_authenticate(user=user_a)
        res_tour = client.get(f"/api/v1/partner/tours/{tour_b.id}/")
        assert res_tour.status_code == 403
        res_tour_patch = client.patch(f"/api/v1/partner/tours/{tour_b.id}/", {"title": "Hijacked"}, format="json")
        assert res_tour_patch.status_code == 403
        res_dep = client.patch(f"/api/v1/partner/departures/{dep_b.id}/", {"maxCapacity": 5}, format="json")
        assert res_dep.status_code == 403
        res_bk = client.get(f"/api/v1/partner/bookings/{booking_b.id}/")
        assert res_bk.status_code == 403
        assert AuditLog.objects.filter(action="CROSS_TENANT_TOUR_ACCESS_BLOCKED").exists()
        assert AuditLog.objects.filter(action="CROSS_TENANT_BOOKING_ACCESS_BLOCKED").exists()

    def test_partner_lifecycle_moderation_settlement_and_review_reply(self):
        admin, user_a, _, customer, partner_a, _, dest, tour_a, _, dep_a, _, booking_a, _ = self._setup_partners()
        client = APIClient()
        client.force_authenticate(user=user_a)

        # Create draft tour -> submit for review (cannot self-publish)
        res_create = client.post(
            "/api/v1/partner/tours/",
            {"destinationId": str(dest.id), "title": "Rừng Thông Sáng Sớm", "basePriceVnd": 1800000},
            format="json",
        )
        assert res_create.status_code == 201
        new_tour_id = res_create.data["id"]
        assert res_create.data["status"] == TourStatus.DRAFT

        res_pub = client.patch(f"/api/v1/partner/tours/{new_tour_id}/", {"status": "PUBLISHED"}, format="json")
        assert res_pub.status_code == 403

        res_submit = client.patch(f"/api/v1/partner/tours/{new_tour_id}/", {"status": "PENDING_REVIEW"}, format="json")
        assert res_submit.status_code == 200
        assert res_submit.data["status"] == TourStatus.PENDING_REVIEW

        # Departure capacity guard: cannot reduce below confirmed_seats (2)
        res_cap_fail = client.patch(f"/api/v1/partner/departures/{dep_a.id}/", {"maxCapacity": 1}, format="json")
        assert res_cap_fail.status_code == 422

        # Review reply
        rv = Review.objects.create(tour=tour_a, booking=booking_a, user=customer, rating=5, comment="Tuyệt vời", status="PUBLISHED")
        res_reply = client.post(f"/api/v1/partner/reviews/{rv.id}/reply/", {"replyText": "Cảm ơn bạn!"}, format="json")
        assert res_reply.status_code == 200
        assert res_reply.data["partnerReply"] == "Cảm ơn bạn!"

        # Summary & Settlement request from ledger (4,000,000 gross, 10% commission = 400,000, net = 3,600,000)
        res_sum = client.get("/api/v1/partner/summary/")
        assert res_sum.status_code == 200
        assert res_sum.data["grossReceivedVnd"] == 4000000
        assert res_sum.data["commissionAmountVnd"] == 400000
        assert res_sum.data["netPayableVnd"] == 3600000

        today = date.today()
        res_settle = client.post(
            "/api/v1/partner/settlements/",
            {"periodStart": (today - timedelta(days=1)).isoformat(), "periodEnd": (today + timedelta(days=1)).isoformat()},
            format="json",
        )
        assert res_settle.status_code == 201
        settlement_id = res_settle.data["id"]
        assert res_settle.data["status"] == SettlementStatus.PENDING_APPROVAL

        # Overlapping settlement rejected
        res_overlap = client.post(
            "/api/v1/partner/settlements/",
            {"periodStart": today.isoformat(), "periodEnd": today.isoformat()},
            format="json",
        )
        assert res_overlap.status_code == 409

        # Admin MFA required for settlement approval & partner verify
        client.force_authenticate(user=admin)
        assert client.patch(f"/api/v1/partner/admin/settlements/{settlement_id}/", {"action": "APPROVE"}, format="json").status_code == 403

        sess = client.session
        sess["mfa_verified"] = True
        sess.save()
        res_app = client.patch(f"/api/v1/partner/admin/settlements/{settlement_id}/", {"action": "APPROVE"}, format="json")
        assert res_app.status_code == 200
        assert res_app.data["status"] == SettlementStatus.APPROVED
        res_paid = client.patch(f"/api/v1/partner/admin/settlements/{settlement_id}/", {"action": "MARK_PAID"}, format="json")
        assert res_paid.status_code == 200
        assert res_paid.data["status"] == SettlementStatus.PAID

        # Editing sensitive profile puts partner back to PENDING
        client.force_authenticate(user=user_a)
        res_prof = client.patch("/api/v1/partner/profile/", {"taxCode": "TAX-NEW-999"}, format="json")
        assert res_prof.status_code == 200
        assert res_prof.data["verificationStatus"] == PartnerVerificationStatus.PENDING
