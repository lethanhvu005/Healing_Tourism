"""Bounded operational fields; host diagnostics never serialize full requests."""
from datetime import datetime, timezone
import json
import logging
import os
import re
import time
from django.conf import settings
from config.middleware import get_correlation_id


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
        logging.getLogger('healing.http').info('http_request', extra={
            'event': 'http_request', 'route': str(match.route) if match else 'unmatched',
            'method': method, 'status': response.status_code, 'duration_ms': round((time.monotonic() - start) * 1000, 2)})
        return response
