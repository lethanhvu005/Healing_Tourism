"""E2E subprocess helper: deliver only synthetic account mail using in-memory transport."""
import os
import sys
import json
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.test'
import django
django.setup()
from django.conf import settings
from django.core import mail
from apps.payment.notifications import deliver_notifications

address = sys.argv[1]
assert address.startswith('account-e2e-') and address.endswith('@example.test')
assert settings.EMAIL_BACKEND == 'django.core.mail.backends.locmem.EmailBackend'
assert 'test' in settings.DATABASES['default']['NAME'] or 'e2e' in settings.DATABASES['default']['NAME']
deliver_notifications()
messages = [message for message in mail.outbox if message.to == [address]]
link = next(line for line in messages[-1].body.splitlines() if '#token=' in line)
print(json.dumps({'link': link}))
