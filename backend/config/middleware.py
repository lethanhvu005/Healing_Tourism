import threading
import uuid
from typing import Callable

from django.http import HttpRequest, HttpResponse

_local = threading.local()


def get_correlation_id() -> str:
    cid = getattr(_local, "correlation_id", None)
    if not cid:
        cid = str(uuid.uuid4())
        _local.correlation_id = cid
    return cid


class CorrelationIdMiddleware:
    """Attaches a UUIDv4 correlation_id to every request/response and normalizes CSRF header."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        incoming = (
            request.headers.get("X-Correlation-Id")
            or request.headers.get("X-Request-Id")
            or str(uuid.uuid4())
        )
        try:
            incoming = str(uuid.UUID(incoming))
        except (ValueError, TypeError, AttributeError):
            incoming = str(uuid.uuid4())
        _local.correlation_id = incoming
        request.correlation_id = incoming  # type: ignore[attr-defined]

        # Normalize X-CSRF-Token -> X-CSRFToken for Django CsrfViewMiddleware compatibility
        if "HTTP_X_CSRF_TOKEN" in request.META and "HTTP_X_CSRFTOKEN" not in request.META:
            request.META["HTTP_X_CSRFTOKEN"] = request.META["HTTP_X_CSRF_TOKEN"]

        response = self.get_response(request)
        if request.path.startswith(('/api/v1/auth/', '/api/v1/me/', '/api/v1/bookings/', '/api/v1/payments/', '/api/v1/operations/', '/api/v1/content/')):
            response['Cache-Control'] = 'private, no-store'
            response['X-Robots-Tag'] = 'noindex,nofollow'
        response["X-Correlation-Id"] = incoming
        response["X-Request-Id"] = incoming
        return response


class SecurityHeadersMiddleware:
    """Enforces OWASP ASVS L2 security headers (CSP, Referrer-Policy, Frame-Ancestors)."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if "Content-Security-Policy" not in response:
            if request.path.startswith("/api/v1/docs"):
                response["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                    "img-src 'self' data: https:; frame-ancestors 'none';"
                )
            else:
                response["Content-Security-Policy"] = (
                    "default-src 'self'; img-src 'self' data:; style-src 'self'; "
                    "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self';"
                )
        if "Referrer-Policy" not in response:
            response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if "X-Content-Type-Options" not in response:
            response["X-Content-Type-Options"] = "nosniff"
        if "X-Frame-Options" not in response:
            response["X-Frame-Options"] = "DENY"
        return response
