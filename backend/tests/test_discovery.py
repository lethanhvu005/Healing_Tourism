from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from apps.identity.models import User
from apps.partner.models import Partner
from apps.catalog.models import Activity, Destination, Tour
from apps.inventory.models import TourDeparture
from apps.booking.models import Booking
from tests.safety_fixtures import create_test_tour


@pytest.fixture
def catalog(db):
    owner = User.objects.create_user(email='discovery-partner@example.test', role='PARTNER')
    partner = Partner.objects.create(user=owner, company_name='Discovery', tax_code='DISCOVERY', verification_status='VERIFIED')
    destination = Destination.objects.create(name='Green hills', slug='green-hills', province='Lam Dong')
    activity = Activity.objects.create(name='Walking', slug='walking')
    tours = [create_test_tour(partner=partner, destination=destination, title=f'Forest {i}', slug=f'forest-{i}',
        status='PUBLISHED', base_price_vnd=1000000, departure_city='Da Nang', min_age=8, max_age=65,
        duration_days=3, rating_avg='4.50', review_count=2) for i in range(3)]
    day = timezone.localdate() + timedelta(days=20)
    for t in tours:
        t.activities.add(activity)
        TourDeparture.objects.create(tour=t, start_date=day, end_date=day+timedelta(days=2), max_capacity=10)
    return tours, partner, day


@pytest.mark.django_db
def test_combined_filters_same_departure_and_stable_pages(catalog):
    tours, _, day = catalog
    client = APIClient()
    params = {'q': 'Forest', 'province': 'Lam Dong', 'departureCity': 'Da Nang', 'destination': 'green-hills',
        'activity': 'walking', 'minPrice': 900000, 'maxPrice': 1100000, 'date': str(day),
        'duration': 3, 'age': 20, 'fitness': 'EASY', 'rating': '4.5', 'availableOnly': 'true', 'minSeats': 2,
        'sort': 'departure_asc', 'pageSize': 1}
    # A second departure must not duplicate its tour in pagination.
    TourDeparture.objects.create(tour=tours[0], start_date=day+timedelta(days=4), end_date=day+timedelta(days=6), max_capacity=20)
    ids = []
    for page in range(1, 4):
        response = client.get('/api/v1/catalog/tours/', {**params, 'page': page})
        assert response.status_code == 200, response.data
        assert response.data['meta']['totalItems'] == 3
        ids += [row['id'] for row in response.data['data']]
    assert len(set(ids)) == 3
    assert ids == [str(t.id) for t in sorted(tours, key=lambda t: t.id)]
    dep = tours[0].departures.order_by('start_date').first()
    dep.confirmed_seats = 9
    dep.save()
    result = client.get('/api/v1/catalog/tours/', params).data
    assert result['meta']['totalItems'] == 2  # Other dates with room cannot satisfy this date.
    TourDeparture.objects.filter(tour=tours[1]).update(booking_cutoff_at=timezone.now()-timedelta(minutes=1))
    assert client.get('/api/v1/catalog/tours/', params).data['meta']['totalItems'] == 1


@pytest.mark.django_db
@pytest.mark.parametrize('params', [{'minPrice': -1}, {'maxPrice': 'bad'}, {'date': 'not-a-date'}, {'age': 121},
    {'duration': 0}, {'rating': 6}, {'sort': 'SQL'}, {'availableOnly': 'maybe'}, {'minSeats': 0}, {'minPrice': 20, 'maxPrice': 10}])
def test_invalid_discovery_filters_are_400(params):
    assert APIClient().get('/api/v1/catalog/tours/', params).status_code == 400


@pytest.mark.django_db
def test_popularity_from_actual_bookings_and_public_visibility(catalog):
    tours, partner, _ = catalog
    customer = User.objects.create_user(email='discovery-customer@example.test')
    Booking.objects.create(user=customer, booking_code='POPULAR', departure=tours[2].departures.first(), status='CONFIRMED')
    client = APIClient()
    assert client.get('/api/v1/catalog/tours/', {'sort': 'popular'}).data['data'][0]['id'] == str(tours[2].id)
    hidden = tours[1]
    hidden.status = 'ARCHIVED'
    hidden.save()
    assert client.get(f'/api/v1/catalog/tours/{hidden.slug}/related/').status_code == 404
    assert str(hidden.id) not in [x['id'] for x in client.get(f'/api/v1/catalog/tours/{tours[0].slug}/related/').data['data']]
    partner.user.is_active = False
    partner.user.save()
    assert client.get('/api/v1/catalog/tours/').data['data'] == []
    assert client.get('/api/v1/catalog/home/').data['data']['tourCount'] == 0
    assert client.get('/api/v1/catalog/destinations/green-hills/').data['data']['tours'] == []
    assert client.get('/api/v1/catalog/activities/walking/').data['data']['tours'] == []


@pytest.mark.django_db
def test_sitemap_robots_exclude_demo_private_and_hidden(catalog, settings):
    tours, _, _ = catalog
    settings.PUBLIC_APP_URL = 'https://travel.example.test'
    Tour.objects.filter(pk=tours[1].pk).update(is_demo_data=True)
    tours[2].status = 'ARCHIVED'
    tours[2].save()
    client = APIClient()
    sitemap = client.get('/sitemap.xml').content.decode()
    assert f'https://travel.example.test/tours/{tours[0].slug}' in sitemap
    assert f'/tours/{tours[1].slug}' not in sitemap and f'/tours/{tours[2].slug}' not in sitemap
    for path in ['/profile', '/checkout', '/payment', '/admin', '/partner', '/search']:
        assert path not in sitemap
    robots = client.get('/robots.txt').content.decode()
    assert 'Disallow: /payment' in robots and 'Sitemap: https://travel.example.test/sitemap.xml' in robots


@pytest.mark.django_db
def test_metadata_db_values_private_and_missing(catalog, settings):
    tours, _, _ = catalog
    settings.PUBLIC_APP_URL = 'https://travel.example.test'
    client = APIClient()
    result = client.get('/api/v1/catalog/metadata/', {'path': f'/tours/{tours[0].slug}'}).json()
    assert result['title'] == tours[0].title + ' | Healing Tourism'
    assert result['schema']['@type'] == 'TouristTrip' and result['robots'] == 'index,follow'
    assert result['canonical'] == f'https://travel.example.test/tours/{tours[0].slug}'
    for path in ['/profile', '/checkout', '/admin', '/partner', '/payment/id', '/reset-password']:
        result = client.get('/api/v1/catalog/metadata/', {'path': path}).json()
        assert result['robots'] == 'noindex,nofollow' and result['schema'] is None
    assert client.get('/api/v1/catalog/metadata/', {'path': '/tours/unknown'}).json()['status'] == 404
    assert client.get('/api/v1/catalog/metadata/', {'path': '/search'}).json()['robots'] == 'noindex,follow'
