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

            dalat, _ = Destination.objects.update_or_create(
                slug="da-lat-ho-tuyen-lam",
                defaults={
                    "name": "Đà Lạt - Hồ Tuyền Lâm",
                    "province": "Lâm Đồng",
                    "region": "HIGHLANDS",
                    "summary": "Thung lũng rừng thông nguyên sinh và mặt hồ tĩnh lặng cho hành trình chữa lành.",
                    "description": "Điểm đến lý tưởng cho liệu pháp tắm rừng (Shinrin-yoku), thiền bình minh và đi bộ đường mòn nhẹ nhàng giữa khí hậu cao nguyên mát lành.",
                    "hero_image_url": "/assets/hero-bg.jpg",
                    "latitude": "11.902500",
                    "longitude": "108.436200",
                    "is_verified_safe": True,
                    "is_featured": True,
                    "is_demo_data": True,
                },
            )

            moc_chau, _ = Destination.objects.update_or_create(
                slug="moc-chau-doi-che",
                defaults={
                    "name": "Mộc Châu - Đồi Chè Xanh",
                    "province": "Sơn La",
                    "region": "NORTHWEST",
                    "summary": "Cao nguyên xanh mướt đồi chè và săn mây bình minh vùng Tây Bắc.",
                    "description": "Hành trình du lịch chậm kết hợp trải nghiệm nông trại trà hữu cơ, hít thở không khí trong lành và cắm trại sinh thái.",
                    "hero_image_url": "/assets/tea-hills-bg.jpg",
                    "latitude": "20.846100",
                    "longitude": "104.642700",
                    "is_verified_safe": True,
                    "is_featured": True,
                    "is_demo_data": True,
                },
            )

            healing_act, _ = Activity.objects.update_or_create(
                slug="healing-tourism",
                defaults={
                    "name": "Healing Tourism",
                    "icon_name": "leaf",
                    "summary": "Tắm rừng, thiền thở và phục hồi năng lượng tự nhiên.",
                    "is_demo_data": True,
                },
            )
            hiking_act, _ = Activity.objects.update_or_create(
                slug="hiking",
                defaults={
                    "name": "Hiking",
                    "icon_name": "mountain",
                    "summary": "Đi bộ khám phá đường mòn thiên nhiên có hướng dẫn viên.",
                    "is_demo_data": True,
                },
            )

            tour1, _ = Tour.objects.update_or_create(
                slug="tam-rung-ho-tuyen-lam-3n2d",
                defaults={
                    "partner": partner,
                    "destination": dalat,
                    "code": "DEMO-HT-DL01",
                    "title": "[DEMO] Tắm Rừng & Thiền Bình Minh Hồ Tuyền Lâm 3N2Đ",
                    "summary": "Hành trình chậm 3 ngày 2 đêm giữa rừng thông Đà Lạt giúp cân bằng thân - tâm - trí.",
                    "description": "Trải nghiệm tắm rừng có hướng dẫn viên chuyên môn, thực hành hít thở chánh niệm bên hồ Tuyền Lâm, thưởng thức ẩm thực thực dưỡng địa phương.",
                    "duration_days": 3,
                    "duration_nights": 2,
                    "base_price_vnd": 3490000,
                    "min_age": 12,
                    "max_age": 65,
                    "require_guardian_consent": True,
                    "fitness_level": FitnessLevel.EASY,
                    "status": TourStatus.PUBLISHED,
                    "is_featured": True,
                    "is_demo_data": True,
                },
            )

            tour2, _ = Tour.objects.update_or_create(
                slug="san-may-doi-che-moc-chau-2n1d",
                defaults={
                    "partner": partner,
                    "destination": moc_chau,
                    "code": "DEMO-HT-MC02",
                    "title": "[DEMO] Săn Mây & Cắm Trại Đồi Chè Mộc Châu 2N1Đ",
                    "summary": "Đón bình minh trên cao nguyên chè xanh và trải nghiệm cắm trại sinh thái an toàn.",
                    "description": "Đi bộ nhẹ nhàng qua các đồi chè Mộc Châu, cắm trại tiện nghi tại khu vực được kiểm định an toàn và thưởng thức trà cổ thụ.",
                    "duration_days": 2,
                    "duration_nights": 1,
                    "base_price_vnd": 2650000,
                    "min_age": 10,
                    "max_age": 60,
                    "require_guardian_consent": True,
                    "fitness_level": FitnessLevel.MODERATE,
                    "status": TourStatus.PUBLISHED,
                    "is_featured": True,
                    "is_demo_data": True,
                },
            )

            for tour, img_url in [(tour1, "/assets/hero-bg.jpg"), (tour2, "/assets/tea-hills-bg.jpg")]:
                TourActivity.objects.get_or_create(tour=tour, activity=healing_act, defaults={"is_primary": True})
                TourActivity.objects.get_or_create(tour=tour, activity=hiking_act, defaults={"is_primary": False})
                TourImage.objects.update_or_create(
                    tour=tour,
                    sort_order=0,
                    defaults={
                        "image_url": img_url,
                        "alt_text": tour.title,
                        "is_cover": True,
                    },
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
                        "benefits": ["Hướng dẫn viên an toàn", "Bảo hiểm du lịch", "Bữa ăn địa phương"],
                        "is_active": True,
                    },
                )
                SafetyRequirement.objects.update_or_create(
                    tour=tour,
                    defaults={
                        "verified_organizer": True,
                        "supervisor_ratio": "1:8",
                        "insurance_included": True,
                        "weather_alert_active": False,
                    },
                )
                start = date.today() + timedelta(days=14)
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
