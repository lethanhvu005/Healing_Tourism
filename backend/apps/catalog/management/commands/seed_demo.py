from apps.catalog.safety import verify_destination, verify_safety, publish_tour
from datetime import date, timedelta
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import (
    Activity,
    Destination,
    FitnessLevel,
    SafetyRequirement,
    Tour,
    TourActivity,
    TourImage,
    TourItinerary,
    TourPackage,
    TourStatus,
)
from apps.identity.models import Profile, User, UserRole
from apps.inventory.models import DepartureStatus, TourDeparture
from apps.partner.models import Partner, PartnerVerificationStatus


class Command(BaseCommand):
    help = "Seed idempotent DEMO catalog data for local development only (blocked in production)."

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEBUG and not getattr(settings, "ALLOW_DEMO_DATA", False):
            raise CommandError(
                "seed_demo is strictly forbidden when DEBUG=False and ALLOW_DEMO_DATA=False (production safety)."
            )

        with transaction.atomic():
            partner_user, created_pu = User.objects.get_or_create(
                email="partner.demo@demo.healingtourism.vn",
                defaults={
                    "role": UserRole.PARTNER,
                    "is_active": True,
                    "is_demo_data": True,
                },
            )
            if created_pu:
                partner_user.set_password("DemoPartner!2026")
                partner_user.save(update_fields=["password"])
            Profile.objects.update_or_create(
                user=partner_user,
                defaults={"full_name": "Demo Eco Partner"},
            )

            partner, _ = Partner.objects.update_or_create(
                user=partner_user,
                defaults={
                    "company_name": "[DEMO] Công ty Du lịch Sinh thái Rừng Thông Việt",
                    "tax_code": "DEMO-0109998887",
                    "legal_registration_number": "DEMO-GP-LHQT-2026",
                    "verification_status": PartnerVerificationStatus.VERIFIED,
                    "commission_rate_bps": 1200,
                    "is_demo_data": True,
                },
            )

            verifier, _ = User.objects.get_or_create(email="safety.demo@demo.healingtourism.vn", defaults={"role": UserRole.ADMIN, "is_demo_data": True})
            verifier.set_unusable_password()
            verifier.save(update_fields=["password"])

            activities_seed = [
                ("mountain-trails", "Mountain Trails", "mountain", "Đi bộ đường mòn núi cao và rừng thông có hướng dẫn viên."),
                ("crystal-clear-lakes", "Crystal Clear Lakes", "droplet", "Thiền bình minh bên hồ nước trong xanh và suối nguồn tự nhiên."),
                ("cozy-campsites", "Cozy Campsites", "tent", "Cắm trại sinh thái an toàn giữa thiên nhiên yên tĩnh."),
                ("healing-tourism", "Healing Tourism", "leaf", "Tắm rừng, thiền thở và phục hồi năng lượng tự nhiên."),
            ]
            activity_map: dict[str, Activity] = {}
            for slug, name, icon_name, summary in activities_seed:
                act, _ = Activity.objects.update_or_create(
                    slug=slug,
                    defaults={"name": name, "icon_name": icon_name, "summary": summary, "is_demo_data": True},
                )
                activity_map[slug] = act

            destinations_seed = [
                ("da-lat-ho-tuyen-lam", "Hồ Tuyền Lâm", "Đà Lạt, Lâm Đồng", "HIGHLANDS", "/assets/dest-dalat-mist.jpg", "11.902500", "108.436200", "Thung lũng rừng thông nguyên sinh và mặt hồ tĩnh lặng cho hành trình chữa lành."),
                ("son-tra-da-nang", "Bán Đảo Sơn Trà", "Đà Nẵng", "CENTRAL", "/assets/dest-sontra-peninsula.jpg", "16.119400", "108.277500", "Rừng nguyên sinh ven biển xanh biếc với không khí đại dương trong lành."),
                ("rung-truc-yen-tu", "Rừng Trúc Yên Tử", "Quảng Ninh", "NORTH", "/assets/dest-bamboo-forest.jpg", "21.161100", "106.716700", "Lối mòn giữa rừng trúc xanh mát lý tưởng cho liệu pháp tắm rừng và thiền hành."),
                ("suoi-ngoc-cuc-phuong", "Suối Ngọc Cúc Phương", "Ninh Bình", "NORTH", "/assets/dest-emerald-falls.jpg", "20.315500", "105.605000", "Thác nước ngọc bích và cầu gỗ xuyên rừng mưa nhiệt đới cổ thụ."),
                ("thao-nguyen-ta-nang", "Thảo Nguyên Tà Năng", "Lâm Đồng", "HIGHLANDS", "/assets/dest-meadow-cabin.jpg", "11.584400", "108.532200", "Nhà gỗ sinh thái bên hồ bình minh trên những triền đồi cỏ xanh."),
                ("ho-ba-be-bac-kan", "Hồ Ba Bể", "Bắc Kạn", "NORTH", "/assets/dest-garden-bridge.jpg", "22.416700", "105.616700", "Mặt hồ tĩnh lặng soi bóng cây xanh và cây cầu thanh bình giữa thiên nhiên."),
            ]
            dest_map: dict[str, Destination] = {}
            for slug, name, province, region, hero_img, lat, lng, summary in destinations_seed:
                dest, _ = Destination.objects.update_or_create(
                    slug=slug,
                    defaults={
                        "name": name,
                        "province": province,
                        "region": region,
                        "summary": summary,
                        "description": f"{summary} Được kiểm duyệt điều kiện an toàn và đơn vị tổ chức xác minh.",
                        "hero_image_url": hero_img,
                        "latitude": lat,
                        "longitude": lng,
                        "is_verified_safe": True,
                        "is_featured": True,
                        "is_demo_data": True,
                    },
                )
                verify_destination(dest, actor=verifier, evidence="DEMO fixture only; not a real site inspection")
                dest_map[slug] = dest

            tours_seed = [
                ("tam-rung-ho-tuyen-lam-3n2d", "da-lat-ho-tuyen-lam", "DEMO-HT-DL01", "[DEMO] Hồ Tuyền Lâm & Sương Sớm 3N2Đ", "Tắm rừng, chèo sup bình minh trên mặt hồ phẳng lặng và thiền chánh niệm.", 3, 2, 3490000, FitnessLevel.EASY, "/assets/dest-dalat-mist.jpg", "crystal-clear-lakes"),
                ("son-tra-bien-xanh-2n1d", "son-tra-da-nang", "DEMO-HT-DN02", "[DEMO] Bán Đảo Sơn Trà & Rừng Biển 2N1Đ", "Đi bộ đường mòn ven biển, hít thở khí trời đại dương và nghỉ dưỡng sinh thái.", 2, 1, 2890000, FitnessLevel.MODERATE, "/assets/dest-sontra-peninsula.jpg", "mountain-trails"),
                ("tam-rung-truc-yen-tu-2n1d", "rung-truc-yen-tu", "DEMO-HT-YT03", "[DEMO] Thiền Hành Rừng Trúc Yên Tử 2N1Đ", "Đi bộ chậm dưới tán trúc xanh mát và thực hành hít thở phục hồi năng lượng.", 2, 1, 2490000, FitnessLevel.EASY, "/assets/dest-bamboo-forest.jpg", "healing-tourism"),
                ("thac-ngoc-cuc-phuong-2n1d", "suoi-ngoc-cuc-phuong", "DEMO-HT-CP04", "[DEMO] Thác Ngọc & Rừng Cổ Thụ 2N1Đ", "Khám phá dòng suối trong vắt, tắm rừng nguyên sinh có hướng dẫn viên.", 2, 1, 2590000, FitnessLevel.MODERATE, "/assets/dest-emerald-falls.jpg", "crystal-clear-lakes"),
                ("cam-trai-thao-nguyen-ta-nang-2n1d", "thao-nguyen-ta-nang", "DEMO-HT-TN05", "[DEMO] Nhà Gỗ Thảo Nguyên Tà Năng 2N1Đ", "Nghỉ dưỡng nhà gỗ bên hồ, ngắm bình minh và cắm trại sinh thái an toàn.", 2, 1, 2950000, FitnessLevel.MODERATE, "/assets/dest-meadow-cabin.jpg", "cozy-campsites"),
                ("thien-ho-ba-be-2n1d", "ho-ba-be-bac-kan", "DEMO-HT-BB06", "[DEMO] Hồ Ba Bể & Vườn Tĩnh Lặng 2N1Đ", "Thư giãn bên mặt hồ xanh ngọc, đi bộ nhẹ nhàng và nghỉ dưỡng nhà sàn.", 2, 1, 2750000, FitnessLevel.EASY, "/assets/dest-garden-bridge.jpg", "cozy-campsites"),
            ]

            for idx, (slug, dest_slug, code, title, summary, days, nights, price, fitness, img_url, primary_act_slug) in enumerate(tours_seed):
                tour, _ = Tour.objects.update_or_create(
                    slug=slug,
                    defaults={
                        "partner": partner,
                        "destination": dest_map[dest_slug],
                        "code": code,
                        "title": title,
                        "summary": summary,
                        "description": f"{summary} Dữ liệu minh họa; xem hồ sơ tổ chức, điều kiện tham gia và chính sách trước khi đặt.",
                        "duration_days": days,
                        "duration_nights": nights,
                        "base_price_vnd": price,
                        "min_age": 10,
                        "max_age": 65,
                        "require_guardian_consent": True,
                        "fitness_level": fitness,
                        "status": TourStatus.DRAFT,
                        "is_featured": True,
                        "is_demo_data": True,
                    },
                )
                TourActivity.objects.get_or_create(tour=tour, activity=activity_map[primary_act_slug], defaults={"is_primary": True})
                TourActivity.objects.get_or_create(tour=tour, activity=activity_map["healing-tourism"], defaults={"is_primary": primary_act_slug == "healing-tourism"})
                if not TourImage.objects.filter(tour=tour, sort_order=0, stored_content__isnull=False).exists():
                    TourImage.objects.update_or_create(
                        tour=tour,
                        sort_order=0,
                        defaults={"image_url": img_url, "alt_text": tour.title, "is_cover": True},
                    )
                TourItinerary.objects.update_or_create(
                    tour=tour,
                    day_number=1,
                    defaults={
                        "title": "Ngày 1: Đón đoàn & Kết nối thiên nhiên",
                        "description": "Khởi hành tới điểm tập kết, phổ biến quy tắc an toàn và bắt đầu hành trình đi bộ chậm.",
                    },
                )
                TourPackage.objects.update_or_create(
                    tour=tour,
                    code="STANDARD",
                    defaults={
                        "name": "Gói Tiêu Chuẩn",
                        "price_delta_vnd": 0,
                        "benefits": ["Hướng dẫn viên (demo)", "Bữa ăn địa phương (demo)"],
                        "is_active": True,
                    },
                )
                SafetyRequirement.objects.update_or_create(
                    tour=tour,
                    defaults={
                        "verified_organizer": True,
                        "supervisor_ratio": "1:8",
                        "weather_alert_active": False,
                        "emergency_contact": "DEMO contact - not for emergencies",
                        "insurance_included": False,
                    },
                )
                verify_safety(tour, actor=verifier, evidence="DEMO fixture only; not a real safety certification")
                tour.refresh_from_db()
                publish_tour(tour, actor=verifier)
                start = date.today() + timedelta(days=10 + idx * 3)
                TourDeparture.objects.update_or_create(
                    tour=tour,
                    start_date=start,
                    defaults={
                        "end_date": start + timedelta(days=tour.duration_days - 1),
                        "max_capacity": 16,
                        "confirmed_seats": 2,
                        "active_hold_seats": 0,
                        "status": DepartureStatus.OPEN,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Seeded DEMO catalog data safely (is_demo_data=True)."))
