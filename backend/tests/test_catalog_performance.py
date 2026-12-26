import hashlib
from io import BytesIO, StringIO

import pytest
from PIL import Image
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient
from apps.catalog.models import Tour, TourImageContent


@pytest.fixture
def catalog(db):
    with override_settings(DEBUG=True, ALLOW_DEMO_DATA=True):
        call_command('seed_demo', stdout=StringIO())
    return APIClient()


def test_listing_query_count_does_not_grow_with_page_size(catalog):
    counts = []
    for size in (1, 6):
        with CaptureQueriesContext(connection) as queries:
            response = catalog.get(f'/api/v1/catalog/tours/?pageSize={size}')
        assert response.status_code == 200
        assert len(response.data['data']) == size
        counts.append(len(queries))
    assert counts[1] <= counts[0] + 1
    assert counts[1] <= 8
    with CaptureQueriesContext(connection) as queries:
        response = catalog.get('/api/v1/catalog/destinations/')
    assert response.status_code == 200
    assert len(queries) <= 3


def test_original_bytes_retention_metadata_only_revalidation_and_visibility(catalog):
    tour = Tour.objects.first()
    image = tour.images.first()
    original = BytesIO()
    Image.new('RGB', (2000, 1200), '#336655').save(original, format='JPEG')
    raw = original.getvalue()
    source = TourImageContent.objects.create(image=image, data=raw,
        sha256=hashlib.sha256(raw).hexdigest(), content_type='image/jpeg')
    url = f'/api/v1/catalog/images/{image.pk}/'
    response = catalog.get(url)
    assert response.status_code == 200 and response['Content-Type'] == 'image/jpeg'
    assert response.content == raw
    with Image.open(BytesIO(response.content)) as decoded:
        assert decoded.size == (2000, 1200)
    source.refresh_from_db()
    assert bytes(source.data) == raw
    assert catalog.get(url).content == raw
    with CaptureQueriesContext(connection) as queries:
        cached = catalog.get(url, HTTP_IF_NONE_MATCH=response['ETag'])
    assert cached.status_code == 304 and not cached.content
    assert not any('"tour_image_contents"."data",' in query['sql'] for query in queries)
    with CaptureQueriesContext(connection) as queries:
        head = catalog.head(url)
    assert head['Content-Length'] == str(len(raw)) and not head.content
    assert not any('"tour_image_contents"."data",' in query['sql'] for query in queries)
    replacement = BytesIO()
    Image.new('RGB', (2000, 1200), '#995544').save(replacement, format='JPEG')
    source.data = replacement.getvalue()
    source.sha256 = hashlib.sha256(source.data).hexdigest()
    source.save()
    changed = catalog.get(url, HTTP_IF_NONE_MATCH=response['ETag'])
    assert changed.status_code == 200 and changed['ETag'] != response['ETag']
    assert changed.content == replacement.getvalue()
    tour.status = 'DRAFT'
    tour.save(update_fields=['status'])
    assert catalog.get(url, HTTP_IF_NONE_MATCH=changed['ETag']).status_code == 404


def test_home_preload_matches_first_public_tour_and_ignores_external_images(catalog):
    first = catalog.get('/api/v1/catalog/tours/?pageSize=6').data['data'][0]
    meta = catalog.get('/api/v1/catalog/metadata/?path=/').json()
    assert meta['heroImage'] == first['coverImage']['url']
    tour = Tour.objects.get(pk=first['id'])
    image = tour.images.first()
    image.image_url = f'/api/v1/catalog/images/{image.pk}/'
    image.save(update_fields=['image_url'])
    assert catalog.get('/api/v1/catalog/metadata/?path=/').json()['heroImage'] == image.image_url
    image.image_url = 'https://untrusted.example/track.jpg'
    image.save(update_fields=['image_url'])
    assert not catalog.get('/api/v1/catalog/metadata/?path=/').json()['heroImage']
    assert not catalog.get('/api/v1/catalog/metadata/?path=/profile').json()['heroImage']


def test_card_thumbnails_are_bounded_versioned_and_recheck_publication(catalog):
    tour = Tour.objects.first()
    image = tour.images.first()
    raw = BytesIO()
    Image.new("RGB", (1920, 1080), "#1f6e43").save(raw, format="JPEG")
    original = raw.getvalue()
    content = TourImageContent.objects.create(image=image, data=original,
        sha256=hashlib.sha256(original).hexdigest(), content_type="image/jpeg")
    url = f"/api/v1/catalog/images/{image.pk}/"
    assert catalog.get(url + "?w=123").status_code == 404
    etags = set()
    for width in (400, 640, 960):
        variant = f"{url}?w={width}"
        response = catalog.get(variant)
        assert response.status_code == 200 and response["Content-Type"] == "image/webp"
        with Image.open(BytesIO(response.content)) as thumbnail:
            assert thumbnail.size == (width, width * 9 // 16)
        etags.add(response["ETag"])
        with CaptureQueriesContext(connection) as queries:
            assert catalog.get(variant).content == response.content
        assert len(queries) == 1
        assert catalog.head(variant)["Content-Length"] == str(len(response.content))
        assert catalog.get(variant, HTTP_IF_NONE_MATCH=response["ETag"]).status_code == 304
    assert len(etags) == 3 and catalog.get(url).content == original
    replacement = BytesIO()
    Image.new("RGB", (320, 180), "#fff").save(replacement, format="JPEG")
    content.data = replacement.getvalue()
    content.sha256 = hashlib.sha256(content.data).hexdigest()
    content.save()
    changed = catalog.get(variant, HTTP_IF_NONE_MATCH=response["ETag"])
    assert changed.status_code == 200 and changed["ETag"] not in etags
    with Image.open(BytesIO(changed.content)) as thumbnail:
        assert thumbnail.size == (320, 180)
    tour.status = "DRAFT"
    tour.save(update_fields=["status"])
    assert catalog.get(variant, HTTP_IF_NONE_MATCH=changed["ETag"]).status_code == 404
    assert catalog.get(variant).status_code == 404


def test_province_search_fetches_images_and_departures_only_for_the_page(catalog):
    with CaptureQueriesContext(connection) as queries:
        response = catalog.get("/api/v1/catalog/tours/?province=da+nang&sort=price_asc")
    assert response.status_code == 200 and response.data["data"]
    statements = [entry["sql"] for entry in queries]
    assert sum('FROM "tour_images"' in sql for sql in statements) == 1
    assert all('AS "popularity"' not in sql and 'AS "next_date"' not in sql for sql in statements)



def test_public_read_cache_is_bounded_and_separates_filters(catalog):
    from django.core.cache import cache
    cache.clear()
    try:
        with override_settings(PUBLIC_READ_CACHE_SECONDS=15):
            first = catalog.get("/api/v1/catalog/destinations/?pageSize=1")
            assert first.status_code == 200 and first["X-Public-Cache"] == "MISS"
            with CaptureQueriesContext(connection) as queries:
                second = catalog.get("/api/v1/catalog/destinations/?pageSize=1")
            assert second.status_code == 200 and second["X-Public-Cache"] == "HIT"
            assert second.json()["data"] == first.json()["data"] and len(queries) == 0
            assert second.json()["count"] == first.json()["count"]
            other = catalog.get("/api/v1/catalog/destinations/?pageSize=2")
            assert other["X-Public-Cache"] == "MISS"
            assert len(other.data["data"]) == 2
    finally:
        cache.clear()
