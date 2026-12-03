# Đối chiếu 30 bảng SRS, 36 bảng ERD và Django runtime

Cập nhật 2026-12-03. Nguồn: Mục dữ liệu trong `SRS.docx`, [ERD thiết kế](../architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md), models/migrations trong `backend/apps/`. Đây là mapping nghiệp vụ, không khẳng định 36 bảng ERD đều được triển khai nguyên tên hoặc tính năng đã hoàn tất.

## 30 mục dữ liệu nghiệp vụ của SRS

| SRS | Runtime / bằng chứng |
|---|---|
| users | `identity.User`, `users` |
| profiles | `identity.Profile`, `profiles` |
| roles | `identity.Role`, `roles`; quyền runtime hiện quyết định bởi `User.role`, không phải hệ RBAC động hoàn chỉnh |
| permissions | `identity.Permission`, `permissions`; không nhầm với `auth_permission` của Django |
| partners | `partner.Partner`, `partners`; portal chưa mounted (#12) |
| destinations | `catalog.Destination`, `destinations` |
| activities | `catalog.Activity`, `activities` |
| tours | `catalog.Tour`, `tours` |
| tour_activities | `catalog.TourActivity`, `tour_activities` |
| tour_images | `catalog.TourImage`, `tour_images`; nội dung ảnh trong `tour_image_contents` |
| tour_itineraries | `catalog.TourItinerary`, `tour_itineraries` |
| tour_packages | `catalog.TourPackage`, `tour_packages` |
| tour_departures | `inventory.TourDeparture`, `tour_departures` |
| inventory_holds | `inventory.InventoryHold`, `inventory_holds` |
| bookings | `booking.Booking`, `bookings` |
| booking_guests | `booking.BookingGuest`, `booking_guests` |
| payments | `payment.Payment`, `payments` |
| transactions | `payment.PaymentTransaction`, `payment_transactions` (đổi tên để rõ domain) |
| refunds | `payment.Refund`, `refunds`; ledger nội bộ, chưa có thực thi hoàn tiền VNPay (#7) |
| reviews | `content.Review`, `reviews` |
| favorites | `content.Favorite`, `favorites` |
| coupons | `booking.Voucher`, `booking_voucher` |
| coupon_usages | `booking.VoucherRedemption`, `booking_voucherredemption` |
| notifications | `payment.NotificationOutbox`, `notification_outbox`; recipient/read state và retry/delivery cùng bảng |
| posts | `content.ContentEntry`, `content_contententry`, kind POST/PAGE/CONFIG |
| banners | Cùng `ContentEntry`, kind BANNER; không có bảng `banners` riêng |
| safety_requirements | `catalog.SafetyRequirement`, `safety_requirements` |
| support_tickets | `support.SupportTicket`, `support_tickets` |
| partner_settlements | `partner.PartnerSettlement`, `partner_settlements`; có model không đồng nghĩa đã đối soát/chuyển tiền (#12) |
| audit_logs | `identity.AuditLog`, `audit_logs` |

## Sáu bảng ERD thêm so với 30 mục SRS

| ERD bổ sung | Quyết định triển khai / giới hạn |
|---|---|
| role_permissions | M2M `Role.permissions` tạo `roles_permissions`; chưa chuyển quyền thực thi sang RBAC động |
| user_roles | Không có join table này; một `User.role` và Django `users_groups`/`users_user_permissions` phục vụ auth/admin. Chưa hỗ trợ nhiều vai trò nghiệp vụ động |
| user_sessions | Session Django dùng `django_session`; không tạo `user_sessions` riêng |
| booking_status_history | `booking.BookingStatusHistory`, `booking_status_history` |
| idempotency_records | Không có bảng chung; khóa/fingerprint gắn `InventoryHold` và `Payment`, uniqueness + transaction trong services. Không mô tả thành một idempotency registry đã tồn tại |
| outbox_events | Hợp nhất với `notification_outbox`; dedupe/retry/status; không có event bus/outbox tổng quát cho mọi domain |

`30 + 6 = 36` là số mục thiết kế ERD. Runtime có bảng gộp/đổi tên, bảng Django và phần mở rộng; không lấy con số 36 làm migration acceptance.

## Mở rộng runtime

Ảnh gốc lưu PostgreSQL (`TourImageContent`, `ProfileAvatar`, `ContentAsset`, `ReviewImage`), xác nhận tài khoản (`AccountAction`), quota/heartbeat (`PackageQuota`, `MaintenanceHeartbeat`), CMS (`ContentCategory`, `ContentRevision`, `NewsletterSubscription`), moderation (`ReviewReport`) và hội thoại support (`TicketMessage`). Migrations là nguồn schema vận hành; các bảng framework như `django_migrations`, `django_content_type`, `django_admin_log` không phải yêu cầu SRS riêng.

Kiểm kê trực tiếp bằng Django shell: `from django.apps import apps; print([(m._meta.label, m._meta.db_table) for m in apps.get_models(include_auto_created=True)])`. CI kiểm tra migration drift và migrate PostgreSQL, test constraints/concurrency. Truy vết chức năng và phần chưa hoàn thành xem [RTM](TRACEABILITY_MATRIX.md); số bảng không thay thế test nghiệp vụ.
