import pytest
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from apps.catalog.models import Tour, TourStatus
from apps.content.models import Review
from apps.identity.models import User


@pytest.mark.django_db
def test_home_empty_database_has_no_synthetic_totals_or_reviews():
    response = APIClient().get("/api/v1/catalog/home/")
    assert response.status_code == 200
    assert response.data["data"] == {
        "tourCount": 0, "destinationCount": 0, "activityCount": 0,
        "reviewCount": 0, "ratingAvg": None, "reviews": [],
    }


@pytest.mark.django_db
@override_settings(DEBUG=True, ALLOW_DEMO_DATA=True)
def test_home_uses_persisted_reviews_and_excludes_unpublished_and_demo_when_disabled():
    call_command("seed_demo")
    client = APIClient()
    tour = Tour.objects.filter(status=TourStatus.PUBLISHED).first()
    user = User.objects.create_user(email="private-home-review@example.test")
    review = Review.objects.create(user=user, tour=tour, rating=3, comment="Persisted review", status='PUBLISHED')
    data = client.get("/api/v1/catalog/home/").data["data"]
    assert data["tourCount"] == Tour.objects.filter(status=TourStatus.PUBLISHED).count()
    assert data["reviewCount"] == 1
    assert data["ratingAvg"] == 3
    assert data["reviews"][0]["id"] == str(review.id)
    assert data["reviews"][0]["comment"] == "Persisted review"
    assert "private-home-review" not in str(data)
    assert "Private Name" not in str(data)
    tour.status = TourStatus.DRAFT
    tour.save(update_fields=["status"])
    assert client.get("/api/v1/catalog/home/").data["data"]["reviews"] == []
    with override_settings(ALLOW_DEMO_DATA=False):
        data = client.get("/api/v1/catalog/home/").data["data"]
        assert data["tourCount"] == 0
        assert data["reviews"] == []
