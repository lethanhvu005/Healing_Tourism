from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseNotModified
from django.utils.http import parse_etags
from django.views.decorators.http import require_safe
from django.db.models import F, Func, IntegerField

from apps.catalog.models import TourImageContent
from apps.catalog.discovery import public_tours


@require_safe
def tour_image(request, image_id):
    images = TourImageContent.objects.filter(image_id=image_id, image__tour__in=public_tours())
    if not getattr(settings, "ALLOW_DEMO_DATA", False):
        images = images.filter(image__tour__is_demo_data=False)
    image = images.defer('data').annotate(byte_size=Func(F('data'), function='octet_length', output_field=IntegerField())).first()
    if image is None:
        raise Http404
    etag = f'"{image.sha256}"'
    accepted = parse_etags(request.headers.get("If-None-Match", ""))
    if etag in accepted or "*" in accepted:
        response = HttpResponseNotModified()
    else:
        response = HttpResponse(bytes(image.data) if request.method != "HEAD" else b"", content_type=image.content_type)
        response["Content-Length"] = str(image.byte_size)
    response["ETag"] = etag
    # Revalidate visibility so unpublished tours don't remain publicly cached.
    response["Cache-Control"] = "no-cache"
    response["X-Content-Type-Options"] = "nosniff"
    return response
