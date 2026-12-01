from datetime import timedelta
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.identity.models import AccountAction, AuditLog, User
from apps.payment.models import NotificationOutbox
from config.exceptions import DomainError


def invalid_link():
    raise DomainError(detail='Liên kết không hợp lệ, đã dùng hoặc hết hạn.', code='INVALID_ACCOUNT_TOKEN', status_code=400)


def action_token(action):
    # Only an opaque UUID is stored. A signature is generated at delivery time, never logged.
    return signing.dumps({'id': str(action.pk), 'purpose': action.purpose}, salt='account-action')


@transaction.atomic
def request_action(email, purpose):
    user = User.objects.select_for_update().filter(email=email.strip().lower(), is_active=True, is_deleted=False).first()
    if not user or (purpose == 'VERIFY' and user.email_verified_at):
        return
    now = timezone.now()
    if user.account_actions.filter(purpose=purpose, created_at__gt=now-timedelta(hours=1)).count() >= 3:
        return  # Generic response also applies to per-account cooldown.
    user.account_actions.filter(purpose=purpose, used_at__isnull=True).update(used_at=now)
    action = AccountAction.objects.create(user=user, purpose=purpose, expires_at=now+timedelta(minutes=30 if purpose == 'RESET' else 1440))
    NotificationOutbox.objects.create(dedup_key=f'account:{action.pk}', recipient_email=user.email,
        event_type='ACCOUNT_ACTION', payload_jsonb={'actionId': str(action.pk)})


@transaction.atomic
def consume_action(token, purpose, password=None):
    try:
        payload = signing.loads(token, salt='account-action', max_age=86400)
        if not isinstance(payload, dict) or payload.get('purpose') != purpose:
            invalid_link()
        ref = AccountAction.objects.filter(pk=payload.get('id'), purpose=purpose).values('user_id').first()
    except (signing.BadSignature, ValueError, TypeError, ValidationError):
        invalid_link()
    if not ref:
        invalid_link()
    user = User.objects.select_for_update().get(pk=ref['user_id'])
    action = AccountAction.objects.select_for_update().get(pk=payload['id'])
    if action.used_at or action.expires_at <= timezone.now() or not user.is_active or user.is_deleted:
        invalid_link()
    if purpose == 'RESET':
        validate_password(password, user)
        user.set_password(password)
        user.save(update_fields=['password', 'updated_at'])
        user.account_actions.filter(used_at__isnull=True).update(used_at=timezone.now())
    else:
        user.email_verified_at = timezone.now()
        user.save(update_fields=['email_verified_at', 'updated_at'])
    action.used_at = timezone.now()
    action.save(update_fields=['used_at'])
    AuditLog.objects.create(actor=user, action='ACCOUNT_'+purpose+'_COMPLETED', target_type='User', target_id=str(user.pk), correlation_id='')
    return user


@transaction.atomic
def change_password(user, current, new):
    user = User.objects.select_for_update().get(pk=user.pk)
    if not user.check_password(current):
        raise DomainError(detail='Mật khẩu hiện tại chưa đúng.', code='INVALID_CURRENT_PASSWORD', status_code=400)
    validate_password(new, user)
    user.set_password(new)
    user.save(update_fields=['password', 'updated_at'])
    user.account_actions.filter(used_at__isnull=True).update(used_at=timezone.now())
    AuditLog.objects.create(actor=user, action='PASSWORD_CHANGED', target_type='User', target_id=str(user.pk), correlation_id='')
