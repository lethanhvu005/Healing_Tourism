import hashlib
import struct
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse

from apps.catalog.models import Tour, TourImage, TourImageContent


def jpeg_dimensions(data):
    """Read JPEG SOF dimensions without changing the original encoded bytes."""
    if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        raise CommandError("Expected an original JPEG file.")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 255:
            break
        while offset < len(data) and data[offset] == 255:
            offset += 1
        marker = data[offset]
        offset += 1
        if marker in (0xDA, 0xD9):
            break
        length = struct.unpack(">H", data[offset:offset + 2])[0]
        if length < 2 or offset + length > len(data):
            break
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[offset + 3:offset + 7])
            return width, height
        offset += length
    raise CommandError("Cannot read JPEG dimensions.")


class Command(BaseCommand):
    help = "Store an original JPEG cover directly in PostgreSQL (no filesystem media dependency)."

    def add_arguments(self, parser):
        parser.add_argument("--tour", required=True, help="Existing tour slug")
        parser.add_argument("--file", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        source = Path(options["file"])
        if not source.is_file() or source.stat().st_size > 20 * 1024 * 1024:
            raise CommandError("JPEG must exist and be at most 20 MB.")
        data = source.read_bytes()
        width, height = jpeg_dimensions(data)
        try:
            tour = Tour.objects.select_for_update().get(slug=options["tour"])
        except Tour.DoesNotExist as exc:
            raise CommandError("Tour does not exist.") from exc
        cover = tour.images.filter(is_cover=True).first()
        if cover is None:
            cover = TourImage.objects.create(tour=tour, alt_text=tour.title, is_cover=True)
        TourImageContent.objects.update_or_create(image=cover, defaults={
            "data": data, "content_type": "image/jpeg", "sha256": hashlib.sha256(data).hexdigest(),
        })
        cover.image_url = reverse("catalog-tour-image", kwargs={"image_id": cover.pk})
        cover.width, cover.height = width, height
        cover.save(update_fields=["image_url", "width", "height"])
        self.stdout.write(self.style.SUCCESS(f"Stored {len(data)} bytes ({width}x{height}) in DB: {cover.image_url}"))
