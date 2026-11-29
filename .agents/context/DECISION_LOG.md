# Architectural Decision Log (ADR) — Healing Tourism

Mọi quyết định kiến trúc quan trọng đều được ghi nhận tại đây trước khi triển khai. Không Agent nào được tự ý thay đổi các quyết định ở trạng thái `PROPOSED` hoặc `ACCEPTED` nếu chưa thông qua `master-orchestrator` và người dùng.

---

## ADR-001: Kiến trúc Modular Monolith với Ranh giới 8 Module Nghiệp vụ
- **Ngày**: 2026-11-29
- **Trạng thái**: `PROPOSED` (Trình người dùng phê duyệt)
- **Bối cảnh**: `SRS.docx` (Mục 14.1) và Rule `02-architecture-code.md` yêu cầu hệ thống phân lớp rõ ràng, chịu tải mục tiêu 1.000 CCU (spike 2.000 CCU), dễ bảo trì và có thể mở rộng sang Marketplace nhưng không làm phức tạp vận hành ban đầu bằng Microservices.
- **Quyết định**:
  - Xây dựng theo kiến trúc **Modular Monolith** (Stateless Application Tier + Transactional PostgreSQL), tách thành 8 module độc lập có giao diện (public facade/use-case) rõ ràng:
    1. `catalog` (Tours, Destinations, Activities, Packages, Departures, Safety Requirements)
    2. `identity` (Auth, Users, Profiles, Roles, Permissions, MFA, Sessions)
    3. `inventory` (Capacity Pools, Atomic Holds, Hold Expiry Worker)
    4. `booking` (Booking Lifecycle, Guest Validation, Price/Policy Snapshots, Coupons)
    5. `payment` (Payment Intents, Sandbox Adapters, Webhook Verification, Refunds, Ledger)
    6. `content` (CMS Banners, Blog Posts, FAQs, Policies, Reviews, Favorites)
    7. `support` (Support Tickets, Transactional Outbox Notifications)
    8. `partner` (Partner Onboarding, Legal Verification, Tenant Isolation, Settlements)
- **Hệ quả & Rollback**: Giảm độ trễ mạng nội bộ, cho phép dùng chung transaction ACID giữa `booking` và `inventory`, và dễ dàng tách module ra service riêng khi lưu lượng thực tế vượt ngưỡng một cụm DB.

---

## ADR-002: Stack Công nghệ Full-Stack (Next.js App Router + TypeScript Strict + PostgreSQL + Prisma)
- **Ngày**: 2026-11-29
- **Trạng thái**: `PROPOSED` (Trình người dùng phê duyệt)
- **Bối cảnh**: `SRS.docx` (Mục 14.2) đề xuất Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, PostgreSQL và Prisma. Cần hỗ trợ đồng thời SSR/ISR cho SEO của 26 trang công khai (`PAGE-01`..`PAGE-24`) và các route quản trị/đối tác (`PAGE-25`, `PAGE-26`) cùng hệ thống API chặt chẽ.
- **Quyết định**:
  - **Frontend & Routing**: Next.js (App Router, React Server Components cho các trang danh mục/SEO, Client Components tối giản cho bản đồ, bộ lọc và form đặt chỗ), TypeScript (`strict: true`), Tailwind CSS (biên dịch tại build-time, loại bỏ CDN runtime).
  - **Backend API & Domain**: Tầng Use-Case và Domain tách biệt hoàn toàn trong `src/modules/<module>/`, được gọi qua Route Handlers (`/api/v1/...`) hoặc Server Actions có Zod runtime validation, rate limiting và chuẩn hóa lỗi (RFC 7807 Problem Details).
  - **Database & Migration**: PostgreSQL 16 + Prisma ORM (kết hợp Raw SQL có tham số hóa `prisma.$queryRaw` cho các câu lệnh khóa dòng `SELECT ... FOR UPDATE` hoặc atomic conditional updates trong `inventory_holds`).
- **Hệ quả**: Thống nhất kiểu dữ liệu từ DB đến UI, đáp ứng hoàn hảo yêu cầu SEO, CWV (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`) và bảo mật kiểu dữ liệu.

---

## ADR-003: Cơ chế Giữ chỗ Nguyên tử (Atomic Inventory Hold) & Chống Oversell tại PostgreSQL
- **Ngày**: 2026-11-29
- **Trạng thái**: `PROPOSED` (Trình người dùng phê duyệt)
- **Bối cảnh**: Mục 7 (`FR-14`, `FR-17`) của `SRS.docx` và Rule `04-booking-payments.md` yêu cầu kiểm soát tuyệt đối `confirmed_seats + active_hold_seats <= max_capacity`, xử lý tranh chấp khi nhiều người đặt chỗ cuối cùng cùng lúc và tự động giải phóng chỗ khi hết hạn thanh toán.
- **Quyết định**:
  - Lưu trữ `max_capacity`, `confirmed_seats`, `active_hold_seats` trên bảng `tour_departures` kèm `CHECK (confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity)`.
  - Khi khách tạo yêu cầu giữ chỗ/đặt tour:
    1. Kiểm tra `idempotency_key` theo `(user_id, operation, idempotency_key)` và `request_fingerprint`.
    2. Thực hiện cập nhật nguyên tử có điều kiện trong một transaction ngắn:
       `UPDATE tour_departures SET active_hold_seats = active_hold_seats + $qty WHERE id = $departure_id AND status = 'OPEN' AND booking_cutoff_at > NOW() AND (confirmed_seats + active_hold_seats + $qty) <= max_capacity RETURNING *;`
    3. Chèn bản ghi `inventory_holds` (`status = 'ACTIVE'`, `expires_at = NOW() + INTERVAL '15 minutes'`) và `bookings` (`status = 'PENDING_PAYMENT'`) cùng snapshot giá VND (`BIGINT`) và chính sách.
  - Tiến trình thu hồi hold hết hạn chạy idempotent: chuyển `inventory_holds.status = 'EXPIRED'` và giảm `active_hold_seats` tương ứng trong cùng một transaction.
  - Nếu cổng thanh toán gửi webhook `SUCCEEDED` tới **sau khi** hold đã `EXPIRED` và không còn đủ chỗ trống, đơn hàng bắt buộc chuyển sang trạng thái `EXCEPTION_RECONCILE` để cảnh báo nhân viên xử lý hoàn tiền hoặc đổi lịch, tuyệt đối không ép tăng `confirmed_seats` vượt `max_capacity`.

---

## ADR-004: Bảo toàn Giao diện Prototype Gốc (`index.html`, `index_bottom.html`, `styles.css`)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Người dùng yêu cầu rõ trong ràng buộc: *"Không xóa giao diện hiện tại"*.
- **Quyết định**:
  - Giữ nguyên 100% các file `index.html`, `index_bottom.html`, `styles.css`, `background.jpg` và thư mục `assets/` làm chuẩn tham chiếu thị giác (Visual Golden Reference).
  - Khi khởi tạo ứng dụng Full-stack ở giai đoạn tiếp theo (sau khi người dùng phê duyệt), toàn bộ thiết kế từ `index.html` và `index_bottom.html` sẽ được trích xuất thành Design System components và đa trang trong cấu trúc ứng dụng mà không xóa các tệp bản mẫu gốc.
