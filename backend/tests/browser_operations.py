"""Synthetic operations browser fixtures; refuse ordinary application databases."""
import json
import os
import sys
import time
import uuid

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.test'
import django
django.setup()
from django.conf import settings
from apps.identity.models import User
from apps.identity.mfa import generate_totp_secret, _hotp
from apps.booking.models import Booking

assert 'test' in settings.DATABASES['default']['NAME'] or 'e2e' in settings.DATABASES['default']['NAME']
mode = sys.argv[1]
if mode == 'otp':
    address = sys.argv[2]
    assert address.startswith('operations-e2e-') and address.endswith('@example.test')
    user = User.objects.get(email=address)
    print(json.dumps({'code': _hotp(user.mfa_secret, int(time.time() // 30))}))
else:
    assert mode in ('ADMIN', 'STAFF', 'CUSTOMER')
    suffix = uuid.uuid4().hex
    email = f'operations-e2e-{suffix}@example.test'
    user = User.objects.create_user(email=email, password='SyntheticOperations!2098', role=mode,
        mfa_enabled=mode == 'ADMIN', mfa_secret=generate_totp_secret() if mode == 'ADMIN' else '')
    customer = user if mode == 'CUSTOMER' else User.objects.create_user(email=f'operations-e2e-customer-{suffix}@example.test')
    booking = Booking.objects.create(user=customer, booking_code=f'OPS-{suffix[:12]}', status='PENDING_PAYMENT',
        final_amount_vnd=123456, price_snapshot_jsonb={'tourTitle': 'Synthetic operations browser order'},
        contact_name='Synthetic Guest', contact_email=customer.email)
    print(json.dumps({'email': email, 'bookingId': str(booking.pk), 'bookingCode': booking.booking_code, 'customerId': str(customer.pk)}))
