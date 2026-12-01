from datetime import timedelta
from io import BytesIO
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs
import pytest
from PIL import Image
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient
from apps.identity.account_actions import action_token
from apps.identity.models import AccountAction, ProfileAvatar, User, AuditLog
from apps.payment.models import NotificationOutbox, Refund
from apps.payment.notifications import deliver_notifications
from apps.booking.models import Booking
from tests.test_checkout_recovery_and_worker import booking_context, hold


@pytest.fixture(autouse=True)
def clean_throttles():
    cache.clear()


@pytest.fixture
def account(db):
    client = APIClient()
    response = client.post('/api/v1/auth/register/', {'email': 'account@example.test', 'password': 'SyntheticPass!2048', 'fullName': 'Synthetic Owner'}, format='json')
    assert response.status_code == 201
    return User.objects.get(email='account@example.test'), client


def request_link(client, purpose='RESET'):
    path = '/api/v1/auth/password/forgot/' if purpose == 'RESET' else '/api/v1/auth/email/request/'
    result = client.post(path, {'email': 'account@example.test'}, format='json')
    assert result.status_code == 202
    assert deliver_notifications() == 1
    body = mail.outbox[-1].body
    url = next(line for line in body.splitlines() if '#token=' in line)
    return parse_qs(urlparse(url).fragment)['token'][0]


def test_reset_generic_response_single_use_and_revokes_other_sessions(account):
    user, client = account
    second = APIClient()
    second.force_login(user)
    unknown = client.post('/api/v1/auth/password/forgot/', {'email': 'absent@example.test'}, format='json')
    known = client.post('/api/v1/auth/password/forgot/', {'email': user.email}, format='json')
    assert unknown.status_code == known.status_code == 202 and unknown.json() == known.json()
    assert NotificationOutbox.objects.count() == 1
    token = request_link(client)
    payload = {'token': token, 'password': 'ChangedSynthetic!2048'}
    assert client.post('/api/v1/auth/password/reset/', payload, format='json').status_code == 200
    assert client.get('/api/v1/auth/me/').status_code == 401
    assert second.get('/api/v1/auth/me/').status_code == 401
    assert client.post('/api/v1/auth/password/reset/', payload, format='json').status_code == 400
    user.refresh_from_db()
    assert user.check_password(payload['password'])
    assert not any(token in str(row.metadata_jsonb) or payload['password'] in str(row.metadata_jsonb) for row in AuditLog.objects.all())


def test_verify_expiry_wrong_purpose_tamper_and_reuse(account):
    user, client = account
    token = request_link(client, 'VERIFY')
    assert client.post('/api/v1/auth/email/verify/', {'token': token+'tampered'}, format='json').status_code == 400
    assert client.post('/api/v1/auth/password/reset/', {'token': token, 'password': 'ChangedSynthetic!2048'}, format='json').status_code == 400
    AccountAction.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
    assert client.post('/api/v1/auth/email/verify/', {'token': token}, format='json').status_code == 400
    token = request_link(client, 'VERIFY')
    assert client.post('/api/v1/auth/email/verify/', {'token': token}, format='json').status_code == 200
    assert client.post('/api/v1/auth/email/verify/', {'token': token}, format='json').status_code == 400
    user.refresh_from_db()
    assert user.email_verified_at


def test_recovery_requires_csrf_and_has_rate_limit(account):
    user, _ = account
    strict = APIClient(enforce_csrf_checks=True)
    assert strict.post('/api/v1/auth/password/forgot/', {'email': user.email}, format='json').status_code == 403
    client = APIClient()
    statuses = [client.post('/api/v1/auth/password/forgot/', {'email': 'absent@example.test'}, format='json').status_code for _ in range(11)]
    assert statuses[-1] == 429


def test_password_change_requires_old_password_and_revokes_sessions(account):
    user, client = account
    second = APIClient(); second.force_login(user)
    endpoint = '/api/v1/auth/password/change/'
    assert client.post(endpoint, {'currentPassword': 'wrong', 'newPassword': 'ChangedSynthetic!2048'}, format='json').status_code == 400
    assert client.post(endpoint, {'currentPassword': 'SyntheticPass!2048', 'newPassword': 'ChangedSynthetic!2048'}, format='json').status_code == 200
    assert second.get('/api/v1/auth/me/').status_code == 401


def test_profile_avatar_export_ownership_and_deletion_pii(account):
    user, client = account
    patch_data = {'fullName': 'Edited Owner', 'birthDate': '1990-01-01', 'phone': 'Synthetic phone', 'marketingConsentAccepted': True}
    assert client.patch('/api/v1/auth/me/', patch_data, format='json').status_code == 200
    assert client.get('/api/v1/auth/me/').json()['data']['profile']['marketingConsent'] is True
    image = BytesIO(); Image.new('RGB', (20, 20), 'green').save(image, 'PNG')
    response = client.post('/api/v1/auth/me/avatar/', {'avatar': SimpleUploadedFile('photo.png', image.getvalue(), 'image/png')}, format='multipart')
    assert response.status_code == 200
    assert bytes(ProfileAvatar.objects.get(user=user).data).startswith(b'\xff\xd8')
    assert client.get('/api/v1/auth/me/avatar/').status_code == 200
    bad = client.post('/api/v1/auth/me/avatar/', {'avatar': SimpleUploadedFile('fake.png', b'<svg onload=alert(1)>', 'image/png')}, format='multipart')
    assert bad.status_code == 400
    other = User.objects.create_user(email='other-private@example.test')
    other_client = APIClient(); other_client.force_authenticate(other)
    assert other_client.get('/api/v1/auth/me/avatar/').status_code == 404
    export = client.get(f'/api/v1/auth/me/export/?userId={other.pk}').json()['data']
    assert export['user']['id'] == str(user.pk)
    assert client.post('/api/v1/auth/me/delete-request/', {'currentPassword': 'wrong'}, format='json').status_code == 400
    response = client.post('/api/v1/auth/me/delete-request/', {'currentPassword': 'SyntheticPass!2048', 'reason': 'Private reason not for logs'}, format='json')
    assert response.status_code == 200, response.json()
    user.refresh_from_db()
    assert user.is_deleted and not user.is_active and not user.has_usable_password()
    assert not user.profile.phone and user.profile.birth_date is None and not ProfileAvatar.objects.exists()
    assert client.get('/api/v1/auth/me/').status_code == 401
    assert not any('Private reason' in str(row.metadata_jsonb) for row in AuditLog.objects.all())


def test_active_booking_and_pending_refund_block_account_deletion(booking_context):
    user, _, payload, client = booking_context
    user.set_password('SyntheticPass!2048'); user.save()
    assert hold(client, payload).status_code == 201
    body = {'currentPassword': 'SyntheticPass!2048'}
    assert client.post('/api/v1/auth/me/delete-request/', body, format='json').json()['code'] == 'ACTIVE_BOOKINGS_OR_REFUNDS_EXIST'
    booking = Booking.objects.get()
    assert client.post(f'/api/v1/bookings/{booking.pk}/cancel/', {}, format='json').status_code == 200
    refund = Refund.objects.create(booking=booking, amount_vnd=1, status='REQUESTED')
    assert client.post('/api/v1/auth/me/delete-request/', body, format='json').status_code == 409
    refund.status = 'COMPLETED'; refund.save()
    assert client.post('/api/v1/auth/me/delete-request/', body, format='json').status_code == 200
    booking.refresh_from_db()
    assert not booking.contact_phone and booking.guests.get().full_name == 'Đã ẩn danh'
    assert booking.price_snapshot_jsonb['finalAmountVnd'] == payload['expectedAmountVnd']


def test_notification_retry_dedup_and_cancel_used_tokens(account):
    _, client = account
    client.post('/api/v1/auth/password/forgot/', {'email': 'account@example.test'}, format='json')
    with patch('apps.payment.notifications.EmailMessage.send', side_effect=OSError('sensitive provider detail')):
        assert deliver_notifications() == 0
    row = NotificationOutbox.objects.get()
    assert row.status == 'RETRY' and row.last_error == 'OSError' and row.attempts == 1
    assert deliver_notifications() == 0
    NotificationOutbox.objects.update(next_attempt_at=timezone.now())
    assert deliver_notifications() == 1 and deliver_notifications() == 0
    assert len(mail.outbox) == 1


def test_concurrent_consumption_has_only_one_success(account, transactional_db):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from django.db import connections
    from apps.identity.account_actions import consume_action
    from config.exceptions import DomainError
    user, _ = account
    action = AccountAction.objects.create(user=user, purpose='RESET', expires_at=timezone.now()+timedelta(minutes=10))
    token = action_token(action)
    barrier = Barrier(2)
    def consume():
        try:
            barrier.wait(timeout=5)
            consume_action(token, 'RESET', 'ChangedSynthetic!2048')
            return 'OK'
        except DomainError:
            return 'USED'
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: consume(), range(2))) == ['OK', 'USED']


def test_notification_worker_healthcheck_and_used_token_suppression(account, transactional_db):
    from django.core.management import call_command
    from django.core.management.base import CommandError
    from apps.inventory.models import MaintenanceHeartbeat
    user, client = account
    client.post('/api/v1/auth/password/forgot/', {'email': user.email}, format='json')
    AccountAction.objects.update(used_at=timezone.now())
    call_command('deliver_notifications')
    call_command('deliver_notifications', check=True)
    assert NotificationOutbox.objects.get().status == 'CANCELLED'
    MaintenanceHeartbeat.objects.update(last_finished_at=timezone.now()-timedelta(minutes=3))
    with pytest.raises(CommandError):
        call_command('deliver_notifications', check=True)
