import time
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone
from apps.inventory.models import MaintenanceHeartbeat
from apps.payment.notifications import deliver_notifications


class Command(BaseCommand):
    help = 'Dispatch durable email outbox with bounded retries; local default writes ignored email files.'

    def add_arguments(self, parser):
        parser.add_argument('--loop', action='store_true')
        parser.add_argument('--interval', type=float, default=30)
        parser.add_argument('--check', action='store_true')

    def handle(self, *args, **options):
        if options['check']:
            heartbeat = MaintenanceHeartbeat.objects.filter(name='deliver_notifications').first()
            if not heartbeat or not heartbeat.last_finished_at or (timezone.now()-heartbeat.last_finished_at).total_seconds() > 90 or heartbeat.last_error:
                raise CommandError('Notification worker heartbeat is missing, stale or failed')
            self.stdout.write('Notification worker healthy')
            return
        if not 0.1 <= options['interval'] <= 60:
            raise CommandError('Interval must be between 0.1 and 60 seconds')
        while True:
            close_old_connections()
            heartbeat, _ = MaintenanceHeartbeat.objects.get_or_create(name='deliver_notifications')
            heartbeat.last_started_at = timezone.now()
            heartbeat.save()
            try:
                count = deliver_notifications()
                heartbeat.last_error = ''
                self.stdout.write(f'notification_batch sent={count}')
            except Exception as exc:
                heartbeat.last_error = type(exc).__name__[:80]
                self.stderr.write(f'notification_batch failed={heartbeat.last_error}')
            heartbeat.last_finished_at = timezone.now()
            heartbeat.save()
            if not options['loop']:
                if heartbeat.last_error:
                    raise CommandError('Notification batch failed')
                return
            time.sleep(options['interval'])
