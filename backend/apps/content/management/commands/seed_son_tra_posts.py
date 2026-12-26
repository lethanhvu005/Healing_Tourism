"""Import the owner's photo journal, without fabricating user engagement."""
import json
from pathlib import Path
import uuid
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.catalog.models import Destination
from apps.content.models import CommunityPost, CommunityPostImage, CommunityPostStatus


class Command(BaseCommand):
    help = "Import 10 Son Tra journal posts from the owner's optimized WebP files."

    def add_arguments(self, parser):
        parser.add_argument("--author-email", required=True)
        parser.add_argument("--media-dir", type=Path, required=True)
        parser.add_argument("--publish", action="store_true", help="Publish only with permission for all recognizable people.")

    @transaction.atomic
    def handle(self, *args, **options):
        author = get_user_model().objects.filter(email__iexact=options["author_email"], is_active=True, is_deleted=False).first()
        if not author:
            raise CommandError("The selected active author account does not exist.")
        manifest = Path(__file__).resolve().parents[2] / "seed_data" / "son_tra_photo_posts.json"
        posts = json.loads(manifest.read_text(encoding="utf-8"))
        destinations = {"son": "son-tra-da-nang", "cay": "cay-da-di-san-son-tra", "ban": "dinh-ban-co-da-nang"}
        created_count = 0
        for index, item in enumerate(posts, 1):
            file = options["media_dir"] / item["file"]
            if not file.is_file():
                raise CommandError(f"Missing image: {file.name}")
            data = file.read_bytes()
            if len(data) > 5 * 1024 * 1024 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                raise CommandError(f"Invalid WebP file: {file.name}")
            post_id = uuid.UUID(f"f35e2700-24f0-5c30-8c3b-5159e20123{index:02d}")
            image_id = uuid.UUID(f"f35e2700-24f0-5c30-8c3b-5159e20124{index:02d}")
            dest = Destination.objects.filter(slug=destinations[item["dest"]]).first()
            post, created = CommunityPost.objects.get_or_create(id=post_id, defaults={
                "author": author, "title": item["title"], "body": item["body"] + "\n\nBài mẫu — nhật ký ảnh do chủ dự án Healing Tourism cung cấp.",
                "topic": item["topic"], "hashtags": item["tags"], "destination": dest,
                "status": CommunityPostStatus.PUBLISHED if options["publish"] else CommunityPostStatus.DRAFT,
            })
            if post.author_id != author.id:
                raise CommandError(f"Existing post {post_id} belongs to a different author.")
            CommunityPostImage.objects.get_or_create(id=image_id, defaults={
                "post": post, "data": data, "content_type": "image/webp", "alt_text": item["alt"], "sort_order": 0,
            })
            created_count += int(created)
        self.stdout.write(self.style.SUCCESS(f"Created {created_count} new posts; existing posts left unchanged."))
