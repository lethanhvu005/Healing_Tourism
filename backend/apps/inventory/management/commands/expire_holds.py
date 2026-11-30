import logging
import time
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone
from apps.booking.services import release_expired_holds
from apps.inventory.models import MaintenanceHeartbeat

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Expire inventory holds once, or continuously with a database heartbeat."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")
        parser.add_argument("--interval", type=float, default=30)
        parser.add_argument("--batch-size", type=int, default=100)
        parser.add_argument("--check", action="store_true")
        parser.add_argument("--max-age", type=int, default=90)

    def handle(self, *args, **options):
        if options["check"]:
            heartbeat = MaintenanceHeartbeat.objects.filter(name="expire_holds").first()
            if not heartbeat or not heartbeat.last_finished_at or heartbeat.last_error or heartbeat.last_finished_at < timezone.now()-timedelta(seconds=options["max_age"]):
                raise CommandError("Hold expiry worker is missing, stale or failing.")
            self.stdout.write("Hold expiry worker healthy")
            return
        if not 0.1 <= options["interval"] <= 3600 or not 1 <= options["batch_size"] <= 1000:
            raise CommandError("Interval must be 0.1–3600 seconds; batch size must be 1–1000.")
        while True:
            close_old_connections()
            try:
                MaintenanceHeartbeat.objects.update_or_create(name="expire_holds", defaults={"last_started_at": timezone.now()})
                count = release_expired_holds(options["batch_size"])
                MaintenanceHeartbeat.objects.filter(name="expire_holds").update(last_finished_at=timezone.now(), last_error="", released_count=count)
                logger.info("Hold expiry completed: released=%s", count)
            except Exception as exc:
                logger.exception("Hold expiry failed")
                try:
                    MaintenanceHeartbeat.objects.filter(name="expire_holds").update(last_error=type(exc).__name__)
                except Exception:
                    logger.error("Cannot update hold expiry heartbeat")
                if not options["loop"]:
                    raise CommandError("Hold expiry failed; inspect worker logs.") from exc
            if not options["loop"]:
                break
            try:
                time.sleep(options["interval"])
            except KeyboardInterrupt:
                break
        close_old_connections()
