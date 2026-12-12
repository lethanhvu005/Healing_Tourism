"""Emit actionable operational alerts without exposing customer data."""

import json
import os
import urllib.error
import urllib.request

from django.core.management.base import BaseCommand, CommandError

from config.telemetry import operational_metrics


class Command(BaseCommand):
    help = "Check payment, booking, outbox and inventory health and optionally notify an HTTPS alert sink."

    def add_arguments(self, parser):
        parser.add_argument("--fail-on-critical", action="store_true")
        parser.add_argument("--notify", action="store_true", help="POST the redacted alert payload to ALERT_WEBHOOK_URL.")

    def handle(self, *args, **options):
        metrics = operational_metrics()
        alerts = metrics.get("alerts", [])
        payload = {"service": "healing-tourism-api", "alerts": alerts, "database": metrics.get("database", {})}
        self.stdout.write(json.dumps(payload, ensure_ascii=False, sort_keys=True))

        if options["notify"] and alerts:
            url = os.environ.get("ALERT_WEBHOOK_URL", "").strip()
            if not url.startswith("https://"):
                raise CommandError("ALERT_WEBHOOK_URL must be an HTTPS URL when --notify is used.")
            request = urllib.request.Request(
                url,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "healing-tourism-alerts/1"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    if response.status >= 300:
                        raise CommandError(f"Alert sink returned HTTP {response.status}.")
            except (urllib.error.URLError, TimeoutError) as exc:
                raise CommandError("Alert sink could not be reached.") from exc

        if options["fail_on_critical"] and any(a.get("severity") == "critical" for a in alerts):
            raise CommandError("Critical operational alert detected.")
