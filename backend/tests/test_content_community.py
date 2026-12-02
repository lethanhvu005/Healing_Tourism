import io
from datetime import timedelta
from unittest.mock import patch
import pytest
from PIL import Image
from django.contrib import admin as django_admin
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction, connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient
from apps.booking.models import Booking
from apps.content.models import ContentEntry, ContentAsset, ContentRevision, Review, ReviewImage, ReviewReport, NewsletterSubscription
from apps.content.services import emit_event, newsletter_token, consume_newsletter
from apps.identity.models import User
from apps.payment.models import NotificationOutbox
from apps.payment.notifications import deliver_notifications
from apps.support.models import SupportTicket
from tests.test_checkout_recovery_and_worker import booking_context
from tests.test_operations import client_for


@pytest.fixture(autouse=True)
def clear_rates():
    cache.clear()


def png():
    stream = io.BytesIO(); Image.new('RGB', (8, 8), 'green').save(stream, format='PNG')
    return stream.getvalue()


@pytest.mark.django_db
def test_cms_admin_publication_revision_media_metadata_and_hidden_drafts():
    operator = User.objects.create_user(email='cms-admin@example.test', role='ADMIN')
    client = client_for(operator)
    assert client_for(operator, False).get('/admin/content/contententry/').status_code == 302
    data = {'kind': 'POST', 'slug': 'cms-test', 'title': 'DB article', 'summary': 'DB summary', 'blocks': '[{"type":"paragraph","text":"<script>literal</script>"}]', 'status': 'DRAFT', 'sort_order': 0}
    assert client.post('/admin/content/contententry/add/', data).status_code == 302
    entry = ContentEntry.objects.get(slug='cms-test')
    assert ContentRevision.objects.filter(entry=entry).count() == 1
    assert APIClient().get('/api/v1/content/entries/cms-test/').status_code == 404
    assert b'cms-test' not in APIClient().get('/sitemap.xml').content
    data['status'] = 'PUBLISHED'
    assert client.post(f'/admin/content/contententry/{entry.pk}/change/', data).status_code == 302
    assert APIClient().get('/api/v1/content/entries/cms-test/').json()['title'] == 'DB article'
    assert APIClient().get('/api/v1/catalog/metadata/', {'path': '/blog/cms-test'}).json()['status'] == 200
    assert b'/blog/cms-test' in APIClient().get('/sitemap.xml').content
    assert client.post('/admin/content/contentasset/add/', {'label': 'DB original', 'upload': SimpleUploadedFile('original.png', png(), content_type='image/png')}).status_code == 302
    asset = ContentAsset.objects.get()
    assert bytes(asset.data) == png()
    url = f'/api/v1/content/assets/{asset.pk}/'
    assert APIClient().get(url).status_code == 404
    ContentEntry.objects.filter(pk=entry.pk).update(image=asset)
    assert APIClient().get(url).content == png()
    ContentEntry.objects.filter(pk=entry.pk).update(status='HIDDEN')
    assert APIClient().get(url).status_code == 404
    assert APIClient().get('/api/v1/catalog/metadata/', {'path': '/blog/cms-test'}).json()['status'] == 404


@pytest.mark.parametrize('blocks', [[{'type': 'html', 'text': '<script>x</script>'}], [{'type': 'link', 'text': 'x', 'url': 'javascript:alert(1)'}], [{'type': 'link', 'text': 'x', 'url': 'https://['}], [{'type': 'link', 'text': 'x', 'url': '//evil.test'}]])
def test_rich_text_rejects_html_and_unsafe_links(blocks):
    from apps.content.models import validate_blocks
    with pytest.raises(ValidationError):
        validate_blocks(blocks)


def test_review_eligibility_moderation_images_reports_and_provider_isolation(booking_context):
    user, departure, _, client = booking_context
    booking = Booking.objects.create(user=user, departure=departure, booking_code='REVIEW-COMPLETE', status='CONFIRMED')
    url = '/api/v1/content/reviews/'
    body = {'bookingId': str(booking.pk), 'rating': 5, 'comment': '<img onerror=alert(1)> Actual opinion'}
    assert client.post(url, body, format='json').status_code == 404
    booking.status = 'COMPLETED'; booking.save()
    other = client_for(User.objects.create_user(email='other-review@example.test'))
    assert other.post(url, body, format='json').status_code == 404
    assert client.post(url, {**body, 'rating': 6}, format='json').status_code == 400
    response = client.post(url, {**body, 'images': SimpleUploadedFile('trip.png', png(), content_type='image/png')}, format='multipart')
    assert response.status_code == 201, response.data
    review = Review.objects.get(booking=booking)
    image_url = f'/api/v1/content/review-images/{review.images.get().pk}/'
    assert client.post(url, body, format='json').status_code == 409
    listing = f'/api/v1/content/reviews/tour/{departure.tour.slug}/'
    assert APIClient().get(listing).json()['data'] == []
    assert APIClient().get(image_url).status_code == 404
    operator = client_for(User.objects.create_user(email='review-moderator@example.test', role='ADMIN'))
    assert operator.get(image_url).content == png()
    assert operator.post(f'/admin/content/review/{review.pk}/change/', {'status': 'PUBLISHED'}).status_code == 302
    with CaptureQueriesContext(connection) as queries:
        row = APIClient().get(listing).json()['data'][0]
    assert not any('content_reviewimage' in q['sql'] and '."data"' in q['sql'] for q in queries)
    assert row['verifiedParticipant'] and row['rating'] == 5
    departure.tour.refresh_from_db()
    assert departure.tour.review_count == 1 and departure.tour.rating_avg == 5
    assert APIClient().get(image_url).content == png()
    for _ in range(2):
        assert other.post(f'/api/v1/content/reviews/{review.pk}/report/', {'text': 'Synthetic report'}, format='json').status_code == 202
    assert ReviewReport.objects.count() == 1
    wrong_partner = client_for(User.objects.create_user(email='wrong-provider@example.test', role='PARTNER'))
    assert wrong_partner.post(f'/api/v1/content/reviews/{review.pk}/reply/', {'text': 'Wrong owner'}, format='json').status_code == 404
    owner = client_for(departure.tour.partner.user)
    assert owner.post(f'/api/v1/content/reviews/{review.pk}/reply/', {'text': 'Verified provider response'}, format='json').status_code == 200
    assert operator.post(f'/admin/content/review/{review.pk}/change/', {'status': 'HIDDEN'}).status_code == 302
    departure.tour.refresh_from_db()
    assert departure.tour.review_count == 0
    assert APIClient().get(image_url).status_code == 404


@pytest.mark.django_db
def test_tickets_contact_ownership_staff_thread_inbox_and_csrf():
    anonymous = APIClient(enforce_csrf_checks=True)
    body = {'subject': 'Support request', 'message': 'Details only owner may read', 'email': 'contact@example.test'}
    assert anonymous.post('/api/v1/content/tickets/', body, format='json').status_code == 403
    token = anonymous.get('/api/v1/auth/csrf/').json()['csrfToken']
    assert anonymous.post('/api/v1/content/tickets/', body, format='json', HTTP_X_CSRFTOKEN=token).status_code == 201
    assert anonymous.get('/api/v1/content/tickets/').status_code == 401
    owner = User.objects.create_user(email='ticket-owner@example.test')
    client = client_for(owner)
    response = client.post('/api/v1/content/tickets/', body, format='json')
    assert response.status_code == 201
    pk = response.json()['id']; url = f'/api/v1/content/tickets/{pk}/'
    stranger = client_for(User.objects.create_user(email='ticket-stranger@example.test'))
    assert stranger.get(url).status_code == 404
    assert stranger.post(url, {'message': 'Attempt reply', 'expectedStatus': 'OPEN'}, format='json').status_code == 404
    assert client.post(url, {'message': 'Try changing status', 'expectedStatus': 'OPEN', 'status': 'CLOSED'}, format='json').status_code == 403
    staff = client_for(User.objects.create_user(email='ticket-staff@example.test', role='STAFF'))
    assert staff.post(url, {'message': 'Operator answer', 'expectedStatus': 'OPEN', 'status': 'IN_PROGRESS'}, format='json').status_code == 200
    assert staff.post(url, {'message': 'Stale answer', 'expectedStatus': 'OPEN'}, format='json').status_code == 409
    assert len(client.get(url).json()['messages']['data']) == 2
    inbox = client.get('/api/v1/content/inbox/').json()['data']
    assert {r['event'] for r in inbox} == {'SUPPORT_RECEIVED', 'SUPPORT_UPDATED'}
    notice_url = f'/api/v1/content/inbox/{inbox[0]["id"]}/'
    assert stranger.post(notice_url).status_code == 404
    assert client.post(notice_url).status_code == 200
    assert client.get(notice_url).json()['data'][0]['read']
    assert deliver_notifications() == 3
    assert any('Operator answer' in email.body and email.to == [owner.email] for email in mail.outbox)
    assert any('/contact' in email.body and email.to == ['contact@example.test'] for email in mail.outbox)


@pytest.mark.django_db
def test_newsletter_double_consent_unsubscribe_delivery_and_rollback():
    client = APIClient()
    assert client.post('/api/v1/content/newsletter/', {'email': 'newsletter@example.test', 'consent': False}, format='json').status_code == 400
    payload = {'email': 'newsletter@example.test', 'consent': True}
    for _ in range(2):
        assert client.post('/api/v1/content/newsletter/', payload, format='json').status_code == 202
    sub = NewsletterSubscription.objects.get()
    assert sub.status == 'PENDING' and NotificationOutbox.objects.count() == 1
    with patch('apps.payment.notifications.EmailMessage.send', return_value=0):
        assert deliver_notifications() == 0
    row = NotificationOutbox.objects.get()
    assert row.status == 'RETRY'
    NotificationOutbox.objects.update(next_attempt_at=timezone.now()-timedelta(seconds=1))
    assert deliver_notifications() == 1
    assert deliver_notifications() == 0
    assert len(mail.outbox) == 1 and '#action=CONFIRM&token=' in mail.outbox[0].body
    token = newsletter_token(sub, 'CONFIRM')
    assert client.post('/api/v1/content/newsletter/confirm/', {'token': token+'bad', 'action': 'CONFIRM'}, format='json').status_code == 400
    assert client.post('/api/v1/content/newsletter/confirm/', {'token': token, 'action': 'CONFIRM'}, format='json').json()['status'] == 'ACTIVE'
    assert client.post('/api/v1/content/newsletter/confirm/', {'token': token, 'action': 'CONFIRM'}, format='json').status_code == 400
    assert deliver_notifications() == 1
    assert '#action=UNSUBSCRIBE&token=' in mail.outbox[-1].body
    assert consume_newsletter(newsletter_token(sub, 'UNSUBSCRIBE'), 'UNSUBSCRIBE').status == 'UNSUBSCRIBED'
    with pytest.raises(RuntimeError), transaction.atomic():
        emit_event(key='rollback-proof', event='SUPPORT_UPDATED', email='rollback@example.test')
        raise RuntimeError('Transaction aborted')
    assert not NotificationOutbox.objects.filter(dedup_key='rollback-proof').exists()


def test_schedule_refund_events_are_owned_deduplicated_and_transactional(booking_context):
    from apps.inventory.models import TourDeparture
    from apps.payment.models import Payment, Refund
    user, departure, _, _ = booking_context
    booking = Booking.objects.create(user=user, departure=departure, booking_code='EVENT-BOOKING', status='CONFIRMED')
    replacement = TourDeparture.objects.create(tour=departure.tour, start_date=departure.start_date+timedelta(days=2), end_date=departure.end_date+timedelta(days=2), max_capacity=1)
    with transaction.atomic():
        booking.departure = replacement
        booking.save()
    assert NotificationOutbox.objects.filter(recipient_user=user, event_type='SCHEDULE_CHANGED').count() == 1
    with pytest.raises(RuntimeError), transaction.atomic():
        booking.departure = departure; booking.save()
        raise RuntimeError('Rollback schedule transaction')
    assert NotificationOutbox.objects.filter(event_type='SCHEDULE_CHANGED').count() == 1
    payment = Payment.objects.create(booking=booking, payment_code='EVENT-TEST', amount_due_vnd=10000, amount_paid_vnd=10000, status='SUCCEEDED')
    with transaction.atomic():
        refund = Refund.objects.create(booking=booking, payment=payment, amount_vnd=1000, status='APPROVED')
        refund.save()
    assert NotificationOutbox.objects.filter(event_type='REFUND_APPROVED').count() == 1
    refund.status = 'COMPLETED'; refund.save()
    assert not NotificationOutbox.objects.filter(event_type='REFUND_COMPLETED').exists()
    refund.provider_refund_ref = 'synthetic-verified-provider-ref'; refund.save()
    assert NotificationOutbox.objects.filter(recipient_user=user, event_type='REFUND_COMPLETED').count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize('verified', [False, True])
def test_account_deletion_respects_newsletter_email_ownership(verified):
    from apps.identity.services import request_account_deletion
    user = User.objects.create_user(email='privacy-newsletter@example.test', password='Synthetic-privacy-password-42')
    if verified:
        user.email_verified_at = timezone.now()
        user.save(update_fields=['email_verified_at'])
    sub = NewsletterSubscription.objects.create(email=user.email, status='ACTIVE', consent_at=timezone.now())
    notice = emit_event(key='privacy-newsletter', event='NEWSLETTER_ACTIVE', email=user.email)
    owned = emit_event(key='privacy-owned', event='SUPPORT_RECEIVED', user=user)
    request_account_deletion(user=user, current_password='Synthetic-privacy-password-42')
    sub.refresh_from_db(); notice.refresh_from_db(); owned.refresh_from_db()
    assert owned.status == 'CANCELLED' and owned.recipient_email == ''
    assert sub.status == ('UNSUBSCRIBED' if verified else 'ACTIVE')
    assert notice.status == ('CANCELLED' if verified else 'PENDING')
