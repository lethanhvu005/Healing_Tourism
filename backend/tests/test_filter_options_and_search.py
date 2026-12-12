from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Activity, Destination, FitnessLevel
from apps.content.models import CommunityPost, CommunityPostStatus
from apps.identity.models import User, UserRole
from apps.inventory.models import DepartureGuide, DepartureGuideRole, DepartureGuideStatus, TourDeparture
from apps.partner.models import GuideProfile, GuideVerificationStatus, Partner, PartnerVerificationStatus
from tests.safety_fixtures import create_test_tour


@pytest.fixture
def search_fixtures(db):
    p_user = User.objects.create_user(email="search-partner@example.test", role=UserRole.PARTNER)
    c_user = User.objects.create_user(email="search-cust@example.test", role=UserRole.CUSTOMER)
    partner = Partner.objects.create(
        user=p_user,
        company_name="Rừng Thông Search",
        tax_code="SRCH-001",
        verification_status=PartnerVerificationStatus.VERIFIED,
    )

    dest_dl = Destination.objects.create(name="Hồ Tuyền Lâm", slug="ho-tuyen-lam-srch", province="Đà Lạt, Lâm Đồng")
    dest_dn = Destination.objects.create(name="Bán Đảo Sơn Trà", slug="son-tra-srch", province="Đà Nẵng")

    act_forest = Activity.objects.create(name="Tắm rừng", slug="tam-rung-srch")
    act_camp = Activity.objects.create(name="Cắm trại", slug="cam-trai-srch")

    tour_dl = create_test_tour(
        partner=partner,
        destination=dest_dl,
        title="Tắm Rừng Hồ Tuyền Lâm 3N2Đ",
        slug="tam-rung-ho-tuyen-lam-srch",
        status="PUBLISHED",
        base_price_vnd=3400000,
        duration_days=3,
        departure_city="TP. Hồ Chí Minh",
        fitness_level=FitnessLevel.EASY,
    )
    tour_dl.activities.add(act_forest)

    tour_dn = create_test_tour(
        partner=partner,
        destination=dest_dn,
        title="Cắm Trại Sơn Trà 1 Ngày",
        slug="cam-trai-son-tra-srch",
        status="PUBLISHED",
        base_price_vnd=1500000,
        duration_days=1,
        departure_city="Đà Nẵng",
        fitness_level=FitnessLevel.CHALLENGING,
    )
    tour_dn.activities.add(act_camp)

    day = timezone.localdate() + timedelta(days=12)
    dep_dl = TourDeparture.objects.create(tour=tour_dl, start_date=day, end_date=day + timedelta(days=2), max_capacity=12)
    TourDeparture.objects.create(tour=tour_dn, start_date=day + timedelta(days=5), end_date=day + timedelta(days=5), max_capacity=12)

    guide = GuideProfile.objects.create(
        partner=partner,
        slug="guide-da-lat-srch",
        full_name="Nguyễn Minh Đà Lạt",
        title="Chuyên gia Tắm rừng",
        operating_regions=["Đà Lạt, Lâm Đồng"],
        verification_status=GuideVerificationStatus.VERIFIED,
        is_active=True,
    )
    DepartureGuide.objects.create(
        departure=dep_dl, guide=guide, role=DepartureGuideRole.LEAD, status=DepartureGuideStatus.ASSIGNED
    )

    CommunityPost.objects.create(
        author=c_user,
        title="Cảm nhận sáng sớm Đà Lạt",
        body="Không khí Đà Lạt thật trong lành để chữa lành tâm trí.",
        topic="healing",
        destination=dest_dl,
        status=CommunityPostStatus.PUBLISHED,
    )
    CommunityPost.objects.create(
        author=c_user,
        title="Bài viết Đà Lạt đang ẩn",
        body="Bài này đang bị ẩn không được xuất hiện trên tìm kiếm công khai.",
        topic="healing",
        status=CommunityPostStatus.HIDDEN,
    )
    return {"tour_dl": tour_dl, "tour_dn": tour_dn, "guide": guide}


@pytest.mark.django_db
def test_filter_options_endpoints_db_backed(search_fixtures):
    client = APIClient()
    for url in ("/api/v1/tours/filter-options/", "/api/v1/catalog/tours/filter-options/"):
        res = client.get(url)
        assert res.status_code == 200
        data = res.data["data"]
        for key in (
            "provinces",
            "destinations",
            "departureCities",
            "activities",
            "guides",
            "fitnessLevels",
            "priceRanges",
            "durationOptions",
        ):
            assert key in data
        assert any("Đà Lạt" in p for p in data["provinces"])
        assert any(a["slug"] == "tam-rung-srch" for a in data["activities"])
        assert any(g["slug"] == "guide-da-lat-srch" for g in data["guides"])
        dur_map = {d["value"]: d["count"] for d in data["durationOptions"]}
        assert dur_map["day_trip"] >= 1
        assert dur_map["3d2n"] >= 1


@pytest.mark.django_db
def test_multiselect_duration_bucket_guide_and_diacritic_search(search_fixtures):
    client = APIClient()

    # Diacritic-insensitive search: "da lat" matches "Đà Lạt"
    res_q = client.get("/api/v1/catalog/tours/", {"q": "da lat"})
    assert res_q.status_code == 200
    assert [t["slug"] for t in res_q.data["data"]] == ["tam-rung-ho-tuyen-lam-srch"]

    # Multi-select activity comma-separated
    res_act = client.get("/api/v1/catalog/tours/", {"activity": "tam-rung-srch,cam-trai-srch"})
    assert res_act.status_code == 200
    assert res_act.data["meta"]["totalItems"] == 2

    # Multi-select fitnessLevel
    res_fit = client.get("/api/v1/catalog/tours/", {"fitnessLevel": "EASY,CHALLENGING"})
    assert res_fit.status_code == 200
    assert res_fit.data["meta"]["totalItems"] == 2

    # durationBucket=day_trip
    res_dur = client.get("/api/v1/catalog/tours/", {"durationBucket": "day_trip"})
    assert res_dur.status_code == 200
    assert [t["slug"] for t in res_dur.data["data"]] == ["cam-trai-son-tra-srch"]

    # Filter by guide slug and UUID
    res_guide_slug = client.get("/api/v1/catalog/tours/", {"guide": "guide-da-lat-srch"})
    assert res_guide_slug.status_code == 200
    assert [t["slug"] for t in res_guide_slug.data["data"]] == ["tam-rung-ho-tuyen-lam-srch"]

    res_guide_uuid = client.get("/api/v1/catalog/tours/", {"guide": str(search_fixtures["guide"].id)})
    assert res_guide_uuid.status_code == 200
    assert [t["slug"] for t in res_guide_uuid.data["data"]] == ["tam-rung-ho-tuyen-lam-srch"]


@pytest.mark.django_db
def test_global_search_returns_four_public_groups_and_respects_demo_flag(search_fixtures):
    client = APIClient()
    res = client.get("/api/v1/search/", {"q": "da lat"})
    assert res.status_code == 200
    data = res.data["data"]

    assert len(data["tours"]) == 1
    assert data["tours"][0]["slug"] == "tam-rung-ho-tuyen-lam-srch"

    assert len(data["destinations"]) == 1
    assert data["destinations"][0]["slug"] == "ho-tuyen-lam-srch"

    assert len(data["guides"]) == 1
    assert data["guides"][0]["slug"] == "guide-da-lat-srch"

    # Hidden community post excluded; only published post returned
    assert len(data["communityPosts"]) == 1
    assert data["communityPosts"][0]["title"] == "Cảm nhận sáng sớm Đà Lạt"

    # Community post matched via destination province & compact hashtag (#DaLat) even without text in title/body
    c_user = User.objects.get(email="search-cust@example.test")
    dest_dl = Destination.objects.get(slug="ho-tuyen-lam-srch")
    CommunityPost.objects.create(
        author=c_user,
        title="Sương sớm bình yên",
        body="Đi bộ dưới rừng thông rất thư giãn.",
        topic="healing",
        hashtags=["DaLat"],
        destination=dest_dl,
        status=CommunityPostStatus.PUBLISHED,
    )
    res_hash = client.get("/api/v1/search/", {"q": "da lat"})
    assert res_hash.status_code == 200
    assert len(res_hash.data["data"]["communityPosts"]) == 2

    # Demo post excluded when ALLOW_DEMO_DATA=False
    CommunityPost.objects.filter(status=CommunityPostStatus.PUBLISHED).update(is_demo_data=True)
    with override_settings(ALLOW_DEMO_DATA=False):
        res_prod = client.get("/api/v1/search/", {"q": "da lat"})
        assert res_prod.status_code == 200
        assert res_prod.data["data"]["communityPosts"] == []
