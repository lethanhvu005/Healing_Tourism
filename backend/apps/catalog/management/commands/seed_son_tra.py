"""Import photo-backed Sơn Trà demo data without overwriting existing records."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.catalog.models import (
    Activity, Destination, FitnessLevel, SafetyRequirement, Tour, TourActivity,
    TourImage, TourImageContent, TourItinerary, TourPackage, TourStatus,
)
from apps.catalog.safety import destination_verified, publish_tour, verify_safety
from apps.content.models import CommunityPost, CommunityPostImage, CommunityPostStatus
from apps.identity.models import Profile, User, UserRole
from apps.partner.models import Partner, PartnerVerificationStatus


DATA_DIR = Path(__file__).resolve().parents[2] / "seed_data" / "son_tra"
DEMO_PARTNER_EMAIL = "partner.demo@demo.healingtourism.vn"
DEMO_AUTHOR_EMAIL = "sontra.seed@demo.healingtourism.vn"
DEMO_VERIFIER_EMAIL = "safety.demo@demo.healingtourism.vn"
PARENT_SLUG = "son-tra-da-nang"
SLUGS = {"son-tra": PARENT_SLUG, "dinh-ban-co": "dinh-ban-co-da-nang",
         "cay-da-di-san-son-tra": "cay-da-di-san-son-tra"}
DEFAULT_PUBLIC_ASSET = "/assets/dest-sontra-peninsula.jpg"
NAMESPACE = "healing-tourism:son-tra:seed:v1"


def stable_id(*parts):
    return uuid5(NAMESPACE_URL, ":".join((NAMESPACE, *parts)))


def is_local_database():
    db = connection.settings_dict
    if db["ENGINE"].endswith("sqlite3"):
        return True
    return str(db.get("HOST") or "").lower() in {"", "localhost", "127.0.0.1", "::1", "db", "postgres", "postgresql"}


def read_manifest(data_dir):
    manifest_path = data_dir / "seed-son-tra.json"
    if not manifest_path.is_file():
        raise CommandError(f"Thiếu file dữ liệu: {manifest_path}")
    try:
        with manifest_path.open(encoding="utf-8") as f:
            data = json.load(f)
        media = {m["id"]: m for m in data["media"]}
        # Validate every binary reference before touching the database.
        for m in media.values():
            for variant in [*m["variants"], m["jpeg"]]:
                path = (data_dir / variant["path"]).resolve()
                if not path.is_relative_to(data_dir.resolve()) or not path.is_file():
                    raise ValueError(f"Thiếu hoặc không hợp lệ: {variant['path']}")
        return data, media
    except (OSError, KeyError, ValueError) as exc:
        raise CommandError(f"Manifest không hợp lệ: {exc}") from exc


def permitted(media, media_id, include_people):
    if not media_id:
        return False
    status = media[media_id]["publication_status"]
    return status == "pending_review" or (include_people and status == "pending_consent")


def select_media(media, cover, gallery, include_people):
    return list(dict.fromkeys(m for m in [cover, *gallery] if permitted(media, m, include_people)))


def jpeg_bytes(media_item, data_dir):
    info = media_item["jpeg"]
    data = (data_dir / info["path"]).read_bytes()
    if len(data) != info["bytes"] or not data.startswith(b"\xff\xd8"):
        raise CommandError(f"JPEG không hợp lệ: {info['path']}")
    return info, data


class Command(BaseCommand):
    help = "Import Sơn Trà demo. Default: dry run. Never publish to a remote database."

    def add_arguments(self, parser):
        parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                            help="Optional private local media folder containing seed-son-tra.json.")
        parser.add_argument("--apply", action="store_true", help="Commit the database transaction.")
        parser.add_argument("--preview", action="store_true",
                            help="Publish DEMO records on a local debug database only; no bookable departures.")
        parser.add_argument("--remote-drafts", action="store_true",
                            help="Allow a non-local database only for nonpublic demo drafts.")
        parser.add_argument("--include-people", action="store_true",
                            help="You confirm permission to use the non-archival photos showing people.")
        parser.add_argument("--partner-email", default=DEMO_PARTNER_EMAIL,
                            help="Existing DEMO partner account; never impersonates a real partner.")
        parser.add_argument("--author-email", default=DEMO_AUTHOR_EMAIL,
                            help="Existing or new DEMO-only author with no usable password.")

    def handle(self, *args, **options):
        local = is_local_database()
        preview = options["preview"]
        apply = options["apply"]
        people = options["include_people"]
        if not local and not options["remote_drafts"]:
            raise CommandError("DB từ xa: cần --remote-drafts, chỉ nhập dữ liệu DEMO chưa công bố.")
        if options["remote_drafts"] and preview:
            raise CommandError("--preview và --remote-drafts không thể đi cùng nhau.")
        if not local and getattr(settings, "ALLOW_DEMO_DATA", False):
            raise CommandError("Database từ xa đang bật ALLOW_DEMO_DATA; điểm đến demo có thể bị công khai. Tắt cờ này trước khi nhập.")
        if preview and (not local or not settings.DEBUG or not getattr(settings, "ALLOW_DEMO_DATA", False)):
            raise CommandError("--preview chỉ dùng DB local với DEBUG=True và ALLOW_DEMO_DATA=True.")
        if not options["author_email"].lower().endswith("@demo.healingtourism.vn"):
            raise CommandError("Chỉ dùng địa chỉ tác giả thuộc miền demo.healingtourism.vn.")
        if not local and people:
            raise CommandError("Ảnh có người chỉ được import qua lệnh này trong DB local. Cần quy trình kiểm duyệt riêng trước khi tải lên server.")
        data_dir = options["data_dir"].resolve()
        manifest, media = read_manifest(data_dir)
        if not local:
            self.stdout.write(self.style.WARNING("REMOTE: chỉ tạo DEMO chưa công bố; không tạo lịch, không xác minh tour."))
        self.stdout.write("Chế độ: " + ("APPLY" if apply else "DRY RUN (rollback)"))
        asset_jobs = {}
        counters = {"destinations": 0, "tours": 0, "tour_images": 0, "posts": 0, "post_images": 0}

        def new_or_existing(query, label, **kwargs):
            obj, created = query.get_or_create(**kwargs)
            if created:
                counters[label] += 1
            return obj, created

        def public_asset(media_id):
            if not local or not permitted(media, media_id, people):
                return DEFAULT_PUBLIC_ASSET
            variant = media[media_id]["variants"][-1]
            src = data_dir / variant["path"]
            digest = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
            basename = f"{media_id}-{digest}.webp"
            asset_jobs[basename] = src
            return f"/assets/son-tra/{basename}"

        with transaction.atomic():
            partner = Partner.objects.filter(
                user__email__iexact=options["partner_email"], is_demo_data=True,
            ).select_related("user").first()
            if partner is None:
                raise CommandError("Không tìm thấy đối tác DEMO. Trên database local mới, chạy seed_demo trước; không tạo đối tác giả trên production.")
            author, created = User.objects.get_or_create(
                email=options["author_email"],
                defaults={"role": UserRole.CUSTOMER, "is_active": True, "is_demo_data": True},
            )
            if not author.is_demo_data or author.role != UserRole.CUSTOMER:
                raise CommandError("Tài khoản tác giả phải là CUSTOMER DEMO, không dùng danh tính thật.")
            if created:
                author.set_unusable_password()
                author.save(update_fields=["password"])
                Profile.objects.get_or_create(user=author, defaults={"full_name": "Nhật ký Sơn Trà (Demo)"})

            destination_map = {}
            for item in manifest["destinations"]:
                if item["status"] == "archive_only":
                    continue
                slug = SLUGS[item["slug"]]
                dest, was_created = new_or_existing(
                    Destination.objects, "destinations", slug=slug,
                    defaults={
                        "name": item["name"], "province": "Đà Nẵng", "region": "CENTRAL",
                        "summary": item["description"], "description": item["description"],
                        "is_demo_data": True, "is_verified_safe": False,
                        "hero_image_url": public_asset(item["cover_media_id"]),
                    },
                )
                destination_map[item["slug"]] = dest
                if not was_created:
                    self.stdout.write(f"Giữ nguyên điểm đến đã có: {slug}")

            parent = destination_map["son-tra"]
            if preview:
                if not partner.user.is_active or partner.user.is_deleted or partner.verification_status != PartnerVerificationStatus.VERIFIED:
                    raise CommandError("Đối tác DEMO chưa được seed_demo xác minh.")
                if not parent.is_demo_data or not destination_verified(parent):
                    raise CommandError("Điểm đến son-tra-da-nang phải là bản ghi DEMO đã được seed_demo xác minh.")
                verifier = User.objects.filter(email=DEMO_VERIFIER_EMAIL, is_demo_data=True, is_active=True).first()
                if verifier is None or verifier.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
                    raise CommandError("Thiếu tài khoản kiểm duyệt DEMO từ seed_demo.")

            activity, _ = Activity.objects.get_or_create(
                slug="son-tra-scenic-demo",
                defaults={"name": "Khám phá thiên nhiên Sơn Trà (Demo)", "icon_name": "leaf",
                          "summary": "Tham quan tuyến được phép và quan sát thiên nhiên.", "is_demo_data": True},
            )
            if not activity.is_demo_data:
                raise CommandError("Slug activity đã được dùng bởi dữ liệu thực.")

            for t in manifest["tours"]:
                slug = t["slug"] + "-demo-vu"
                tour, was_created = new_or_existing(
                    Tour.objects, "tours", slug=slug,
                    defaults={
                        "partner": partner, "destination": parent,
                        "title": t["title"] + " (Demo)",
                        "summary": t["summary"],
                        "description": t["summary"] + "\nGói minh họa, chưa nhận đặt chỗ.",
                        "duration_days": 1, "duration_nights": 0,
                        "base_price_vnd": t["price_vnd_demo"],
                        "max_group_size": t["max_group_size_demo"],
                        "fitness_level": FitnessLevel.MODERATE if t["difficulty"] == "Trung bình" else FitnessLevel.EASY,
                        "departure_city": "Đà Nẵng", "status": TourStatus.DRAFT, "is_demo_data": True,
                    },
                )
                if not tour.is_demo_data or tour.partner_id != partner.pk or tour.destination_id != parent.pk:
                    raise CommandError(f"Xung đột với bản ghi thực/đối tác khác: {slug}")
                if not was_created and tour.status != TourStatus.DRAFT:
                    self.stdout.write(f"Bỏ qua tour đã đổi trạng thái: {slug}")
                    continue

                TourActivity.objects.get_or_create(tour=tour, activity=activity, defaults={"is_primary": True})
                TourItinerary.objects.get_or_create(
                    tour=tour, day_number=1,
                    defaults={"title": f"Tham quan nửa ngày ({t['duration_hours']} giờ dự kiến)",
                              "description": "\n".join(t["activities"]),
                              "meals_included": "", "accommodation_info": "Không lưu trú",
                              "safety_notes": "Chỉ tham quan tuyến đang mở cửa, dừng ở khu vực được phép."},
                )
                TourPackage.objects.get_or_create(
                    tour=tour, code="PREVIEW_ONLY",
                    defaults={"name": "Gói minh họa - không đặt chỗ", "is_active": False,
                              "max_party_size": t["max_group_size_demo"]},
                )
                safety, _ = SafetyRequirement.objects.get_or_create(tour=tour)
                chosen = select_media(media, t["cover_media_id"], t["gallery_media_ids"], people)
                for order, media_id in enumerate(chosen):
                    m = media[media_id]
                    info, binary = jpeg_bytes(m, data_dir)
                    image_id = stable_id("tour-image", slug, media_id)
                    image, _ = new_or_existing(
                        TourImage.objects, "tour_images", id=image_id,
                        defaults={"tour": tour, "image_url": f"/api/v1/catalog/images/{image_id}/",
                                  "alt_text": m["alt_vi"][:255], "width": info["width"], "height": info["height"],
                                  "is_cover": order == 0 and not TourImage.objects.filter(tour=tour, is_cover=True).exists(),
                                  "sort_order": order},
                    )
                    if image.tour_id != tour.pk:
                        raise CommandError("Xung đột id ảnh tour.")
                    TourImageContent.objects.get_or_create(
                        image=image, defaults={"data": binary, "content_type": "image/jpeg",
                                               "sha256": hashlib.sha256(binary).hexdigest()},
                    )
                if preview:
                    # The app's existing audit and verification services are used only
                    # on an isolated local demo DB; no real safety claim or departure.
                    safety.verified_organizer = True
                    safety.supervisor_ratio = "1:8 (DEMO)"
                    safety.emergency_contact = "DEMO LOCAL - không dùng để liên hệ khẩn cấp"
                    safety.save()
                    verify_safety(tour, actor=verifier, evidence="LOCAL DEMO fixture only; no real inspection or sale")
                    tour.refresh_from_db()
                    publish_tour(tour, actor=verifier)

            for p in manifest["community_posts"]:
                if p["status"] == "private_archive":
                    # Mũi Nghê and risky imagery are retained privately in seed_data only.
                    continue
                topic = p["topic"]
                post, was_created = new_or_existing(
                    CommunityPost.objects, "posts", id=stable_id("post", p["slug"]),
                    defaults={"author": author, "title": p["title"], "body": p["body"],
                              "topic": topic, "hashtags": ["SonTra", "DaNang"],
                              "destination": parent,
                              "status": CommunityPostStatus.PUBLISHED if preview else CommunityPostStatus.DRAFT,
                              "is_demo_data": True},
                )
                if post.author_id != author.pk or not post.is_demo_data:
                    raise CommandError("Xung đột id bài viết.")
                if not was_created and post.status != CommunityPostStatus.DRAFT:
                    continue
                for order, media_id in enumerate(select_media(media, p["cover_media_id"], p["gallery_media_ids"], people)):
                    m = media[media_id]
                    _, binary = jpeg_bytes(m, data_dir)
                    attachment, _ = new_or_existing(
                        CommunityPostImage.objects, "post_images", id=stable_id("post-image", p["slug"], media_id),
                        defaults={"post": post, "data": binary, "content_type": "image/jpeg",
                                  "alt_text": m["alt_vi"][:255], "sort_order": order},
                    )
                    if attachment.post_id != post.pk:
                        raise CommandError("Xung đột id ảnh cộng đồng.")
                if preview and not was_created:
                    post.status = CommunityPostStatus.PUBLISHED
                    post.save(update_fields=["status", "updated_at"])

            if not apply:
                transaction.set_rollback(True)

        # Asset copies are only for the local frontend. Existing public assets and original media stay unchanged.
        if apply and local:
            assets = DATA_DIR.parents[4] / "frontend" / "public" / "assets" / "son-tra"
            assets.mkdir(parents=True, exist_ok=True)
            for name, src in asset_jobs.items():
                target = assets / name
                if not target.exists():
                    target.write_bytes(src.read_bytes())

        for key, count in counters.items():
            self.stdout.write(f"{key}: +{count}")
        if not apply:
            self.stdout.write(self.style.WARNING("DRY RUN: rollback hoàn tất. Thêm --apply để lưu."))
        elif preview:
            self.stdout.write(self.style.SUCCESS("Đã tạo dữ liệu LOCAL DEMO có thể xem; không có lịch khởi hành để đặt."))
        else:
            self.stdout.write(self.style.SUCCESS("Đã nhập DEMO dạng nháp, không mở đặt chỗ."))
