from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request


class CsrfExemptOrEnforcedSessionAuthentication(SessionAuthentication):
    """Session authentication that strictly enforces CSRF on mutating requests unless test client opts out."""

    def enforce_csrf(self, request: Request) -> None:
        raw_req = getattr(request, "_request", request)
        if getattr(raw_req, "_dont_enforce_csrf_checks", False):
            return
        super().enforce_csrf(request)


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
