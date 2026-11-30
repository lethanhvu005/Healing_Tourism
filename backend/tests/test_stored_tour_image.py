import hashlib
from pathlib import Path

import pytest
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from apps.catalog.models import Tour, TourImageContent, TourStatus


@pytest.mark.django_db
@override_settings(DEBUG=True, ALLOW_DEMO_DATA=True)
def test_original_image_roundtrip_visibility_cache_and_reseed():
    call_command("seed_demo")
    tour = Tour.objects.filter(status=TourStatus.PUBLISHED).first()
    original = Path(__file__).resolve().parents[2] / "background.jpg"
    call_command("store_tour_image", tour=tour.slug, file=str(original))
    image = tour.images.filter(is_cover=True).first()
    content = TourImageContent.objects.get(image=image)
    assert bytes(content.data) == original.read_bytes()
    assert content.sha256 == hashlib.sha256(original.read_bytes()).hexdigest()
    client = APIClient()
    response = client.get(image.image_url)
    assert response.status_code == 200
    assert response.content == bytes(content.data)
    assert response["Content-Type"] == "image/jpeg"
    assert client.get(image.image_url, HTTP_IF_NONE_MATCH=response["ETag"]).status_code == 304
    assert client.head(image.image_url).content == b""
    assert client.post(image.image_url).status_code == 405
    assert client.get("/api/v1/catalog/images/00000000-0000-0000-0000-000000000000/").status_code == 404
    detail = client.get(f"/api/v1/catalog/tours/{tour.slug}/").data["data"]
    assert detail["coverImage"]["url"] == image.image_url
    assert "data" not in detail["coverImage"]
    call_command("seed_demo")
    image.refresh_from_db()
    assert image.image_url.startswith("/api/v1/catalog/images/")
    with override_settings(ALLOW_DEMO_DATA=False):
        assert client.get(image.image_url).status_code == 404
    tour.status = TourStatus.DRAFT
    tour.save(update_fields=["status"])
    assert client.get(image.image_url).status_code == 404
