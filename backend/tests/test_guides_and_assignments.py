from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Activity, Destination
from apps.identity.models import AuditLog, User, UserRole
from apps.inventory.models import DepartureGuide, DepartureGuideStatus, TourDeparture
from apps.partner.models import (
    GuideCertification,
    GuideProfile,
    GuideReview,
    GuideReviewStatus,
    GuideSpecialty,
    GuideVerificationStatus,
    Partner,
    PartnerVerificationStatus,
)
from tests.safety_fixtures import create_test_tour


def _mfa_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    session = client.session
    session["mfa_verified"] = True
    session.save()
    return client


@pytest.fixture
def guide_fixtures(db):
    p1_user = User.objects.create_user(email="guide-partner-1@example.test", role=UserRole.PARTNER)
    p2_user = User.objects.create_user(email="guide-partner-2@example.test", role=UserRole.PARTNER)
    admin_user = User.objects.create_user(email="guide-admin@example.test", role=UserRole.ADMIN)
    cust_user = User.objects.create_user(email="guide-customer@example.test", role=UserRole.CUSTOMER)

    partner1 = Partner.objects.create(
        user=p1_user,
        company_name="Rung Thong Partner",
        tax_code="GP-TAX-001",
        verification_status=PartnerVerificationStatus.VERIFIED,
    )
    partner2 = Partner.objects.create(
        user=p2_user,
        company_name="Bien Xanh Partner",
        tax_code="GP-TAX-002",
        verification_status=PartnerVerificationStatus.VERIFIED,
    )

    dest = Destination.objects.create(name="Hồ Tuyền Lâm", slug="ho-tuyen-lam-test", province="Đà Lạt, Lâm Đồng")
    act = Activity.objects.create(name="Tắm rừng", slug="tam-rung-test")

    tour1 = create_test_tour(
        partner=partner1,
        destination=dest,
        title="Hành trình Rừng Thông 3N2Đ",
        slug="hanh-trinh-rung-thong-3n2d",
        status="PUBLISHED",
        base_price_vnd=3200000,
        duration_days=3,
    )
    tour1.activities.add(act)

    tour2 = create_test_tour(
        partner=partner1,
        destination=dest,
        title="Thiền Sáng Đà Lạt 2N1Đ",
        slug="thien-sang-da-lat-2n1d",
        status="PUBLISHED",
        base_price_vnd=2400000,
        duration_days=2,
    )
    tour2.activities.add(act)

    tour_p2 = create_test_tour(
        partner=partner2,
        destination=dest,
        title="Tour Đối Tác Khác 2N1Đ",
        slug="tour-doi-tac-khac-2n1d",
        status="PUBLISHED",
        base_price_vnd=2100000,
        duration_days=2,
    )

    base_day = timezone.localdate() + timedelta(days=15)
    dep1 = TourDeparture.objects.create(
        tour=tour1, start_date=base_day, end_date=base_day + timedelta(days=2), max_capacity=12
    )
    dep_overlap = TourDeparture.objects.create(
        tour=tour2, start_date=base_day + timedelta(days=1), end_date=base_day + timedelta(days=3), max_capacity=10
    )
    dep_non_overlap = TourDeparture.objects.create(
        tour=tour2, start_date=base_day + timedelta(days=5), end_date=base_day + timedelta(days=6), max_capacity=10
    )
    dep_p2 = TourDeparture.objects.create(
        tour=tour_p2, start_date=base_day + timedelta(days=10), end_date=base_day + timedelta(days=11), max_capacity=10
    )

    spec = GuideSpecialty.objects.create(name="Tắm rừng", slug="forest-bathing-test")
    guide1 = GuideProfile.objects.create(
        partner=partner1,
        slug="nguyen-minh-an-test",
        full_name="Nguyễn Minh An",
        title="Chuyên gia Tắm rừng",
        short_bio="8 năm dẫn đoàn sinh thái Đà Lạt",
        operating_regions=["Đà Lạt, Lâm Đồng"],
        languages=["Tiếng Việt", "English"],
        experience_years=8,
        rating_avg="4.90",
        review_count=12,
        verification_status=GuideVerificationStatus.VERIFIED,
        is_active=True,
        private_phone="0909888777",
        private_id_number="079099988877",
    )
    guide1.specialties.add(spec)
    GuideCertification.objects.create(
        guide=guide1, name="Chứng chỉ HDV Quốc tế", issuer="Tổng cục Du lịch", issued_year=2020, is_public=True
    )
    GuideCertification.objects.create(
        guide=guide1, name="Hồ sơ CCCD nội bộ", issuer="Nội bộ", issued_year=2024, is_public=False
    )
    GuideReview.objects.create(
        guide=guide1, user=cust_user, rating=5, comment="Rất tận tâm", status=GuideReviewStatus.PUBLISHED
    )
    GuideReview.objects.create(
        guide=guide1, user=cust_user, rating=1, comment="Ẩn nội bộ", status=GuideReviewStatus.HIDDEN
    )

    suspended_guide = GuideProfile.objects.create(
        partner=partner1,
        slug="suspended-guide-test",
        full_name="Hướng Dẫn Viên Tạm Ngưng",
        verification_status=GuideVerificationStatus.SUSPENDED,
        is_active=True,
    )

    guide_p2 = GuideProfile.objects.create(
        partner=partner2,
        slug="partner2-guide-test",
        full_name="Trần Đối Tác Hai",
        verification_status=GuideVerificationStatus.VERIFIED,
        is_active=True,
    )

    return {
        "p1_user": p1_user,
        "p2_user": p2_user,
        "admin_user": admin_user,
        "cust_user": cust_user,
        "partner1": partner1,
        "partner2": partner2,
        "tour1": tour1,
        "dep1": dep1,
        "dep_overlap": dep_overlap,
        "dep_non_overlap": dep_non_overlap,
        "dep_p2": dep_p2,
        "guide1": guide1,
        "suspended_guide": suspended_guide,
        "guide_p2": guide_p2,
    }


@pytest.mark.django_db
def test_public_guides_list_detail_hides_private_fields_and_suspended(guide_fixtures):
    client = APIClient()

    res = client.get("/api/v1/guides/", {"q": "da lat", "specialty": "forest-bathing-test"})
    assert res.status_code == 200
    slugs = [g["slug"] for g in res.data["data"]]
    assert "nguyen-minh-an-test" in slugs
    assert "suspended-guide-test" not in slugs

    # Verify private fields never leaked in list
    for item in res.data["data"]:
        assert "privatePhone" not in item
        assert "private_phone" not in item
        assert "privateIdNumber" not in item
        assert "private_id_number" not in item

    detail = client.get("/api/v1/guides/nguyen-minh-an-test/")
    assert detail.status_code == 200
    payload = detail.data["data"]
    assert "privatePhone" not in payload
    assert "privateIdNumber" not in payload
    assert "0909888777" not in str(payload)
    assert "079099988877" not in str(payload)
    # Only public certification exposed
    cert_names = [c["name"] for c in payload["certifications"]]
    assert cert_names == ["Chứng chỉ HDV Quốc tế"]
    # Only published reviews exposed
    assert len(payload["reviews"]) == 1
    assert payload["reviews"][0]["comment"] == "Rất tận tâm"

    # Suspended guide detail returns 404
    assert client.get("/api/v1/guides/suspended-guide-test/").status_code == 404


@pytest.mark.django_db
def test_departure_guide_assignment_overlap_tenant_isolation_and_tour_detail(guide_fixtures):
    p1_client = APIClient()
    p1_client.force_authenticate(user=guide_fixtures["p1_user"])

    p2_client = APIClient()
    p2_client.force_authenticate(user=guide_fixtures["p2_user"])

    # Admin without MFA is denied 403
    admin_no_mfa = APIClient()
    admin_no_mfa.force_authenticate(user=guide_fixtures["admin_user"])
    res_no_mfa = admin_no_mfa.post(
        f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "LEAD"},
        format="json",
    )
    assert res_no_mfa.status_code == 403
    assert res_no_mfa.data["code"] == "MFA_REQUIRED"

    # Partner 1 assigns own guide to own departure -> 201
    res_assign = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "LEAD"},
        format="json",
    )
    assert res_assign.status_code == 201, res_assign.data
    assignment_id = res_assign.data["assignmentId"]
    assert AuditLog.objects.filter(action="DEPARTURE_GUIDE_ASSIGNED", target_id=assignment_id).exists()

    # Duplicate assignment on same departure -> 409
    res_dup = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "PRIMARY"},
        format="json",
    )
    assert res_dup.status_code == 409
    assert res_dup.data["code"] == "GUIDE_ALREADY_ASSIGNED"

    # Overlapping departure dates -> 409
    res_overlap = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep_overlap'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "LEAD"},
        format="json",
    )
    assert res_overlap.status_code == 409
    assert res_overlap.data["code"] == "GUIDE_SCHEDULE_OVERLAP"

    # Non-overlapping departure dates -> 201
    res_non_overlap = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep_non_overlap'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "LEAD"},
        format="json",
    )
    assert res_non_overlap.status_code == 201

    # Cross-partner tenant isolation -> 403
    res_cross = p2_client.post(
        f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide_p2"].id), "role": "LEAD"},
        format="json",
    )
    assert res_cross.status_code == 403
    assert res_cross.data["code"] == "FORBIDDEN_TENANT_SCOPE"

    # Partner 1 cannot assign Partner 2's guide to Partner 1's departure -> 403
    res_cross_guide = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep_overlap'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide_p2"].id), "role": "LEAD"},
        format="json",
    )
    assert res_cross_guide.status_code == 403

    # Tour detail API immediately shows assignedGuides on departure
    pub_client = APIClient()
    tour_detail = pub_client.get(f"/api/v1/catalog/tours/{guide_fixtures['tour1'].slug}/")
    assert tour_detail.status_code == 200
    dep_rows = tour_detail.data["data"]["departures"]
    assert len(dep_rows) == 1
    assert len(dep_rows[0]["assignedGuides"]) == 1
    assert dep_rows[0]["assignedGuides"][0]["slug"] == "nguyen-minh-an-test"
    assert "privatePhone" not in dep_rows[0]["assignedGuides"][0]

    # Public departure guides endpoint returns assigned guide
    dep_guides = pub_client.get(f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/")
    assert dep_guides.status_code == 200
    assert dep_guides.data["count"] == 1

    # Unassign guide -> 200, then overlapping departure can now be assigned
    res_del = p1_client.delete(
        f"/api/v1/departures/{guide_fixtures['dep1'].id}/guides/{assignment_id}/"
    )
    assert res_del.status_code == 200
    assert DepartureGuide.objects.get(id=assignment_id).status == DepartureGuideStatus.CANCELLED

    res_now_ok = p1_client.post(
        f"/api/v1/departures/{guide_fixtures['dep_overlap'].id}/guides/assign/",
        {"guideId": str(guide_fixtures["guide1"].id), "role": "LEAD"},
        format="json",
    )
    assert res_now_ok.status_code == 201


@pytest.mark.django_db
def test_guide_demo_flag_blocked_when_allow_demo_false(db):
    GuideProfile.objects.create(
        slug="demo-guide-blocked",
        full_name="Demo Guide Blocked",
        verification_status=GuideVerificationStatus.VERIFIED,
        is_active=True,
        is_demo_data=True,
    )
    with override_settings(ALLOW_DEMO_DATA=False):
        res = APIClient().get("/api/v1/guides/")
        assert res.status_code == 200
        assert all(g["slug"] != "demo-guide-blocked" for g in res.data["data"])
        assert APIClient().get("/api/v1/guides/demo-guide-blocked/").status_code == 404
