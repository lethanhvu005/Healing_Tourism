"""Synthetic browser helpers restricted to the isolated E2E database."""
import os
import sys
import json
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.test'
import django
django.setup()
from django.conf import settings
assert 'test' in settings.DATABASES['default']['NAME'] or 'e2e' in settings.DATABASES['default']['NAME']
from apps.booking.models import Booking
from apps.inventory.models import TourDeparture
from apps.content.models import NewsletterSubscription
from apps.payment.notifications import deliver_notifications
from django.core import mail

if sys.argv[1] == 'completed':
    booking = Booking.objects.get(pk=sys.argv[2], booking_code__startswith='OPS-', user__email__startswith='operations-e2e-')
    departure = TourDeparture.objects.filter(tour__status='PUBLISHED').select_related('tour').first()
    assert departure
    booking.departure = departure
    booking.status = 'COMPLETED'
    booking.save()
    print(json.dumps({'slug': departure.tour.slug}))
elif sys.argv[1] == 'newsletter':
    email = sys.argv[2]
    assert email.startswith('newsletter-e2e-') and email.endswith('@example.test')
    assert settings.EMAIL_BACKEND == 'django.core.mail.backends.locmem.EmailBackend'
    deliver_notifications(batch_size=500)
    messages = [m for m in mail.outbox if m.to == [email]]
    print(json.dumps({'link': next(line for line in messages[-1].body.splitlines() if '#action=' in line), 'status': NewsletterSubscription.objects.get(email=email).status}))
else:
    raise ValueError('Unknown helper action')
