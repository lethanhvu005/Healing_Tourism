"""Realistic, idempotent demo records for user-facing workflows.

This module is deliberately called only by the guarded ``seed_demo`` command.
Every account and relationship created here is marked or linked to demo data;
no provider settlement or successful external payment is fabricated.
"""

from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Iterable

from django.conf import settings
from django.utils import timezone

from apps.booking.models import (
    Booking,
    BookingGuest,
    BookingStatus,
    BookingStatusHistory,
    Voucher,
    VoucherRedemption,
)
from apps.catalog.models import Tour, TourPackage
from apps.content.models import (
    CommunityBookmark,
    CommunityPost,
    CommunityReaction,
    CommunityReport,
    ContentAsset,
    ContentCategory,
    ContentEntry,
    ContentRevision,
    Favorite,
    NewsletterSubscription,
    Review,
    ReviewImage,
    ReviewReport,
    UserFollow,
)
from apps.identity.models import (
    AccountAction,
    AuditLog,
    Permission,
    Profile,
    ProfileAvatar,
    Role,
    User,
    UserRole,
)
from apps.inventory.models import (
    InventoryHold,
    PackageQuota,
    TourDeparture,
)
from apps.payment.models import NotificationOutbox, Payment, PaymentTransaction, PaymentStatus, Refund, RefundStatus
from apps.partner.models import (
    GuideImage,
    GuideProfile,
    GuideReview,
    GuideReviewStatus,
    PartnerSettlement,
    SettlementStatus,
)
from apps.support.models import SupportTicket, TicketMessage


DEMO_PASSWORD = "DemoCustomer!2026"


def _demo_user(email: str, full_name: str, phone: str, *, role: str = UserRole.CUSTOMER) -> User:
    user, created = User.objects.get_or_create(
        email=email,
        defaults={"role": role, "is_active": True, "is_demo_data": True, "email_verified_at": timezone.now()},
    )
    changed = []
    for field, value in (("role", role), ("is_active", True), ("is_deleted", False), ("is_demo_data", True)):
        if getattr(user, field) != value:
            setattr(user, field, value)
            changed.append(field)
    if created or not user.has_usable_password():
        user.set_password(DEMO_PASSWORD)
        changed.append("password")
    if not user.email_verified_at:
        user.email_verified_at = timezone.now()
        changed.append("email_verified_at")
    if changed:
        user.save(update_fields=sorted(set(changed)))
    Profile.objects.update_or_create(
        user=user,
        defaults={
            "full_name": full_name,
            "phone": phone,
            "avatar_url": "/assets/avatar-default.svg",
            "marketing_consent": True,
            "transactional_consent": True,
            "marketing_consent_updated_at": timezone.now(),
        },
    )
    return user


def _asset_bytes(name: str) -> tuple[bytes, str] | None:
    path = Path(settings.BASE_DIR).parent / "frontend" / "public" / "assets" / name
    if not path.is_file():
        return None
    return path.read_bytes(), "image/jpeg"


def _create_booking(
    *,
    user: User,
    departure: TourDeparture,
    package: TourPackage,
    code: str,
    status: str,
    guests: list[tuple[str, int]],
    contact_phone: str,
    final_amount: int,
) -> tuple[Booking, bool]:
    booking, created = Booking.objects.get_or_create(
        booking_code=code,
        defaults={
            "user": user,
            "departure": departure,
            "package": package,
            "guest_count": len(guests),
            "status": status,
            "total_amount_vnd": final_amount,
            "final_amount_vnd": final_amount,
            "price_snapshot_jsonb": {
                "tourTitle": departure.tour.title,
                "tourSlug": departure.tour.slug,
                "packageName": package.name,
                "startDate": str(departure.start_date),
                "endDate": str(departure.end_date),
                "isDemoData": True,
            },
            "policy_snapshot_jsonb": {
                "cancellationPolicy": departure.tour.cancellation_policy,
                "termsAccepted": True,
                "termsAcceptedAt": timezone.now().isoformat(),
                "isDemoData": True,
            },
            "contact_name": user.profile.full_name,
            "contact_email": user.email,
            "contact_phone": contact_phone,
            "idempotency_key": f"demo-booking-{code.lower()}",
        },
    )
    if created:
        BookingGuest.objects.bulk_create(
            [
                BookingGuest(
                    booking=booking,
                    full_name=name,
                    age=age,
                    guardian_consent_confirmed=True,
                )
                for name, age in guests
            ]
        )
        BookingStatusHistory.objects.create(
            booking=booking,
            to_status=status,
            reason="DEMO fixture for user journey preview; not a real order.",
        )
    return booking, created


def seed_user_facing_demo(
    *,
    seeded_departures: Iterable[tuple[str, Tour, TourDeparture]],
    seeded_guides: list[GuideProfile],
    seeded_posts: list[CommunityPost],
    partner_user: User,
) -> dict[str, int]:
    """Create realistic demo records across user-facing tables.

    The function is idempotent and intentionally keeps external payment in a
    pending state. It may only be reached from the ``seed_demo`` safety guard.
    """

    departures = [dep for _, _, dep in seeded_departures]
    if len(departures) < 3:
        return {"users": 0, "bookings": 0, "reviews": 0}
    tours = [dep.tour for dep in departures]

    customers = [
        _demo_user("linh.nguyen.demo@demo.healingtourism.vn", "Nguyễn Khánh Linh", "0908123456"),
        _demo_user("anh.tran.demo@demo.healingtourism.vn", "Trần Minh Anh", "0912345678"),
        _demo_user("mai.pham.demo@demo.healingtourism.vn", "Phạm Ngọc Mai", "0987654321"),
    ]
    staff = _demo_user(
        "support.demo@demo.healingtourism.vn",
        "Lê Hoàng Nam (Demo Support)",
        "0905001122",
        role=UserRole.STAFF,
    )

    avatar = _asset_bytes("avatar-default.svg") or _asset_bytes("dest-dalat-mist.jpg")
    if avatar:
        for user in customers:
            ProfileAvatar.objects.get_or_create(user=user, defaults={"data": avatar[0]})

    # RBAC reference data used by the admin/operations screens.
    permission_specs = [
        ("catalog.read", "catalog", "Xem catalog demo"),
        ("booking.read", "booking", "Xem đơn đặt tour"),
        ("support.reply", "support", "Phản hồi ticket hỗ trợ"),
        ("content.moderate", "content", "Kiểm duyệt nội dung cộng đồng"),
    ]
    perms = [Permission.objects.update_or_create(code=code, defaults={"module": module, "description": desc})[0] for code, module, desc in permission_specs]
    for role_code, role_name in ((UserRole.CUSTOMER, "Khách hàng"), (UserRole.STAFF, "Nhân viên hỗ trợ"), (UserRole.PARTNER, "Đối tác tour")):
        role, _ = Role.objects.update_or_create(
            code=role_code,
            defaults={"name": role_name, "description": "Vai trò demo phục vụ màn hình phân quyền."},
        )
        role.permissions.set(perms if role_code == UserRole.STAFF else perms[:2])

    # Package quota rows make the inventory view meaningful.
    for departure in departures:
        package = TourPackage.objects.filter(tour=departure.tour, is_active=True).first()
        if package:
            PackageQuota.objects.update_or_create(departure=departure, package=package, defaults={"capacity": departure.max_capacity})

    package = TourPackage.objects.filter(tour=tours[0], is_active=True).first()
    if not package:
        return {"users": len(customers) + 1, "bookings": 0, "reviews": 0}
    unit_price = int(tours[0].base_price_vnd) + int(package.price_delta_vnd)

    completed_booking, completed_created = _create_booking(
        user=customers[0], departure=departures[0], package=package, code="HT-DEMO-COMPLETE-001",
        status=BookingStatus.COMPLETED, guests=[("Nguyễn Khánh Linh", 31), ("Võ Minh Quân", 34)],
        contact_phone="0908123456", final_amount=unit_price * 2,
    )
    if completed_created:
        departures[0].confirmed_seats += 2
        departures[0].save(update_fields=["confirmed_seats", "updated_at"])

    pending_departure = departures[1]
    pending_package = TourPackage.objects.filter(tour=pending_departure.tour, is_active=True).first() or package
    pending_price = int(pending_departure.tour.base_price_vnd) + int(pending_package.price_delta_vnd)
    pending_hold, hold_created = InventoryHold.objects.get_or_create(
        user=customers[1],
        idempotency_key="demo-active-hold-001",
        defaults={
            "departure": pending_departure,
            "package": pending_package,
            "seats": 1,
            "request_fingerprint": sha256(b"demo-active-hold-001").hexdigest(),
            "status": "ACTIVE",
            "expires_at": timezone.now() + timedelta(minutes=15),
        },
    )
    if hold_created:
        pending_departure.active_hold_seats += 1
        pending_departure.save(update_fields=["active_hold_seats", "updated_at"])
    pending_booking, pending_created = _create_booking(
        user=customers[1], departure=pending_departure, package=pending_package, code="HT-DEMO-PENDING-001",
        status=BookingStatus.PENDING_PAYMENT, guests=[("Trần Minh Anh", 29)], contact_phone="0912345678", final_amount=pending_price,
    )
    if pending_created and pending_booking.hold_id != pending_hold.id:
        pending_booking.hold = pending_hold
        pending_booking.save(update_fields=["hold"])
    Payment.objects.get_or_create(
        payment_code="DEMO-PENDING-001",
        defaults={
            "booking": pending_booking,
            "provider": "INTERNAL_DEMO",
            "amount_due_vnd": pending_price,
            "amount_paid_vnd": 0,
            "status": PaymentStatus.PENDING,
            "idempotency_key": "demo-payment-pending-001",
        },
    )
    PaymentTransaction.objects.get_or_create(
        provider_event_id="DEMO-EVENT-CHECKOUT-001",
        defaults={
            "payment": Payment.objects.get(payment_code="DEMO-PENDING-001"),
            "booking": pending_booking,
            "payload_hash": sha256(b"DEMO-EVENT-CHECKOUT-001").hexdigest(),
            "event_type": "CHECKOUT_CREATED",
            "amount_vnd": pending_price,
            "outcome": "PENDING",
            "raw_payload_jsonb": {"demo": True, "note": "No provider settlement fabricated."},
        },
    )
    NotificationOutbox.objects.get_or_create(
        dedup_key="demo-booking-pending-001",
        defaults={
            "recipient_email": customers[1].email,
            "recipient_user": customers[1],
            "event_type": "BOOKING_PAYMENT_PENDING",
            "payload_jsonb": {"bookingCode": pending_booking.booking_code, "demo": True},
            "status": "PENDING",
        },
    )

    cancelled_booking, cancelled_created = _create_booking(
        user=customers[2], departure=departures[2], package=TourPackage.objects.filter(tour=departures[2].tour, is_active=True).first() or package,
        code="HT-DEMO-CANCELLED-001", status=BookingStatus.CANCELLED,
        guests=[("Phạm Ngọc Mai", 27)], contact_phone="0987654321", final_amount=unit_price,
    )

    voucher, _ = Voucher.objects.update_or_create(
        code="HEALING-DEMO-10",
        defaults={
            "kind": "PERCENT", "value": 10, "starts_at": timezone.now() - timedelta(days=3),
            "ends_at": timezone.now() + timedelta(days=60), "is_active": True,
            "min_amount_vnd": 1_000_000, "max_discount_vnd": 500_000,
            "total_limit": 100, "per_user_limit": 1, "tour": tours[0],
        },
    )
    VoucherRedemption.objects.get_or_create(
        voucher=voucher, booking=cancelled_booking,
        defaults={"user": customers[2], "status": "RELEASED", "discount_vnd": min(500_000, unit_price // 10)},
    )
    Refund.objects.get_or_create(
        booking=cancelled_booking,
        idempotency_key="demo-refund-request-001",
        defaults={
            "amount_vnd": unit_price,
            "reason": "Demo: khách hủy trước hạn và yêu cầu hoàn tiền để minh họa quy trình kiểm duyệt.",
            "status": RefundStatus.REQUESTED,
            "requested_by": customers[2],
        },
    )

    # Reviews start in moderation so the demo never inflates the public homepage
    # totals; staff can publish them from the admin workflow when showcasing it.
    reviews = []
    review_rows = [
        (customers[0], tours[0], 5, "Lịch trình chậm rãi, hướng dẫn viên tận tâm và thông tin an toàn rõ ràng."),
        (customers[1], tours[1], 4, "Cung đường đẹp, nhóm nhỏ dễ kết nối; nên chuẩn bị áo mưa mỏng."),
        (customers[2], tours[2], 5, "Không gian yên tĩnh, phù hợp cho lần đầu thử thiền hành."),
    ]
    for user, tour, rating, comment in review_rows:
        review, _ = Review.objects.get_or_create(
            tour=tour, user=user, comment=comment,
            defaults={"rating": rating, "status": "PENDING"},
        )
        reviews.append(review)
    if reviews and avatar:
        ReviewImage.objects.get_or_create(review=reviews[0], defaults={"data": avatar[0], "content_type": avatar[1]})
    if len(reviews) > 1:
        ReviewReport.objects.get_or_create(review=reviews[1], reporter=customers[2], defaults={"reason": "Demo moderation review", "status": "OPEN"})

    for idx, guide in enumerate(seeded_guides[:2]):
        GuideReview.objects.get_or_create(
            guide=guide, user=customers[idx],
            defaults={
                "booking": completed_booking if idx == 0 else None,
                "rating": 5 - idx, "comment": "Hướng dẫn dễ hiểu, quan tâm đến nhịp độ của cả nhóm.", "status": GuideReviewStatus.PUBLISHED,
            },
        )
        if avatar:
            GuideImage.objects.get_or_create(guide=guide, kind="GALLERY", defaults={"data": avatar[0], "content_type": avatar[1]})

    Favorite.objects.get_or_create(user=customers[0], tour=tours[1])
    Favorite.objects.get_or_create(user=customers[1], tour=tours[2])
    UserFollow.objects.get_or_create(follower=customers[0], following=partner_user)
    UserFollow.objects.get_or_create(follower=customers[1], following=customers[0])
    if seeded_posts:
        CommunityReaction.objects.get_or_create(post=seeded_posts[0], user=customers[0], defaults={"kind": "LIKE"})
        CommunityBookmark.objects.get_or_create(post=seeded_posts[1 % len(seeded_posts)], user=customers[1])
        CommunityReport.objects.get_or_create(
            post=seeded_posts[0], reporter=customers[2],
            defaults={"reason": "Demo moderation queue item", "status": "OPEN"},
        )

    ticket, _ = SupportTicket.objects.get_or_create(
        user=customers[1], subject="Cần tư vấn chuẩn bị cho chuyến đi", defaults={"contact_email": customers[1].email, "booking": pending_booking, "status": "OPEN"}
    )
    TicketMessage.objects.get_or_create(
        ticket=ticket, body="Mình muốn biết cần mang giày và áo khoác như thế nào cho lịch khởi hành sắp tới.",
        defaults={"actor": customers[1], "from_status": "OPEN", "to_status": "OPEN"},
    )
    TicketMessage.objects.get_or_create(
        ticket=ticket, body="Đội hỗ trợ demo khuyến nghị giày bám tốt, áo khoác nhẹ và bình nước cá nhân.",
        defaults={"actor": staff, "from_status": "OPEN", "to_status": "IN_PROGRESS"},
    )

    category, _ = ContentCategory.objects.update_or_create(slug="kinh-nghiem-chua-lanh", defaults={"name": "Kinh nghiệm chữa lành"})
    asset = None
    asset_data = _asset_bytes("dest-dalat-mist.jpg")
    if asset_data:
        asset, _ = ContentAsset.objects.get_or_create(
            label="Demo ảnh Hồ Tuyền Lâm",
            defaults={"data": asset_data[0], "content_type": asset_data[1], "sha256": sha256(asset_data[0]).hexdigest()},
        )
    entry, _ = ContentEntry.objects.update_or_create(
        slug="demo-huong-dan-tam-rung-da-lat",
        defaults={
            "kind": "POST", "title": "5 cách chuẩn bị cho một buổi tắm rừng ở Đà Lạt",
            "summary": "Gợi ý nhẹ nhàng cho người mới bắt đầu hành trình chữa lành.",
            "blocks": [{"type": "paragraph", "text": "Bắt đầu chậm, lắng nghe cơ thể và tôn trọng điều kiện thời tiết."}],
            "category": category, "image": asset, "status": "PUBLISHED",
            "seo_title": "Chuẩn bị tắm rừng Đà Lạt", "seo_description": "Hướng dẫn demo cho du khách Healing Tourism.",
        },
    )
    ContentRevision.objects.get_or_create(entry=entry, actor=staff, defaults={"snapshot": {"demo": True, "title": entry.title, "status": entry.status}})
    NewsletterSubscription.objects.get_or_create(
        email="newsletter.demo@demo.healingtourism.vn",
        defaults={"status": "CONFIRMED", "consent_at": timezone.now(), "confirmed_at": timezone.now()},
    )

    PartnerSettlement.objects.get_or_create(
        partner=partner_user.partner, period_start=date.today().replace(day=1), period_end=date.today(),
        defaults={"gross_amount_vnd": unit_price, "refund_amount_vnd": 0, "commission_amount_vnd": unit_price // 10, "net_amount_vnd": unit_price - unit_price // 10, "status": SettlementStatus.DRAFT},
    )
    AccountAction.objects.filter(user=customers[0], purpose="VERIFY").first() or AccountAction.objects.create(
        user=customers[0], purpose="VERIFY", expires_at=timezone.now() + timedelta(days=365), used_at=timezone.now()
    )
    if not AuditLog.objects.filter(actor=staff, action="DEMO_DATA_SEEDED", target_type="SEED", target_id="user-facing").exists():
        AuditLog.objects.create(actor=staff, action="DEMO_DATA_SEEDED", target_type="SEED", target_id="user-facing", correlation_id="demo-seed-user-facing", metadata_jsonb={"isDemoData": True})

    return {"users": len(customers) + 1, "bookings": 3, "reviews": len(reviews)}
