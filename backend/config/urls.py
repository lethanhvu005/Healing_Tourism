from django.contrib import admin
from django.db import DatabaseError, connection
from django.http import HttpResponseNotFound, JsonResponse
import hmac
from django.urls import include, path
from django.conf import settings
from django.urls import re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from config.telemetry import operational_metrics


def health(request):
    return JsonResponse({"status": "ok", "service": "healing-tourism-api"})


def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
            row = cursor.fetchone()
        if row and row[0] == 1:
            return JsonResponse({"status": "ready", "database": "ok", "service": "healing-tourism-api"})
    except DatabaseError:
        return JsonResponse(
            {"status": "not_ready", "database": "error", "service": "healing-tourism-api"},
            status=503,
        )
    return JsonResponse(
        {"status": "not_ready", "database": "error", "service": "healing-tourism-api"},
        status=503,
    )


def metrics(request):
    """Authenticated operational metrics for an external monitor.

    The endpoint is intentionally 404 when no token is configured, so an
    accidentally published development service does not expose database
    counters. Production/staging should provide ``METRICS_TOKEN`` through the
    secret manager and send it in ``X-Metrics-Token`` from the monitor.
    """
    configured = getattr(settings, 'METRICS_TOKEN', '')
    supplied = request.headers.get('X-Metrics-Token', '')
    if not configured or not hmac.compare_digest(configured, supplied):
        return HttpResponseNotFound()
    response = JsonResponse({'service': 'healing-tourism-api', **operational_metrics()})
    response['Cache-Control'] = 'no-store'
    return response


from apps.booking.views import MyBookingsListView
from apps.catalog.search_views import GlobalSearchView, TourFilterOptionsView
from apps.catalog.seo import robots, sitemap

urlpatterns = [
    path('robots.txt', robots),
    path('sitemap.xml', sitemap),
    path("admin/", admin.site.urls),
    path("api/v1/health/", health),
    path("api/v1/ready/", readiness),
    path("api/v1/health/ready/", readiness),
    path("api/v1/metrics/", metrics),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/auth/", include("apps.identity.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/tours/filter-options/", TourFilterOptionsView.as_view(), name="tours-filter-options"),
    path("api/v1/search/", GlobalSearchView.as_view(), name="global-search"),
    path("api/v1/community/", include("apps.content.experiences_urls")),
    path("api/v1/", include("apps.partner.guide_urls")),
    path("api/v1/me/favorites/", include("apps.content.urls")),
    path("api/v1/me/bookings/", MyBookingsListView.as_view()),
    path("api/v1/bookings/", include("apps.booking.urls")),
    path("api/v1/operations/", include("apps.booking.operations_urls")),
    path("api/v1/partner/", include("apps.partner.urls")),
    path('api/v1/content/', include('apps.content.community_urls')),
    path("api/v1/payments/", include("apps.payment.urls")),
]

if getattr(settings, 'SERVE_FRONTEND', False):
    from config.frontend import frontend
    urlpatterns.append(re_path(r'^(?P<path>.*)$', frontend))
