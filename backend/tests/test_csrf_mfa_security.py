from tests.safety_fixtures import create_test_tour
import time

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Destination, Tour, TourStatus
from apps.identity.mfa import _hotp
from apps.identity.models import AuditLog, User, UserRole
from apps.partner.models import Partner, PartnerVerificationStatus


@pytest.mark.django_db
class TestCsrfAndAdminMfaSecurity:
    def test_csrf_enforced_when_cookie_or_header_missing_on_session_mutations(self):
        user = User.objects.create_user(
            email="csrf_user@example.com",
            password="StrongPassword!2026",
            role=UserRole.CUSTOMER,
        )
        partner_user = User.objects.create_user(email="csrf_partner@example.com", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="CSRF Partner",
            tax_code="CSRF-001",
            legal_registration_number="CSRF-GP-1",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(name="Đà Lạt", slug="csrf-da-lat", province="Lâm Đồng")
        tour = create_test_tour(
            partner=partner,
            destination=dest,
            code="CSRF-T1",
            title="Tour CSRF",
            slug="tour-csrf",
            base_price_vnd=1500000,
            status=TourStatus.PUBLISHED,
        )

        # 1. Login without CSRF cookie/header must fail when enforce_csrf_checks=True
        csrf_client = APIClient(enforce_csrf_checks=True)
        bad_login = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": "csrf_user@example.com", "password": "StrongPassword!2026"},
            format="json",
        )
        assert bad_login.status_code == 403

        # 2. Fetch CSRF cookie, then login with X-CSRFToken succeeds
        csrf_res = csrf_client.get("/api/v1/auth/csrf/")
        assert csrf_res.status_code == 200
        token = csrf_res.json()["csrfToken"]
        good_login = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": "csrf_user@example.com", "password": "StrongPassword!2026"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert good_login.status_code == 200
        assert good_login.json()["mfa_verified"] is False

        # 3. Authenticated mutation WITHOUT X-CSRFToken must be rejected (403)
        bad_fav = csrf_client.post("/api/v1/me/favorites/", {"tourId": str(tour.id)}, format="json")
        assert bad_fav.status_code == 403

        # 4. Authenticated mutation WITH valid X-CSRFToken succeeds
        csrf_token_after = csrf_client.cookies["ht_csrf"].value
        good_fav = csrf_client.post(
            "/api/v1/me/favorites/",
            {"tourId": str(tour.id)},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token_after,
        )
        assert good_fav.status_code == 201

    def test_admin_requires_real_totp_mfa_and_rejects_password_only_or_replay(self):
        admin_user = User.objects.create_user(
            email="admin_mfa@example.com",
            password="AdminStrongPassword!2026",
            role=UserRole.ADMIN,
        )
        partner_user = User.objects.create_user(email="mfa_partner@example.com", role=UserRole.PARTNER)
        partner = Partner.objects.create(
            user=partner_user,
            company_name="MFA Partner",
            tax_code="MFA-001",
            legal_registration_number="MFA-GP-1",
            verification_status=PartnerVerificationStatus.VERIFIED,
        )
        dest = Destination.objects.create(name="Sa Pa", slug="mfa-sapa", province="Lào Cai")
        tour = create_test_tour(
            partner=partner,
            destination=dest,
            code="MFA-T1",
            title="Tour MFA",
            slug="tour-mfa",
            base_price_vnd=2000000,
            status=TourStatus.PUBLISHED,
        )

        client = APIClient(enforce_csrf_checks=True)
        token = client.get("/api/v1/auth/csrf/").json()["csrfToken"]

        # Password-only login does NOT set mfa_verified
        login_res = client.post(
            "/api/v1/auth/login/",
            {"email": "admin_mfa@example.com", "password": "AdminStrongPassword!2026"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert login_res.status_code == 200
        assert login_res.json()["mfa_verified"] is False
        token = client.cookies["ht_csrf"].value

        # Admin route MUST reject password-only session with 403 MFA_REQUIRED
        blocked = client.patch(
            f"/api/v1/catalog/admin/tours/{tour.id}/",
            {"base_price_vnd": 2100000},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert blocked.status_code == 403
        assert blocked.json()["code"] == "MFA_REQUIRED"
        assert AuditLog.objects.filter(actor=admin_user, action="MFA_REQUIRED_DENIED").exists()

        # Enroll TOTP and verify invalid code fails
        enroll = client.post("/api/v1/auth/mfa/enroll/", format="json", HTTP_X_CSRFTOKEN=token)
        assert enroll.status_code == 200
        secret = enroll.json()["secret"]
        assert enroll.json()["mfaEnabled"] is False

        bad_verify = client.post(
            "/api/v1/auth/mfa/verify/",
            {"code": "000000"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert bad_verify.status_code == 403

        # Verify valid TOTP code succeeds and unlocks admin route
        valid_code = _hotp(secret, int(time.time() // 30))
        good_verify = client.post(
            "/api/v1/auth/mfa/verify/",
            {"code": valid_code},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert good_verify.status_code == 200
        assert good_verify.json()["mfaVerified"] is True

        # Replaying the exact same TOTP code in the same timestep MUST fail
        replay = client.post(
            "/api/v1/auth/mfa/verify/",
            {"code": valid_code},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert replay.status_code == 403

        allowed = client.patch(
            f"/api/v1/catalog/admin/tours/{tour.id}/",
            {"base_price_vnd": 2250000},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert allowed.status_code == 200
        assert allowed.json()["data"]["basePriceVnd"] == 2250000

    def test_register_enforces_django_password_validators(self):
        client = APIClient()
        weak_res = client.post(
            "/api/v1/auth/register/",
            {"email": "weakpass@example.com", "password": "password123"},
            format="json",
        )
        assert weak_res.status_code == 400
        assert not User.objects.filter(email="weakpass@example.com").exists()
