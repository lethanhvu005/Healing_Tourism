from apps.catalog.safety import verify_destination, verify_safety, publish_tour
from apps.catalog.demo_user_data import seed_user_facing_demo
from datetime import date, timedelta
from pathlib import Path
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
from apps.content.models import (
    CommunityComment,
    CommunityCommentImage,
    CommunityCommentStatus,
    CommunityPost,
    CommunityPostImage,
    CommunityPostStatus,
)
from apps.identity.models import Profile, User, UserRole
from apps.inventory.models import (
    DepartureGuide,
    DepartureGuideRole,
    DepartureGuideStatus,
    DepartureStatus,
    TourDeparture,
)
from apps.partner.models import (
    GuideCertification,
    GuideProfile,
    GuideSpecialty,
    GuideVerificationStatus,
    Partner,
    PartnerVerificationStatus,
)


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
                defaults={"full_name": "Đối tác Sinh thái Rừng Thông Việt"},
            )

            partner, _ = Partner.objects.update_or_create(
                user=partner_user,
                defaults={
                    "company_name": "Công ty Du lịch Sinh thái Rừng Thông Việt",
                    "tax_code": "0109998887",
                    "legal_registration_number": "GP-LHQT-2026",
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
                ("tam-rung-ho-tuyen-lam-3n2d", "da-lat-ho-tuyen-lam", "HT-DL01", "Hồ Tuyền Lâm & Sương Sớm 3N2Đ", "Tắm rừng, chèo sup bình minh trên mặt hồ phẳng lặng và thiền chánh niệm.", 3, 2, 3490000, FitnessLevel.EASY, "/assets/dest-dalat-mist.jpg", "crystal-clear-lakes"),
                ("son-tra-bien-xanh-2n1d", "son-tra-da-nang", "HT-DN02", "Bán Đảo Sơn Trà & Rừng Biển 2N1Đ", "Đi bộ đường mòn ven biển, hít thở khí trời đại dương và nghỉ dưỡng sinh thái.", 2, 1, 2890000, FitnessLevel.MODERATE, "/assets/dest-sontra-peninsula.jpg", "mountain-trails"),
                ("tam-rung-truc-yen-tu-2n1d", "rung-truc-yen-tu", "HT-YT03", "Thiền Hành Rừng Trúc Yên Tử 2N1Đ", "Đi bộ chậm dưới tán trúc xanh mát và thực hành hít thở phục hồi năng lượng.", 2, 1, 2490000, FitnessLevel.EASY, "/assets/dest-bamboo-forest.jpg", "healing-tourism"),
                ("thac-ngoc-cuc-phuong-2n1d", "suoi-ngoc-cuc-phuong", "HT-CP04", "Thác Ngọc & Rừng Cổ Thụ 2N1Đ", "Khám phá dòng suối trong vắt, tắm rừng nguyên sinh có hướng dẫn viên.", 2, 1, 2590000, FitnessLevel.MODERATE, "/assets/dest-emerald-falls.jpg", "crystal-clear-lakes"),
                ("cam-trai-thao-nguyen-ta-nang-2n1d", "thao-nguyen-ta-nang", "HT-TN05", "Nhà Gỗ Thảo Nguyên Tà Năng 2N1Đ", "Nghỉ dưỡng nhà gỗ bên hồ, ngắm bình minh và cắm trại sinh thái an toàn.", 2, 1, 2950000, FitnessLevel.MODERATE, "/assets/dest-meadow-cabin.jpg", "cozy-campsites"),
                ("thien-ho-ba-be-2n1d", "ho-ba-be-bac-kan", "HT-BB06", "Hồ Ba Bể & Vườn Tĩnh Lặng 2N1Đ", "Thư giãn bên mặt hồ xanh ngọc, đi bộ nhẹ nhàng và nghỉ dưỡng nhà sàn.", 2, 1, 2750000, FitnessLevel.EASY, "/assets/dest-garden-bridge.jpg", "cozy-campsites"),
            ]

            seeded_departures: list[tuple[str, Tour, TourDeparture]] = []
            for idx, (slug, dest_slug, code, title, summary, days, nights, price, fitness, img_url, primary_act_slug) in enumerate(tours_seed):
                tour, _ = Tour.objects.update_or_create(
                    slug=slug,
                    defaults={
                        "partner": partner,
                        "destination": dest_map[dest_slug],
                        "code": code,
                        "title": title,
                        "summary": summary,
                        "description": f"{summary} Bao gồm hướng dẫn viên an toàn, bảo hiểm du lịch và chính sách hoàn hủy minh bạch.",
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
                        "benefits": ["Hướng dẫn viên an toàn", "Bữa ăn địa phương"],
                        "is_active": True,
                    },
                )
                SafetyRequirement.objects.update_or_create(
                    tour=tour,
                    defaults={
                        "verified_organizer": True,
                        "supervisor_ratio": "1:8",
                        "weather_alert_active": False,
                        "emergency_contact": "1900 6868 (Hỗ trợ 24/7)",
                        "insurance_included": False,
                    },
                )
                verify_safety(tour, actor=verifier, evidence="DEMO fixture only; not a real safety certification")
                tour.refresh_from_db()
                publish_tour(tour, actor=verifier)
                start = date.today() + timedelta(days=10 + idx * 3)
                dep, _ = TourDeparture.objects.get_or_create(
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
                seeded_departures.append((slug, tour, dep))

            # Seed DEMO GuideSpecialties, 3 GuideProfiles, Certifications & DepartureGuide assignments
            specialties_seed = [
                ("forest-bathing", "Tắm rừng (Shinrin-yoku)"),
                ("mindfulness-meditation", "Thiền chánh niệm & Hơi thở"),
                ("mountain-trekking", "Trekking địa hình an toàn"),
                ("eco-wellness", "Sinh thái & Chữa lành tự nhiên"),
            ]
            spec_map: dict[str, GuideSpecialty] = {}
            for sp_slug, sp_name in specialties_seed:
                sp, _ = GuideSpecialty.objects.update_or_create(slug=sp_slug, defaults={"name": sp_name})
                spec_map[sp_slug] = sp

            guides_seed = [
                (
                    "nguyen-minh-an-demo",
                    "Nguyễn Minh An",
                    "Chuyên gia Tắm rừng & Thiền hành",
                    "8 năm dẫn đoàn sinh thái tại Đà Lạt và Tây Nguyên, am hiểu liệu pháp rừng thông và sơ cứu dã ngoại.",
                    "Nguyễn Minh An là hướng dẫn viên được cấp chứng chỉ sơ cứu Wilderness First Aid và dẫn đoàn chậm chánh niệm qua hơn 140 hành trình tại Lâm Đồng.",
                    "/assets/dest-dalat-mist.jpg",
                    ["Đà Lạt, Lâm Đồng", "Tây Nguyên"],
                    ["Tiếng Việt", "English"],
                    8,
                    ["Sơ cứu dã ngoại", "Thiền hơi thở", "Nhận diện hệ thực vật"],
                    ["forest-bathing", "mindfulness-meditation"],
                    142,
                    "4.92",
                    48,
                    "0909000111",
                    "079090000111",
                    [("Chứng chỉ Hướng dẫn viên Quốc tế", "Tổng cục Du lịch", 2019, True), ("Hồ sơ kiểm tra sức khỏe nội bộ", "Phòng khám Đa khoa", 2025, False)],
                ),
                (
                    "tran-thao-vy-demo",
                    "Trần Thảo Vy",
                    "Hướng dẫn viên Sinh thái Biển & Rừng",
                    "6 năm đồng hành các hành trình chữa lành ven biển Đà Nẵng, Quảng Ninh và Cúc Phương.",
                    "Trần Thảo Vy chuyên thiết kế nhịp đi bộ phục hồi năng lượng kết hợp lắng nghe tự nhiên cho nhóm nhỏ và gia đình.",
                    "/assets/dest-sontra-peninsula.jpg",
                    ["Đà Nẵng", "Quảng Ninh", "Ninh Bình"],
                    ["Tiếng Việt", "English", "Français"],
                    6,
                    ["Dẫn đoàn gia đình", "An toàn đường mòn ven biển", "Kể chuyện văn hóa địa phương"],
                    ["eco-wellness", "mountain-trekking"],
                    98,
                    "4.88",
                    35,
                    "0909000222",
                    "048092000222",
                    [("Wilderness First Aid (WFA)", "Hội Chữ thập đỏ", 2022, True), ("Xác minh lý lịch tư pháp nội bộ", "Đối tác", 2025, False)],
                ),
                (
                    "le-quoc-bao-demo",
                    "Lê Quốc Bảo",
                    "Trưởng đoàn Trekking & Cắm trại An toàn",
                    "10 năm kinh nghiệm dẫn đoàn núi cao, cắm trại sinh thái không rác thải tại miền Bắc và Tây Nguyên.",
                    "Lê Quốc Bảo đặt tiêu chuẩn an toàn thiết bị, dự báo thời tiết địa phương và bảo tồn thiên nhiên lên hàng đầu trong mọi chuyến đi.",
                    "/assets/guide-featured-demo.jpg",
                    "/assets/guides-hero-group-demo.jpg",
                    ["Lâm Đồng", "Bắc Kạn", "Ninh Bình"],
                    ["Tiếng Việt", "English"],
                    10,
                    ["Kỹ năng cắm trại Leave No Trace", "Định vị địa hình", "Quản trị rủi ro thời tiết"],
                    ["mountain-trekking", "eco-wellness"],
                    210,
                    "4.95",
                    64,
                    "0909000333",
                    "001086000333",
                    [("Chứng chỉ Dẫn đoàn Trekking An toàn", "Hiệp hội Du lịch Mạo hiểm", 2020, True), ("Bản sao CCCD đối chiếu nội bộ", "Đối tác", 2025, False)],
                ),
            ]
            seeded_guides: list[GuideProfile] = []
            for row in guides_seed:
                if len(row) == 18:
                    (
                        g_slug, full_name, title, short_bio, bio, avatar, cover_img, regions, langs, exp, skills,
                        sp_slugs, trips_cnt, rating, rev_cnt, p_phone, p_id, certs,
                    ) = row
                else:
                    (
                        g_slug, full_name, title, short_bio, bio, avatar, regions, langs, exp, skills,
                        sp_slugs, trips_cnt, rating, rev_cnt, p_phone, p_id, certs,
                    ) = row
                    cover_img = avatar
                guide, _ = GuideProfile.objects.update_or_create(
                    slug=g_slug,
                    defaults={
                        "partner": partner,
                        "full_name": full_name,
                        "title": title,
                        "short_bio": short_bio,
                        "bio": bio,
                        "avatar_url": avatar,
                        "cover_image_url": cover_img,
                        "operating_regions": regions,
                        "languages": langs,
                        "experience_years": exp,
                        "skills": skills,
                        "completed_trips_count": trips_cnt,
                        "rating_avg": rating,
                        "review_count": rev_cnt,
                        "verification_status": GuideVerificationStatus.VERIFIED,
                        "is_active": True,
                        "is_demo_data": True,
                        "private_phone": p_phone,
                        "private_id_number": p_id,
                    },
                )
                guide.specialties.set([spec_map[s] for s in sp_slugs])
                for c_name, c_issuer, c_year, c_pub in certs:
                    GuideCertification.objects.update_or_create(
                        guide=guide,
                        name=c_name,
                        defaults={"issuer": c_issuer, "issued_year": c_year, "is_public": c_pub},
                    )
                seeded_guides.append(guide)

            # Assign demo guides to all open demo departures lacking an active assignment
            all_open_demo_deps = list(
                TourDeparture.objects.filter(
                    tour__is_demo_data=True,
                    status=DepartureStatus.OPEN,
                ).order_by("start_date", "id")
            )
            for idx, dep in enumerate(all_open_demo_deps):
                if not DepartureGuide.objects.filter(
                    departure=dep, status=DepartureGuideStatus.ASSIGNED
                ).exists():
                    guide = seeded_guides[idx % len(seeded_guides)]
                    DepartureGuide.objects.create(
                        departure=dep,
                        guide=guide,
                        role=DepartureGuideRole.LEAD,
                        status=DepartureGuideStatus.ASSIGNED,
                        assigned_by=verifier,
                        notes="Phân công mẫu cho lịch khởi hành DEMO.",
                    )

            # Seed 3 published DEMO CommunityPosts
            demo_author, created_da = User.objects.get_or_create(
                email="traveler.demo@demo.healingtourism.vn",
                defaults={"role": UserRole.CUSTOMER, "is_active": True, "is_demo_data": True},
            )
            if created_da:
                demo_author.set_unusable_password()
                demo_author.save(update_fields=["password"])
            Profile.objects.update_or_create(
                user=demo_author,
                defaults={"full_name": "Minh Khuê (Du khách Demo)"},
            )

            assets_dir = Path(__file__).resolve().parents[5] / "frontend" / "public" / "assets"
            demo_posts_seed = [
                (
                    "Buổi sáng sương mù dịu nhẹ bên Hồ Tuyền Lâm",
                    "Cảm giác bước đi chậm dưới tán rừng thông lúc 6 giờ sáng, nghe tiếng chim và hít thở không khí lạnh trong lành giúp mình thật sự buông bỏ căng thẳng sau nhiều tháng làm việc.",
                    "healing",
                    ["DaLat", "TamRung", "ChuaLanh"],
                    "da-lat-ho-tuyen-lam",
                    "tam-rung-ho-tuyen-lam-3n2d",
                    18,
                    [
                        ("dest-dalat-mist.jpg", "Sương sớm trên rừng thông Hồ Tuyền Lâm"),
                        ("dest-alpine-lake.jpg", "Mặt hồ tĩnh lặng buổi bình minh"),
                    ],
                ),
                (
                    "Một ngày đi bộ chậm qua rừng trúc Yên Tử",
                    "Nhịp đi bộ vừa phải, hướng dẫn viên chia sẻ rất kỹ về cách giữ hơi thở đều và nghỉ ngơi đúng lúc. Rất phù hợp cho người mới bắt đầu hành trình chữa lành.",
                    "mindfulness",
                    ["YenTu", "ThienHanh", "RungTruc"],
                    "rung-truc-yen-tu",
                    "tam-rung-truc-yen-tu-2n1d",
                    12,
                    [
                        ("dest-bamboo-forest.jpg", "Lối đi xuyên qua rừng trúc xanh mát"),
                        ("dest-emerald-falls.jpg", "Dòng suối trong lành ven đường mòn"),
                    ],
                ),
                (
                    "Đón bình minh không tín hiệu điện thoại tại Thảo Nguyên Tà Năng",
                    "Tạm rời màn hình suốt 48 giờ, ngồi nhâm nhi trà nóng trước nhà gỗ nhìn mây trôi qua thung lũng là trải nghiệm đáng nhớ nhất năm nay của mình.",
                    "camping",
                    ["TaNang", "CamTraiSinhThai", "DigitalDetox"],
                    "thao-nguyen-ta-nang",
                    "cam-trai-thao-nguyen-ta-nang-2n1d",
                    24,
                    [
                        ("dest-meadow-cabin.jpg", "Nhà gỗ giữa thảo nguyên Tà Năng buổi sáng"),
                        ("dest-coastal-sunset.jpg", "Ánh nắng chiều trên cung đường chữa lành"),
                    ],
                ),
            ]
            seeded_posts: list[CommunityPost] = []
            for p_title, p_body, p_topic, p_tags, d_slug, t_slug, p_likes, p_images in demo_posts_seed:
                post_obj, _ = CommunityPost.objects.update_or_create(
                    author=demo_author,
                    title=p_title,
                    defaults={
                        "body": p_body,
                        "topic": p_topic,
                        "hashtags": p_tags,
                        "destination": dest_map.get(d_slug),
                        "tour": Tour.objects.filter(slug=t_slug).first(),
                        "status": CommunityPostStatus.PUBLISHED,
                        "likes_count": p_likes,
                        "is_demo_data": True,
                    },
                )
                if not post_obj.images.exists():
                    for sort_idx, (fname, alt_text) in enumerate(p_images):
                        fpath = assets_dir / fname
                        if fpath.is_file():
                            CommunityPostImage.objects.create(
                                post=post_obj,
                                data=fpath.read_bytes(),
                                content_type="image/jpeg",
                                alt_text=alt_text,
                                sort_order=sort_idx,
                            )
                seeded_posts.append(post_obj)

            # Seed 1 sample comment with an attached photo on the first demo post (idempotent)
            if seeded_posts:
                first_post = seeded_posts[0]
                sample_comment, _ = CommunityComment.objects.get_or_create(
                    post=first_post,
                    author=partner_user,
                    body="Góc rừng thông lúc sáng sớm đẹp quá! Mình cũng vừa ghé cây cầu gỗ gần đó tuần trước.",
                    defaults={"status": CommunityCommentStatus.PUBLISHED},
                )
                if not sample_comment.images.exists():
                    comment_img_path = assets_dir / "dest-garden-bridge.jpg"
                    if comment_img_path.is_file():
                        CommunityCommentImage.objects.create(
                            comment=sample_comment,
                            data=comment_img_path.read_bytes(),
                            content_type="image/jpeg",
                            alt_text="Góc cầu gỗ giữa vườn sinh thái Đà Lạt",
                            sort_order=0,
                        )
                published_cmt_count = CommunityComment.objects.filter(
                    post=first_post, status=CommunityCommentStatus.PUBLISHED
                ).count()
                if first_post.comments_count != published_cmt_count:
                    first_post.comments_count = published_cmt_count
                    first_post.save(update_fields=["comments_count"])

            user_facing_summary = seed_user_facing_demo(
                seeded_departures=seeded_departures,
                seeded_guides=seeded_guides,
                seeded_posts=seeded_posts,
                partner_user=partner_user,
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded DEMO catalog, guides, community, and user-facing data safely "
                f"(is_demo_data=True): {user_facing_summary}"
            )
        )
