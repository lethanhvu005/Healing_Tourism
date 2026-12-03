"""Bounded operational fields; never serialize request URLs, headers or bodies."""
from datetime import datetime, timezone
import json
import logging
import time
from config.middleware import get_correlation_id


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
