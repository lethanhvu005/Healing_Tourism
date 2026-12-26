from io import BytesIO

from django.core.cache import cache
from django.db.models import F, Func, IntegerField
from django.http import Http404, HttpResponse, HttpResponseNotModified
from django.utils.http import parse_etags
from django.views.decorators.http import require_safe
from PIL import Image, ImageOps

from apps.catalog.discovery import public_tours
from apps.catalog.models import TourImageContent

CARD_WIDTHS = {"400", "640", "960"}


def _card_image(image_id, digest, width):
    # Recheck the digest when reading the blob: a replacement must never be
    # cached under the previous version's key.
    data = TourImageContent.objects.filter(image_id=image_id, sha256=digest).values_list("data", flat=True).first()
    if data is None:
        raise Http404
    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as source:
            if source.width * source.height > 40_000_000:
                raise Http404
            source.draft("RGB", (width, width))
            source.thumbnail((width, width), Image.Resampling.LANCZOS)
            thumbnail = ImageOps.exif_transpose(source).convert("RGB")
            output = BytesIO()
            thumbnail.save(output, format="WEBP", quality=80, method=3)
            return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise Http404 from exc


@require_safe
def tour_image(request, image_id):
    width = request.GET.get("w")
    if width is not None and width not in CARD_WIDTHS:
        raise Http404
    # Always authorize against current publication status, including 304s and
    # warm thumbnails. The original JPEG remains available without a width.
    images = TourImageContent.objects.filter(image_id=image_id, image__tour__in=public_tours())
    if not width:
        images = images.annotate(byte_size=Func(F("data"), function="octet_length", output_field=IntegerField()))
    image = images.defer("data").first()
    if image is None:
        raise Http404
    version = f"card-v1-{image.sha256}-{width}" if width else image.sha256
    etag = f'"{version}"'
    accepted = parse_etags(request.headers.get("If-None-Match", ""))
    if etag in accepted or "*" in accepted:
        response = HttpResponseNotModified()
    elif width:
        data = cache.get_or_set(version, lambda: _card_image(image_id, image.sha256, int(width)), timeout=3600)
        response = HttpResponse(data if request.method != "HEAD" else b"", content_type="image/webp")
        response["Content-Length"] = str(len(data))
    else:
        response = HttpResponse(bytes(image.data) if request.method != "HEAD" else b"", content_type=image.content_type)
        response["Content-Length"] = str(image.byte_size)
    response["ETag"] = etag
    response["Cache-Control"] = "no-cache"
    response["X-Content-Type-Options"] = "nosniff"
    return response
