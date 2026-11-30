from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request


class CsrfExemptOrEnforcedSessionAuthentication(SessionAuthentication):
    """Session authentication that enforces CSRF when enforce_csrf_checks is True on the request."""

    def enforce_csrf(self, request: Request) -> None:
        raw_req = getattr(request, "_request", request)
        if getattr(raw_req, "_dont_enforce_csrf_checks", False):
            return
        # If CSRF cookie is present and request is mutating, enforce CSRF
        if settings_enforce_csrf(raw_req):
            super().enforce_csrf(request)


def settings_enforce_csrf(raw_req: object) -> bool:
    cookies = getattr(raw_req, "COOKIES", {}) or {}
    return "ht_csrf" in cookies or "csrftoken" in cookies


try:
    from drf_spectacular.extensions import OpenApiAuthenticationExtension

    class CsrfSessionAuthScheme(OpenApiAuthenticationExtension):
        target_class = "apps.identity.authentication.CsrfExemptOrEnforcedSessionAuthentication"
        name = "cookieAuth"

        def get_security_definition(self, auto_schema):
            return {
                "type": "apiKey",
                "in": "cookie",
                "name": "ht_session",
            }
except ImportError:
    pass
