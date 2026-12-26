"""Opt-in short-lived cache for viewer-independent public JSON responses only."""
from functools import wraps
from hashlib import sha256
import json

from django.conf import settings
from django.core.cache import cache
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.permissions import SAFE_METHODS
from config.middleware import get_correlation_id


class PublicReadAuthenticationMixin:
    """Don't resolve a session until a read actually accesses request.user.

    Only use on AllowAny read-only views. DRF still authenticates on demand
    when a view reads request.user, and on every non-safe request.
    """

    def perform_authentication(self, request):
        if request.method not in SAFE_METHODS:
            super().perform_authentication(request)


def cache_public_data(view):
    """Cache rendered public data, never sessions, headers, or private objects.

    A bounded TTL is enabled only on deployed settings. The explicit callers
    have identical output for all viewers; never apply to personalized or
    booking/payment endpoints. Mutations still use the authoritative DB.
    """
    @wraps(view)
    def wrapped(self, request, *args, **kwargs):
        ttl = max(0, min(30, int(getattr(settings, "PUBLIC_READ_CACHE_SECONDS", 0))))
        path = request.get_full_path()
        if not ttl or request.method != "GET" or len(path) > 1024:
            return view(self, request, *args, **kwargs)
        namespace = f"{getattr(settings, 'ALLOW_DEMO_DATA', False)}:{path}"
        key = "public-read-v1:" + sha256(namespace.encode()).hexdigest()
        cached = cache.get(key)
        if cached is not None:
            if isinstance(cached, dict) and isinstance(cached.get("meta"), dict) and "correlationId" in cached["meta"]:
                cached["meta"]["correlationId"] = getattr(request, "correlation_id", None) or get_correlation_id()
            response = Response(cached)
            response["X-Public-Cache"] = "HIT"
            return response
        response = view(self, request, *args, **kwargs)
        if isinstance(response, Response) and response.status_code == 200:
            # Normalize serializer objects and decimals without retaining
            # request-bound data. Large results are deliberately not cached.
            payload = JSONRenderer().render(response.data)
            if len(payload) <= 512 * 1024:
                normalized = json.loads(payload)
                if isinstance(normalized, dict) and isinstance(normalized.get("meta"), dict) and "correlationId" in normalized["meta"]:
                    normalized["meta"]["correlationId"] = None
                cache.set(key, normalized, ttl)
            response["X-Public-Cache"] = "MISS"
        return response
    return wrapped


class PublicListCacheMixin(PublicReadAuthenticationMixin):
    @cache_public_data
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
