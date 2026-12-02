import csv
import io
from datetime import timedelta
import pytest
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction, DatabaseError
from django.utils import timezone
from rest_framework.test import APIClient
from apps.booking.models import Booking
from apps.identity.models import User, AuditLog
from apps.payment.models import Payment, PaymentTransaction, Refund
from tests.test_checkout_recovery_and_worker import booking_context, hold


def test_password_only_session_cannot_replace_pending_or_enabled_mfa(actors):
    admin = actors[0]
    original = client_for(admin, False)
    enrollment = original.post('/api/v1/auth/mfa/enroll/')
    assert enrollment.status_code == 200
    secret = enrollment.json()['secret']
    for enabled in (False, True):
        User.objects.filter(pk=admin.pk).update(mfa_enabled=enabled)
        other = client_for(admin, False)
        assert other.post('/api/v1/auth/mfa/enroll/').status_code == 403
        admin.refresh_from_db()
        assert admin.mfa_secret == secret


def test_admin_media_stores_original_bytes_and_inline_change_requires_review(booking_context):
    from PIL import Image
    from django.contrib import admin as django_admin
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.forms import inlineformset_factory
    from django.test import RequestFactory
    from types import SimpleNamespace
    from apps.catalog.admin import TourImageForm
    from apps.catalog.models import Tour, TourImage, TourImageContent, TourItinerary
    user, departure, _, _ = booking_context
    operator = User.objects.create_user(email='media-operator@example.test', role='ADMIN')
    request = RequestFactory().post('/admin/catalog/tour/')
    request.user = operator
    request.session = {'mfa_verified': True}
    tour = departure.tour
    stream = io.BytesIO()
    Image.new('RGB', (12, 8), 'green').save(stream, format='PNG')
    original = stream.getvalue()
    formset_type = inlineformset_factory(Tour, TourImage, form=TourImageForm, fields='__all__', extra=1)
    formset = formset_type(instance=tour, prefix='images', data={
        'images-TOTAL_FORMS': '1', 'images-INITIAL_FORMS': '0', 'images-0-alt_text': 'Synthetic image',
        'images-0-width': '12', 'images-0-height': '8', 'images-0-sort_order': '0',
    }, files={'images-0-upload': SimpleUploadedFile('original.png', original, content_type='image/png')})
    assert formset.is_valid(), formset.errors
    model_admin = django_admin.site._registry[Tour]
    model_admin.save_formset(request, SimpleNamespace(instance=tour), formset, True)
    image = TourImage.objects.get(tour=tour)
    assert bytes(TourImageContent.objects.get(image=image).data) == original
    assert image.image_url == f'/api/v1/catalog/images/{image.pk}/'
    assert APIClient().get(image.image_url).content == original
    itinerary_type = inlineformset_factory(Tour, TourItinerary, fields=('day_number', 'title', 'description'), extra=1)
    itinerary = itinerary_type(instance=tour, prefix='days', data={
        'days-TOTAL_FORMS': '1', 'days-INITIAL_FORMS': '0', 'days-0-day_number': '1',
        'days-0-title': 'Changed route', 'days-0-description': 'Requires a fresh safety review',
    })
    assert itinerary.is_valid(), itinerary.errors
    model_admin.save_formset(request, SimpleNamespace(instance=tour), itinerary, True)
    tour.refresh_from_db()
    assert tour.status == 'PENDING_REVIEW'
    assert not tour.safety_requirement.verified_at
    assert APIClient().get(image.image_url).status_code == 404


def test_admin_departure_rejects_capacity_reduction_and_schedule_changes(booking_context):
    from django.contrib import admin as django_admin
    from django.forms.models import model_to_dict
    from django.test import RequestFactory
    from apps.inventory.models import TourDeparture
    _, departure, payload, customer = booking_context
    assert hold(customer, payload).status_code == 201
    departure.refresh_from_db()
    request = RequestFactory().post('/admin/inventory/tourdeparture/')
    request.user = User.objects.create_user(email='capacity-admin@example.test', role='ADMIN')
    request.session = {'mfa_verified': True}
    model_admin = django_admin.site._registry[TourDeparture]
    data = model_to_dict(departure)
    data['max_capacity'] = 0
    with transaction.atomic():
        form = model_admin.get_form(request, departure)(data, instance=departure)
        assert not form.is_valid()
        assert 'max_capacity' in form.errors
    departure.refresh_from_db()
    data = model_to_dict(departure)
    data['start_date'] = departure.start_date + timedelta(days=1)
    data['end_date'] = departure.end_date + timedelta(days=1)
    with transaction.atomic():
        form = model_admin.get_form(request, departure)(data, instance=departure)
        assert not form.is_valid()
        assert '__all__' in form.errors


@pytest.fixture
def actors(db):
    admin = User.objects.create_user(email='operations-admin@example.test', password='SyntheticPassword123!', role='ADMIN')
    staff = User.objects.create_user(email='operations-staff@example.test', role='STAFF')
    customer = User.objects.create_user(email='operations-customer@example.test')
    return admin, staff, customer


def client_for(user, mfa=True):
    client = APIClient()
    client.force_login(user)
    if mfa:
        session = client.session
        session['mfa_verified'] = True
        session.save()
    return client


def test_role_mfa_and_direct_admin_routes(actors):
    admin, staff, customer = actors
    paths = ['dashboard', 'customers', 'audit', 'reports']
    for path in paths:
        assert APIClient().get(f'/api/v1/operations/{path}/').status_code in (401, 403)
        assert client_for(customer).get(f'/api/v1/operations/{path}/').status_code == 403
        assert client_for(staff).get(f'/api/v1/operations/{path}/').status_code == 403
        assert client_for(admin, False).get(f'/api/v1/operations/{path}/').status_code == 403
        assert client_for(admin).get(f'/api/v1/operations/{path}/').status_code == 200
    assert client_for(staff).get('/api/v1/operations/bookings/').status_code == 200
    assert client_for(customer).get('/api/v1/operations/bookings/').status_code == 403
    assert client_for(admin, False).get('/admin/catalog/tour/').status_code == 302
    assert client_for(staff).get('/admin/catalog/tour/').status_code == 302
    assert client_for(admin).get('/admin/catalog/tour/').status_code == 200


def test_dashboard_receipt_refund_report_consistency_and_csv_formula_guard(actors):
    admin, _, user = actors
    client = client_for(admin)
    booking = Booking.objects.create(user=user, booking_code='=FORMULA()', status='CONFIRMED', final_amount_vnd=1000000, price_snapshot_jsonb={'tourTitle': 'Original title'})
    Booking.objects.create(user=user, booking_code='CANCELLED-ROW', status='CANCELLED', final_amount_vnd=2000000)
    payment = Payment.objects.create(booking=booking, payment_code='SYNTHETIC', provider='INTERNAL_TEST', amount_due_vnd=1000000, amount_paid_vnd=500000, status='SUCCEEDED')
    PaymentTransaction.objects.create(payment=payment, booking=booking, provider_event_id='test-receipt', event_type='PAYMENT_SUCCEEDED', outcome='CONFIRMED', amount_vnd=500000)
    PaymentTransaction.objects.create(payment=payment, booking=booking, provider_event_id='test-duplicate', event_type='PAYMENT_SUCCEEDED', outcome='IGNORED_TERMINAL', amount_vnd=500000)
    Refund.objects.create(booking=booking, payment=payment, amount_vnd=100000, status='COMPLETED', provider_refund_ref='synthetic-confirmed-refund')
    Refund.objects.create(booking=booking, payment=payment, amount_vnd=50000, status='APPROVED')
    data = client.get('/api/v1/operations/dashboard/').json()
    assert data['orderCount'] == 2 and data['confirmedOrderValueVnd'] == 1000000
    assert data['receivedVnd'] == 500000 and data['refundedVnd'] == 100000 and data['netReceivedVnd'] == 400000
    assert data['pendingRefundVnd'] == 50000 and data['cancellationRate'] == 50
    for report, field in [('receipts', 'receivedVnd'), ('refunds', 'refundedVnd')]:
        result = client.get('/api/v1/operations/reports/', {'report': report})
        rows = list(csv.DictReader(io.StringIO(result.content.decode('utf-8-sig'))))
        assert sum(int(row['amount_vnd']) for row in rows) == data[field]
        assert 'private' in result['Cache-Control']
    result = client.get('/api/v1/operations/reports/', {'report': 'bookings'})
    assert "'=FORMULA()" in result.content.decode('utf-8-sig')
    old = timezone.now() - timedelta(days=60)
    PaymentTransaction.objects.filter(provider_event_id='test-receipt').update(created_at=old)
    assert client.get('/api/v1/operations/dashboard/').json()['receivedVnd'] == 0


@pytest.mark.parametrize('params', [{'start': 'bad'}, {'start': '2000-01-01', 'end': '2026-01-01'}, {'start': '2026-02-02', 'end': '2026-01-01'}, {'end': '9999-12-31'}, {'end': '0001-01-01'}, {'report': 'private-secrets'}, {'report': 'receipts', 'status': 'CONFIRMED'}])
def test_reports_reject_invalid_and_unbounded_filters(actors, params):
    assert client_for(actors[0]).get('/api/v1/operations/reports/', params).status_code == 400


def test_report_limit_and_csrf_on_operational_mutations(actors):
    admin, _, customer = actors
    Booking.objects.bulk_create([Booking(user=customer, booking_code=f'BOUND-{i}') for i in range(5001)])
    response = client_for(admin).get('/api/v1/operations/reports/')
    assert response.status_code == 422 and response.json()['code'] == 'REPORT_TOO_LARGE'
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(admin)
    session = client.session
    session['mfa_verified'] = True
    session.save()
    assert client.patch(f'/api/v1/operations/customers/{customer.pk}/', {'active': False, 'expectedActive': True}, format='json').status_code == 403


@pytest.mark.django_db(transaction=True)
def test_concurrent_mfa_verification_accepts_one_request():
    import time
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from django.db import close_old_connections
    from apps.identity.mfa import generate_totp_secret, _hotp
    secret = generate_totp_secret()
    user = User.objects.create_user(email='concurrent-mfa@example.test', role='ADMIN', mfa_secret=secret)
    clients = [client_for(user, False), client_for(user, False)]
    code = _hotp(secret, int(time.time() // 30))
    barrier = Barrier(2)
    def verify(client):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return client.post('/api/v1/auth/mfa/verify/', {'code': code}, format='json').status_code
        finally:
            close_old_connections()
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(verify, clients)) == [200, 403]


def test_audit_is_append_only_in_orm_sql_and_api(actors):
    admin, _, _ = actors
    audit = AuditLog.objects.create(actor=admin, action='TEST', target_type='Test', target_id='id', metadata_jsonb={'password': 'never-expose', 'from': 'A', 'to': 'B'})
    assert audit.correlation_id
    with pytest.raises(PermissionDenied):
        audit.save()
    with pytest.raises(PermissionDenied):
        AuditLog.objects.filter(pk=audit.pk).update(action='CHANGED')
    with pytest.raises(PermissionDenied):
        audit.delete()
    for statement in ['UPDATE audit_logs SET action = %s WHERE id = %s', 'DELETE FROM audit_logs WHERE action = %s AND id = %s']:
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(statement, ['TEST', audit.pk])
    data = client_for(admin).get('/api/v1/operations/audit/').json()
    assert 'never-expose' not in str(data)
    assert any(row['changes'] == {'from': 'A', 'to': 'B'} for row in data['data'])
    assert client_for(admin).delete('/api/v1/operations/audit/').status_code == 405


def test_customer_access_revokes_session_and_cannot_change_staff_role(actors):
    admin, staff, customer = actors
    client = client_for(admin)
    current = client_for(customer)
    assert current.get('/api/v1/auth/me/').status_code == 200
    response = client.patch(f'/api/v1/operations/customers/{customer.pk}/', {'active': False, 'expectedActive': True}, format='json')
    assert response.status_code == 200
    assert current.get('/api/v1/auth/me/').status_code in (401, 403)
    assert client.patch(f'/api/v1/operations/customers/{staff.pk}/', {'active': False, 'expectedActive': True}, format='json').status_code == 404
    assert client.patch(f'/api/v1/operations/customers/{customer.pk}/', {'active': True, 'expectedActive': True}, format='json').status_code == 409


def test_order_cancel_is_atomic_audited_and_preserves_snapshots(booking_context):
    user, departure, payload, client = booking_context
    assert hold(client, payload).status_code == 201
    booking = Booking.objects.get()
    original = (booking.price_snapshot_jsonb, booking.policy_snapshot_jsonb, booking.final_amount_vnd)
    admin = User.objects.create_user(email='operator-cancel@example.test', role='ADMIN')
    admin_client = client_for(admin)
    tour_url = f'/api/v1/catalog/admin/tours/{departure.tour_id}/'
    assert admin_client.patch(tour_url, {'base_price_vnd': 'invalid'}, format='json').status_code == 400
    assert admin_client.patch(tour_url, {'base_price_vnd': 0}, format='json').status_code == 200
    booking.refresh_from_db()
    assert (booking.price_snapshot_jsonb, booking.policy_snapshot_jsonb, booking.final_amount_vnd) == original
    staff = User.objects.create_user(email='operator-staff@example.test', role='STAFF')
    action = {'action': 'CANCEL', 'expectedStatus': 'PENDING_PAYMENT', 'reason': 'Synthetic cancellation'}
    assert client_for(staff).post(f'/api/v1/operations/bookings/{booking.pk}/', action, format='json').status_code == 403
    response = client_for(admin).post(f'/api/v1/operations/bookings/{booking.pk}/', action, format='json')
    assert response.status_code == 200, response.data
    booking.refresh_from_db(); departure.refresh_from_db()
    assert booking.status == 'CANCELLED' and departure.active_hold_seats == 0
    assert (booking.price_snapshot_jsonb, booking.policy_snapshot_jsonb, booking.final_amount_vnd) == original
    assert client_for(admin).post(f'/api/v1/operations/bookings/{booking.pk}/', action, format='json').status_code == 409
    assert AuditLog.objects.filter(action='BOOKING_OPERATION', actor=admin, target_id=str(booking.pk)).count() == 1
    assert client_for(admin).post(f'/api/v1/operations/bookings/{booking.pk}/', {'action': 'CONFIRM', 'expectedStatus': 'CANCELLED', 'reason': 'Cannot confirm unpaid'}, format='json').status_code == 409
