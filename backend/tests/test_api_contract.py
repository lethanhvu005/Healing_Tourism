"""Validate documented routes and real PostgreSQL responses, including envelopes."""
import io
import json
import re
import pytest
from django.core.management import call_command
from django.urls import URLPattern, URLResolver, get_resolver
from jsonschema import Draft202012Validator, FormatChecker
from rest_framework.test import APIClient
from apps.booking.models import Booking
from apps.content.models import ContentEntry
from apps.identity.models import User
from tests.test_checkout_recovery_and_worker import booking_context
from tests.test_operations import client_for


@pytest.fixture(scope='module')
def contract():
    output = io.StringIO()
    call_command('spectacular', format='openapi-json', validate=True, fail_on_warn=True, stdout=output)
    return json.loads(output.getvalue())


def normalized(path):
    return re.sub(r'\{[^}]+\}', '{}', path)


def check(contract, response, template, method='get', expected=200):
    assert response.status_code == expected, response.content[:400]
    key = next(path for path in contract['paths'] if normalized(path) == normalized(template))
    responses = contract['paths'][key][method]['responses']
    item = responses.get(str(expected), responses.get('default'))
    assert item, (key, method, expected)
    schema = item['content']['application/json']['schema']
    validator = Draft202012Validator({**schema, 'components': contract['components']}, format_checker=FormatChecker())
    validator.validate(response.json())


def test_schema_covers_every_mounted_api_route_and_method(contract):
    documented = {(normalized(path), method) for path, methods in contract['paths'].items() for method in methods}
    def walk(patterns, prefix=''):
        for route in patterns:
            path = prefix + str(route.pattern)
            if isinstance(route, URLResolver):
                yield from walk(route.url_patterns, path)
            elif isinstance(route, URLPattern) and path.startswith('api/v1/') and path not in ('api/v1/schema/', 'api/v1/docs/'):
                path = '/' + re.sub(r'<(?:[^:>]+:)?([^>]+)>', r'{\1}', path)
                cls = getattr(route.callback, 'cls', None)
                methods = [m for m in ('get', 'post', 'patch', 'put', 'delete') if hasattr(cls, m) and m in cls.http_method_names] if cls else ['get']
                for method in methods:
                    yield normalized(path), method
    mounted = set(walk(get_resolver().url_patterns))
    assert mounted - documented == set()
    assert documented - mounted == set()
    for path, method in documented:
        actual_path = next(p for p in contract['paths'] if normalized(p) == path)
        responses = contract['paths'][actual_path][method]['responses']
        for status, response in responses.items():
            if not status.startswith('2') or 'application/json' not in response.get('content', {}): continue
            schema = response['content']['application/json']['schema']
            assert '$ref' in schema or schema.get('properties') or schema.get('allOf'), (path, method, status)


def test_schema_gate_rejects_a_new_unannotated_endpoint():
    from types import SimpleNamespace
    from django.core.management.base import CommandError
    from django.test import override_settings
    from django.urls import path
    from rest_framework.response import Response
    from rest_framework.views import APIView
    class MissingContract(APIView):
        def get(self, request):
            return Response({'undocumented': True})
    with override_settings(ROOT_URLCONF=SimpleNamespace(urlpatterns=[path('api/v1/undocumented/', MissingContract.as_view())])):
        with pytest.raises(CommandError):
            call_command('spectacular', format='openapi-json', validate=True, fail_on_warn=True, stdout=io.StringIO(), stderr=io.StringIO())


def test_public_auth_booking_payment_responses_match_contract(contract, booking_context):
    user, departure, payload, customer = booking_context
    public = APIClient()
    for url in ('/api/v1/health/', '/api/v1/ready/', '/api/v1/health/ready/', '/api/v1/catalog/metadata/', '/api/v1/auth/csrf/',
        '/api/v1/catalog/home/', '/api/v1/catalog/tours/', '/api/v1/catalog/destinations/', '/api/v1/catalog/activities/'):
        check(contract, public.get(url), url)
    for url, template in [(f'/api/v1/catalog/tours/{departure.tour.slug}/', '/api/v1/catalog/tours/{slug_or_id}/'),
        (f'/api/v1/catalog/tours/{departure.tour.slug}/related/', '/api/v1/catalog/tours/{slug_or_id}/related/'),
        (f'/api/v1/catalog/destinations/{departure.tour.destination.slug}/', '/api/v1/catalog/destinations/{slug}/')]:
        check(contract, public.get(url), template)
    check(contract, customer.get('/api/v1/auth/me/'), '/api/v1/auth/me/')
    check(contract, customer.get('/api/v1/auth/me/export/'), '/api/v1/auth/me/export/')
    check(contract, customer.post('/api/v1/auth/mfa/verify/', {'code': '000000'}, format='json'), '/api/v1/auth/mfa/verify/', 'post', 403)
    check(contract, customer.post('/api/v1/bookings/quote/', payload, format='json'), '/api/v1/bookings/quote/', 'post')
    created = customer.post('/api/v1/bookings/holds/', payload, format='json', HTTP_IDEMPOTENCY_KEY='schema-attempt')
    check(contract, created, '/api/v1/bookings/holds/', 'post', 201)
    booking = Booking.objects.get(user=user)
    check(contract, customer.get(f'/api/v1/bookings/{booking.pk}/'), '/api/v1/bookings/{booking_id}/')
    check(contract, customer.get('/api/v1/me/bookings/'), '/api/v1/me/bookings/')
    paid = customer.post('/api/v1/payments/initiate/', {'bookingId': str(booking.pk)}, format='json', HTTP_IDEMPOTENCY_KEY='schema-payment')
    check(contract, paid, '/api/v1/payments/initiate/', 'post', 201)
    simulated = customer.post('/api/v1/payments/sandbox/simulate/', {'paymentCode': paid.json()['paymentCode']}, format='json')
    check(contract, simulated, '/api/v1/payments/sandbox/simulate/', 'post')
    check(contract, customer.get('/api/v1/content/inbox/'), '/api/v1/content/inbox/')
    invalid = customer.post('/api/v1/bookings/quote/', {}, format='json')
    check(contract, invalid, '/api/v1/bookings/quote/', 'post', 400)


def test_content_support_and_operations_responses_match_contract(contract, booking_context):
    _, departure, _, customer = booking_context
    ContentEntry.objects.create(kind='POST', slug='schema-post', title='Contract fixture', status='PUBLISHED')
    public = APIClient()
    check(contract, public.get('/api/v1/content/entries/'), '/api/v1/content/entries/')
    check(contract, public.get('/api/v1/content/entries/schema-post/'), '/api/v1/content/entries/{slug}/')
    check(contract, public.get('/api/v1/content/categories/'), '/api/v1/content/categories/')
    check(contract, public.get(f'/api/v1/content/reviews/tour/{departure.tour.slug}/'), '/api/v1/content/reviews/tour/{slug}/')
    ticket = customer.post('/api/v1/content/tickets/', {'subject': 'Contract test', 'message': 'Synthetic request'}, format='json')
    check(contract, ticket, '/api/v1/content/tickets/', 'post', 201)
    check(contract, customer.get('/api/v1/content/tickets/'), '/api/v1/content/tickets/')
    check(contract, customer.get(f'/api/v1/content/tickets/{ticket.json()["id"]}/'), '/api/v1/content/tickets/{pk}/')
    admin = client_for(User.objects.create_user(email='schema-admin@example.test', role='ADMIN'))
    for name in ('dashboard', 'bookings', 'customers', 'audit'):
        path = f'/api/v1/operations/{name}/'
        check(contract, admin.get(path), path)
