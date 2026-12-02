from io import BytesIO
from PIL import Image, UnidentifiedImageError
from django.core import signing
from django.db import transaction
from django.utils import timezone
from apps.payment.models import NotificationOutbox
from config.exceptions import DomainError


def image_bytes(upload, maximum=5*1024*1024):
    if not upload or upload.size > maximum:
        raise DomainError(detail='Chọn ảnh JPEG/PNG/WebP tối đa 5 MB.', code='INVALID_IMAGE', status_code=400)
    data = upload.read()
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP') or image.width * image.height > 16000000:
                raise ValueError()
            mime = Image.MIME[image.format]
            image.verify()
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise DomainError(detail='Ảnh không hợp lệ.', code='INVALID_IMAGE', status_code=400)
    return data, mime


def emit_event(*, key, event, user=None, email='', payload=None):
    row, _ = NotificationOutbox.objects.get_or_create(dedup_key=key, defaults={
        'recipient_user': user, 'recipient_email': email or (user.email if user else ''),
        'event_type': event, 'payload_jsonb': payload or {},
    })
    return row


def newsletter_token(subscription, purpose):
    return signing.dumps({'id': str(subscription.pk), 'version': str(subscription.token_version), 'purpose': purpose}, salt='newsletter')


@transaction.atomic
def consume_newsletter(token, purpose):
    from apps.content.models import NewsletterSubscription
    try:
        data = signing.loads(token, salt='newsletter', max_age=86400 if purpose == 'CONFIRM' else None)
        row = NewsletterSubscription.objects.select_for_update().filter(pk=data['id'], token_version=data['version']).first()
        if not row or data['purpose'] != purpose or purpose == 'CONFIRM' and row.status != 'PENDING':
            raise ValueError()
    except (signing.BadSignature, ValueError, TypeError, KeyError):
        raise DomainError(detail='Liên kết không hợp lệ hoặc đã hết hạn.', code='INVALID_NEWSLETTER_TOKEN', status_code=400)
    row.status = 'ACTIVE' if purpose == 'CONFIRM' else 'UNSUBSCRIBED'
    row.confirmed_at = timezone.now() if purpose == 'CONFIRM' else row.confirmed_at
    row.save(update_fields=['status', 'confirmed_at', 'updated_at'])
    if purpose == 'CONFIRM':
        emit_event(key=f'newsletter-active:{row.pk}:{row.token_version}', event='NEWSLETTER_ACTIVE', email=row.email, payload={'subscriptionId': str(row.pk), 'version': str(row.token_version)})
    else:
        NotificationOutbox.objects.filter(recipient_email=row.email, event_type__startswith='NEWSLETTER', status__in=['PENDING', 'RETRY']).update(status='CANCELLED')
    return row
