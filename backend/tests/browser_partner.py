"""Synthetic partner browser fixtures; refuse ordinary application databases."""
import json
import os
import sys
import uuid

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.test"
import django

django.setup()
from django.conf import settings
from apps.catalog.models import Destination, Tour, TourStatus
from apps.identity.models import User, UserRole
from apps.partner.models import Partner, PartnerVerificationStatus

assert "test" in settings.DATABASES["default"]["NAME"] or "e2e" in settings.DATABASES["default"]["NAME"]

mode = sys.argv[1]
suffix = uuid.uuid4().hex[:8]
if mode == "CUSTOMER":
    email = f"partner-e2e-cust-{suffix}@example.test"
    User.objects.create_user(email=email, password="SyntheticPartner!2098", role=UserRole.CUSTOMER)
    print(json.dumps({"email": email}))
else:
    user_a = User.objects.create_user(
        email=f"partner-e2e-a-{suffix}@example.test",
        password="SyntheticPartner!2098",
        role=UserRole.PARTNER,
    )
    user_b = User.objects.create_user(
        email=f"partner-e2e-b-{suffix}@example.test",
        password="SyntheticPartner!2098",
        role=UserRole.PARTNER,
    )
    partner_a = Partner.objects.create(
        user=user_a,
        company_name=f"E2E Partner A {suffix}",
        tax_code=f"E2E-TAX-A-{suffix}",
        legal_registration_number=f"E2E-GP-A-{suffix}",
        verification_status=PartnerVerificationStatus.VERIFIED,
    )
    partner_b = Partner.objects.create(
        user=user_b,
        company_name=f"E2E Partner B {suffix}",
        tax_code=f"E2E-TAX-B-{suffix}",
        legal_registration_number=f"E2E-GP-B-{suffix}",
        verification_status=PartnerVerificationStatus.VERIFIED,
    )
    dest = Destination.objects.first() or Destination.objects.create(
        name="Đà Lạt E2E",
        slug=f"da-lat-e2e-{suffix}",
        province="Lâm Đồng",
        is_demo_data=True,
    )
    tour_b = Tour.objects.create(
        partner=partner_b,
        destination=dest,
        title=f"Secret Partner B Tour {suffix}",
        slug=f"secret-partner-b-{suffix}",
        base_price_vnd=2500000,
        status=TourStatus.DRAFT,
    )
    print(json.dumps({"email": user_a.email, "partnerBTourId": str(tour_b.id)}))
