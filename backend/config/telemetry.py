"""Bounded operational fields; host diagnostics never serialize full requests."""
from datetime import datetime, timezone
import json
import logging
import os
import re
import threading
import time
from django.conf import settings
from config.middleware import get_correlation_id


_metrics_lock = threading.Lock()
_request_metrics = {
    'requests_total': 0,
    'responses_5xx_total': 0,
    'duration_ms_total': 0.0,
    'duration_ms_max': 0.0,
}


def observe_request(*, status: int, duration_ms: float) -> None:
    """Record bounded process-local RED metrics without retaining request data.

    The database-backed counters exposed by ``operational_metrics`` complement
    these process counters. A process restart resets only the in-memory timing
    window; the endpoint makes that explicit so an external monitor can attach
    its own scrape timestamps.
    """
    with _metrics_lock:
        _request_metrics['requests_total'] += 1
        if status >= 500:
            _request_metrics['responses_5xx_total'] += 1
        _request_metrics['duration_ms_total'] += float(duration_ms)
        _request_metrics['duration_ms_max'] = max(_request_metrics['duration_ms_max'], float(duration_ms))


def request_metrics() -> dict:
    with _metrics_lock:
        result = dict(_request_metrics)
    count = result['requests_total']
    result['duration_ms_avg'] = round(result['duration_ms_total'] / count, 2) if count else 0.0
    result['duration_ms_total'] = round(result['duration_ms_total'], 2)
    result['duration_ms_max'] = round(result['duration_ms_max'], 2)
    return result


def operational_metrics() -> dict:
    """Return bounded, database-derived counters used by health monitoring.

    Failures are represented in the response instead of being hidden behind a
    green health check. This function intentionally returns counts and ages,
    never customer names, contact details, payment payloads or tokens.
    """
    from django.db import DatabaseError
    from django.utils import timezone as django_timezone

    now = django_timezone.now()
    result = {'generated_at': now.isoformat(), 'process': request_metrics(), 'database': {}, 'alerts': []}
    try:
        from apps.booking.models import Booking
        from apps.inventory.models import InventoryHold
        from apps.payment.models import NotificationOutbox, Payment, Refund

        expired_holds = InventoryHold.objects.filter(status='ACTIVE', expires_at__lt=now).count()
        pending_outbox = NotificationOutbox.objects.filter(status='PENDING').count()
        failed_outbox = NotificationOutbox.objects.filter(status='FAILED').count()
        exception_bookings = Booking.objects.filter(status='EXCEPTION_RECONCILE').count()
        payment_exceptions = Payment.objects.filter(status='RECONCILE_REQUIRED').count()
        refund_exceptions = Refund.objects.filter(status='RECONCILE_REQUIRED').count()
        result['database'] = {
            'status': 'ok',
            'expired_active_holds': expired_holds,
            'pending_outbox': pending_outbox,
            'failed_outbox': failed_outbox,
            'exception_reconcile_bookings': exception_bookings,
            'payment_reconcile_required': payment_exceptions,
            'refund_reconcile_required': refund_exceptions,
        }
        if exception_bookings or payment_exceptions or refund_exceptions:
            result['alerts'].append({
                'severity': 'critical',
                'code': 'PAYMENT_RECONCILIATION_QUEUE',
                'message': 'A payment or booking requires operator reconciliation.',
            })
        if failed_outbox:
            result['alerts'].append({
                'severity': 'critical',
                'code': 'OUTBOX_DELIVERY_FAILED',
                'message': 'Notification outbox contains failed deliveries.',
            })
        if expired_holds:
            result['alerts'].append({
                'severity': 'warning',
                'code': 'EXPIRED_HOLDS_PENDING',
                'message': 'Expired inventory holds are waiting for the expiry worker.',
            })
        if pending_outbox:
            result['alerts'].append({
                'severity': 'warning',
                'code': 'OUTBOX_PENDING',
                'message': 'Notification outbox contains pending deliveries.',
            })
    except DatabaseError:
        result['database'] = {'status': 'error'}
        result['alerts'].append({
            'severity': 'critical',
            'code': 'DATABASE_UNAVAILABLE',
            'message': 'Operational metrics could not query PostgreSQL.',
        })
    return result


def diagnostic_host(value):
    """Only bounded host syntax; credentials, URLs and control characters redact."""
    if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:\[\]-]{1,255}', value):
        return value
    return '[redacted-or-missing]'


class SafeJsonFormatter(logging.Formatter):
    def format(self, record):
        result = {'timestamp': datetime.now(timezone.utc).isoformat(), 'level': record.levelname,
                  'logger': record.name, 'correlationId': get_correlation_id()}
        # Only the timing middleware below emits this schema. Third-party error
        # messages may contain passwords, reset URLs or SMTP response content.
        if record.name == 'healing.http' and getattr(record, 'event', '') == 'http_request':
            result.update(event='http_request', route=record.route, method=record.method,
                          status=record.status, durationMs=record.duration_ms)
        else:
            result['event'] = 'application_log'
        if record.name == 'django.security.DisallowedHost':
            request = getattr(record, 'request', None)
            meta = getattr(request, 'META', {})
            # Diagnose the deployed allowlist without restoring raw exception
            # messages (which include request URLs). Never change host validation.
            result.update(event='disallowed_host',
                          requestHost=diagnostic_host(meta.get('HTTP_HOST')),
                          forwardedHost=diagnostic_host(meta.get('HTTP_X_FORWARDED_HOST')),
                          allowedHosts=[diagnostic_host(host) for host in settings.ALLOWED_HOSTS[:20]],
                          renderHostname=diagnostic_host(os.environ.get('RENDER_EXTERNAL_HOSTNAME')),
                          useForwardedHost=bool(settings.USE_X_FORWARDED_HOST))
        if record.exc_info:
            result['exceptionType'] = record.exc_info[0].__name__
        return json.dumps(result)


class RequestTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        match = getattr(request, 'resolver_match', None)
        method = request.method if request.method in ('GET', 'HEAD', 'POST', 'PATCH', 'PUT', 'DELETE', 'OPTIONS') else 'OTHER'
        duration_ms = round((time.monotonic() - start) * 1000, 2)
        observe_request(status=response.status_code, duration_ms=duration_ms)
        logging.getLogger('healing.http').info('http_request', extra={
            'event': 'http_request', 'route': str(match.route) if match else 'unmatched',
            'method': method, 'status': response.status_code, 'duration_ms': duration_ms})
        return response
