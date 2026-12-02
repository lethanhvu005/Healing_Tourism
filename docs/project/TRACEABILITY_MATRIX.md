# REQUIREMENTS TRACEABILITY MATRIX (RTM) — HEALING TOURISM

> Current implementation supplement (2026-12-01): [26 PAGE route/phase/issue mapping and catalog evidence](ISSUE-9-CATALOG-DISCOVERY.md), [account/privacy evidence](ISSUE-8-ACCOUNT-PRIVACY.md), [payment remaining work](ISSUE-7-PAYMENT-STATUS.md). Historical Prototype/Planned rows below describe the initial design baseline and are superseded by these verified, scoped checkpoints. Full 42 FR/8 NFR/16 TC reconciliation remains issue #13; no blanket DONE claim.

> **Đối chiếu toàn diện**: 42 Yêu cầu chức năng (`FR-01`..`FR-42`), 8 Yêu cầu phi chức năng (`NFR-01`..`NFR-08`), 26 Trang (`PAGE-01`..`PAGE-26`) và 16 Kịch bản kiểm thử bắt buộc (`TC-01`..`TC-16`) từ `SRS.docx`.

---

> Checkpoint 2026-12-02: PAGE-26 / FR-32..36, FR-40..41 đã có `/management` và operations API, xem [ISSUE-11-OPERATIONS-STATUS.md](ISSUE-11-OPERATIONS-STATUS.md). Trạng thái PARTIAL vì đổi lịch/provider refund còn ở #7. Bảng lịch sử phía dưới không thay thế bằng chứng checkpoint này.

## 1. Ma Trận Truy Vết 26 Trang Độc Lập (`PAGE-01` → `PAGE-26` — SRS Section 4)

Checkpoint issue #10 (2026-12-02): PAGE-19..24 đã có route CMS độc lập, DB publication/SEO, moderation review, ticket thread, inbox và newsletter double opt-in. Chi tiết code, quyền, dữ liệu và test ở [ISSUE-10-CONTENT-COMMUNITY.md](ISSUE-10-CONTENT-COMMUNITY.md). SMTP/hosting production vẫn thuộc #14; đổi lịch/tài chính provider thuộc #7. Các nhãn Prototype/Planned bên dưới là bảng lịch sử và chưa phải bằng chứng runtime hiện tại.

| Mã Trang | Tên Trang | Route URL | Vai trò truy cập | Yêu cầu FR liên quan | Thiết kế (Phase 04) | Triển khai Code (Phase 07) | Trạng thái hiện tại |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `PAGE-01` | Trang chủ | `/` | Public (`GUEST`+) | `FR-01`..`FR-07` | `TASK-0401` | `TASK-0701` | Prototype (`index.html`, `index_bottom.html`) |
| `PAGE-02` | Khám phá | `/explore` | Public (`GUEST`+) | `FR-04`, `FR-06`, `FR-12` | `TASK-0401` | `TASK-0701` | Prototype section (`#explore`) |
| `PAGE-03` | Danh sách tour | `/tours` | Public (`GUEST`+) | `FR-08`, `FR-09`, `FR-10` | `TASK-0401` | `TASK-0701` | Planned Multi-page Route |
| `PAGE-04` | Chi tiết tour | `/tours/[slug]` | Public (`GUEST`+) | `FR-11`, `FR-12`, `FR-13`, `FR-14`, `FR-15` | `TASK-0401` | `TASK-0701` | Planned Multi-page Route |
| `PAGE-05` | Danh sách điểm đến | `/destinations` | Public (`GUEST`+) | `FR-06`, `FR-34` | `TASK-0401` | `TASK-0701` | Prototype section (`#destinations`) |
| `PAGE-06` | Chi tiết điểm đến | `/destinations/[slug]` | Public (`GUEST`+) | `FR-06`, `FR-12` | `TASK-0401` | `TASK-0701` | Prototype modal (`#destination-modal`) |
| `PAGE-07` | Danh mục trải nghiệm | `/activities` | Public (`GUEST`+) | `FR-04`, `FR-34` | `TASK-0401` | `TASK-0701` | Prototype section (`#experiences`) |
| `PAGE-08` | Chi tiết danh mục | `/activities/[slug]` | Public (`GUEST`+) | `FR-04`, `FR-08` | `TASK-0401` | `TASK-0701` | Planned Multi-page Route |
| `PAGE-09` | Tìm kiếm | `/search` | Public (`GUEST`+) | `FR-03`, `FR-08`, `FR-09`, `FR-10` | `TASK-0401` | `TASK-0701` | Planned Multi-page Route |
| `PAGE-10` | Đặt tour | `/checkout` | `CUSTOMER`+ | `FR-16`, `FR-17`, `FR-18`, `FR-19` | `TASK-0401` | `TASK-0703` | Prototype mock (`#planner-modal` - cần thay bằng server logic) |
| `PAGE-11` | Thanh toán | `/payment` | `CUSTOMER`+ | `FR-21`, `FR-22` | `TASK-0401` | `TASK-0704` | Planned Multi-page Route |
| `PAGE-12` | Kết quả đặt tour | `/booking-confirmation` | `CUSTOMER`+ | `FR-20`, `FR-24` | `TASK-0401` | `TASK-0704` | Planned Multi-page Route |
| `PAGE-13` | Đơn đặt tour | `/my-bookings` | `CUSTOMER`+ | `FR-20`, `FR-27` | `TASK-0401` | `TASK-0705` | Planned Multi-page Route |
| `PAGE-14` | Chi tiết đơn hàng | `/my-bookings/[id]` | `CUSTOMER` (Owner) | `FR-23`, `FR-24`, `FR-27` | `TASK-0401` | `TASK-0705` | Planned Multi-page Route |
| `PAGE-15` | Danh sách yêu thích | `/favorites` | `CUSTOMER`+ | `FR-28` | `TASK-0401` | `TASK-0702` | Planned Multi-page Route |
| `PAGE-16` | Hồ sơ cá nhân | `/profile` | `CUSTOMER`+ | `FR-26` | `TASK-0401` | `TASK-0702` | Planned Multi-page Route |
| `PAGE-17` | Đăng nhập | `/login` | Public (`GUEST`) | `FR-25` | `TASK-0401` | `TASK-0702` | Planned Multi-page Route |
| `PAGE-18` | Đăng ký | `/register` | Public (`GUEST`) | `FR-25` | `TASK-0401` | `TASK-0702` | Planned Multi-page Route |
| `PAGE-19` | Cẩm nang du lịch | `/blog` | Public (`GUEST`+) | `FR-07`, `FR-39` | `TASK-0401` | `TASK-0706` | Planned Multi-page Route |
| `PAGE-20` | Chi tiết bài viết | `/blog/[slug]` | Public (`GUEST`+) | `FR-07`, `FR-39` | `TASK-0401` | `TASK-0706` | Planned Multi-page Route |
| `PAGE-21` | Liên hệ | `/contact` | Public (`GUEST`+) | `FR-31`, `FR-39` | `TASK-0401` | `TASK-0706` | Prototype section (`#contact`) |
| `PAGE-22` | Giới thiệu | `/about` | Public (`GUEST`+) | `FR-07`, `FR-39` | `TASK-0401` | `TASK-0706` | Prototype section (`#about`) |
| `PAGE-23` | Câu hỏi thường gặp | `/faq` | Public (`GUEST`+) | `FR-31`, `FR-39` | `TASK-0401` | `TASK-0706` | Planned Multi-page Route |
| `PAGE-24` | Chính sách | `/policies` | Public (`GUEST`+) | `FR-11`, `FR-23`, `FR-39`, `NFR-08` | `TASK-0401` | `TASK-0706` | Planned Multi-page Route |
| `PAGE-25` | Khu vực đối tác | `/partner` | `PARTNER` (Verified) | `FR-37`, `FR-42` | `TASK-0401` | `TASK-0707` | Planned Multi-page Route (Phase 3 P2) |
| `PAGE-26` | Khu vực quản trị | `/admin` | `STAFF`, `ADMIN`, `SUPER_ADMIN` | `FR-32`..`FR-41` | `TASK-0401` | `TASK-0705` | Planned Multi-page Route |

---

## 2. Ma Trận Truy Vết 42 Yêu Cầu Chức Năng (`FR-01` → `FR-42`)

| Mã FR | Tên yêu cầu (SRS) | Phân hệ (Module) | Ưu tiên | Bảng DB chính (Phase 03) | API Endpoint chính (Phase 05) | Kịch bản Test | Trạng thái |
| :---: | :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| `FR-01` | Header và Navigation | `catalog` / UI | P0 | `banners`, `posts` | `GET /api/v1/cms/navigation` | `QG-E` | Specifying |
| `FR-02` | Hero Banner | `content` / UI | P0 | `banners` | `GET /api/v1/cms/banners` | `QG-E` | Prototype + Specifying |
| `FR-03` | Công cụ tìm kiếm tour | `catalog` | P0 | `tours`, `destinations`, `tour_departures` | `GET /api/v1/tours/search` | `TC-01` | Specifying |
| `FR-04` | Danh mục trải nghiệm | `catalog` | P0 | `activities`, `tour_activities` | `GET /api/v1/activities` | `QG-C` | Specifying |
| `FR-05` | Tour nổi bật | `catalog` | P0 | `tours`, `tour_departures` | `GET /api/v1/tours?featured=true` | `QG-C` | Specifying |
| `FR-06` | Điểm đến nổi bật | `catalog` | P0 | `destinations` | `GET /api/v1/destinations` | `QG-C` | Specifying |
| `FR-07` | Nội dung bổ sung trang chủ | `content` | P0 | `reviews`, `partners`, `posts` | `GET /api/v1/cms/home-feed` | `QG-E` | Specifying |
| `FR-08` | Danh sách tour (Grid/List) | `catalog` | P0 | `tours`, `tour_images`, `tour_packages` | `GET /api/v1/tours` | `TC-01` | Specifying |
| `FR-09` | Bộ lọc nâng cao (URL-synced) | `catalog` | P0 | `tours`, `tour_departures`, `safety_requirements` | `GET /api/v1/tours` | `TC-01` | Specifying |
| `FR-10` | Sắp xếp tour (6 tiêu chí) | `catalog` | P0 | `tours`, `tour_departures` | `GET /api/v1/tours?sort=...` | `QG-C` | Specifying |
| `FR-11` | Chi tiết tour & điều kiện an toàn | `catalog` | P0 | `tours`, `tour_itineraries`, `safety_requirements` | `GET /api/v1/tours/{slug}` | `TC-15` | Specifying |
| `FR-12` | Bản đồ điểm đến đã xác minh | `catalog` | P1 | `destinations`, `tours` | `GET /api/v1/destinations/{slug}/map-pois` | `QG-D` | Specifying |
| `FR-13` | Gợi ý tour liên quan | `catalog` | P1 | `tours`, `tour_activities` | `GET /api/v1/tours/{slug}/related` | `QG-C` | Specifying |
| `FR-14` | Quản lý lịch khởi hành | `inventory` | P0 | `tour_departures` | `GET /api/v1/tours/{slug}/departures` | `TC-02`, `TC-03` | Specifying |
| `FR-15` | Quản lý gói dịch vụ | `catalog` | P0 | `tour_packages` | `GET /api/v1/tours/{slug}/packages` | `QG-C` | Specifying |
| `FR-16` | Quy trình đặt tour đầu-cuối | `booking` | P0 | `bookings`, `booking_guests`, `inventory_holds` | `POST /api/v1/bookings/holds` | `TC-03`, `TC-15` | Specifying |
| `FR-17` | Kiểm soát số lượng chỗ & TTL Hold | `inventory` | P0 | `tour_departures`, `inventory_holds` | `POST /api/v1/bookings/holds` | `TC-02`, `TC-03`, `TC-08`, `TC-13` | Specifying |
| `FR-18` | Thông tin khách & người giám hộ | `booking` | P0 | `booking_guests` | `POST /api/v1/bookings` | `TC-15` | Specifying |
| `FR-19` | Tính giá VND tại máy chủ & Snapshot | `booking` | P0 | `bookings`, `tour_packages`, `coupons` | `POST /api/v1/bookings/quote` | `TC-04`, `TC-07`, `TC-16` | Specifying |
| `FR-20` | Máy trạng thái đơn đặt tour | `booking` | P0 | `bookings`, `booking_status_history` | `GET /api/v1/bookings/{id}` | `TC-05`, `TC-08`, `TC-09` | Specifying |
| `FR-21` | Phương thức thanh toán (QR/Online/Cọc) | `payment` | P0 (Prod) | `payments` | `POST /api/v1/payments/intents` | `TC-05` | Specifying |
| `FR-22` | Xử lý giao dịch & Webhook HMAC | `payment` | P0 (Prod) | `payments`, `transactions` | `POST /api/v1/webhooks/payment/{provider}` | `TC-05`, `TC-06`, `TC-07`, `TC-08` | Specifying |
| `FR-23` | Hủy tour và hoàn tiền | `payment` + `booking` | P1 | `refunds`, `bookings` | `POST /api/v1/bookings/{id}/cancel`, `POST /api/v1/admin/refunds/{id}/approve` | `TC-09`, `TC-10`, `TC-14` | Specifying |
| `FR-24` | Xác nhận đặt tour & Mã QR | `booking` | P0 | `bookings`, `outbox_events` | `GET /api/v1/bookings/{id}/confirmation` | `QG-C` | Specifying |
| `FR-25` | Authentication | `identity` | P0 | `users` | `POST /api/v1/auth/register`, `/login`, `/logout`, `/reset-password` | `TC-12` | Specifying |
| `FR-26` | Hồ sơ cá nhân & Quyền riêng tư | `identity` | P0 | `users`, `profiles` | `GET/PATCH /api/v1/me`, `POST /api/v1/me/delete-request` | `QG-D` | Specifying |
| `FR-27` | Quản lý đơn đặt tour của khách | `booking` | P0 | `bookings`, `booking_guests` | `GET /api/v1/me/bookings` | `TC-09` | Specifying |
| `FR-28` | Tour yêu thích | `content` | P0 | `favorites` | `GET/POST/DELETE /api/v1/me/favorites` | `QG-C` | Specifying |
| `FR-29` | Review và Rating xác thực | `content` | P1 | `reviews`, `bookings` | `POST /api/v1/tours/{slug}/reviews` | `QG-C` | Specifying |
| `FR-30` | Thông báo In-app & Email Outbox | `support` | P1 | `notifications`, `outbox_events` | `GET /api/v1/me/notifications` | `TC-14` | Specifying |
| `FR-31` | Chăm sóc khách hàng & Support Ticket | `support` | P1 | `support_tickets` | `POST /api/v1/support/tickets` | `QG-C` | Specifying |
| `FR-32` | Admin Dashboard thống kê thực | `booking` + `payment` | P0 | `bookings`, `payments`, `refunds` | `GET /api/v1/admin/dashboard/metrics` | `TC-12` | Specifying |
| `FR-33` | Admin Quản lý tour & kiểm duyệt | `catalog` | P0 | `tours`, `tour_packages`, `tour_departures`, `safety_requirements` | `POST/PATCH /api/v1/admin/tours` | `TC-14`, `TC-16` | Specifying |
| `FR-34` | Admin Quản lý điểm đến & danh mục | `catalog` | P0 | `destinations`, `activities` | `POST/PATCH /api/v1/admin/destinations` | `TC-12` | Specifying |
| `FR-35` | Admin Quản lý đơn hàng & hoàn tiền | `booking` + `payment` | P0 | `bookings`, `refunds` | `GET/PATCH /api/v1/admin/bookings` | `TC-10`, `TC-12` | Specifying |
| `FR-36` | Admin Quản lý khách hàng | `identity` | P0 | `users`, `profiles` | `GET /api/v1/admin/customers` | `TC-12` | Specifying |
| `FR-37` | Admin Quản lý đối tác & đối soát | `partner` | P2 | `partners`, `partner_settlements` | `GET/PATCH /api/v1/admin/partners` | `TC-11` | Specifying |
| `FR-38` | Admin Quản lý khuyến mãi (Voucher) | `booking` | P1 | `coupons`, `coupon_usages` | `POST/PATCH /api/v1/admin/coupons` | `TC-04` | Specifying |
| `FR-39` | CMS Quản lý nội dung & SEO | `content` | P0/P1 | `posts`, `banners` | `POST/PATCH /api/v1/admin/cms/*` | `QG-D` (XSS) | Specifying |
| `FR-40` | Báo cáo và xuất dữ liệu CSV/Excel | `booking` + `payment` | P1 | `bookings`, `payments`, `partner_settlements` | `GET /api/v1/admin/reports/export` | `TC-12` | Specifying |
| `FR-41` | Phân quyền RBAC và Nhật ký Audit | `identity` | P0 | `roles`, `permissions`, `audit_logs` | `GET /api/v1/admin/audit-logs` | `TC-11`, `TC-12` | Specifying |
| `FR-42` | Partner Portal (Multi-tenant) | `partner` | P2 | `partners`, `tours`, `tour_departures`, `partner_settlements` | `GET/POST/PATCH /api/v1/partner/*` | `TC-11` | Specifying |

---

## 3. Ma Trận Truy Vết 8 Yêu Cầu Phi Chức Năng (`NFR-01` → `NFR-08`)

| Mã NFR | Nhóm yêu cầu | Chỉ số mục tiêu & Ràng buộc (SRS Section 16 & Rules) | Tài liệu thiết kế / Kiểm chứng | Gate kiểm định |
| :---: | :--- | :--- | :--- | :---: |
| `NFR-01` | **Hiệu suất (Performance)** | CWV p75: `LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`; Tải `1.000 CCU` (`2.000 Spike`): `p95 Read <= 300ms`, `Booking <= 800ms`, `5xx < 0.5%`. | `docs/architecture/SYSTEM_ARCHITECTURE.md`, `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` | `PG-10` / `QG-F` |
| `NFR-02` | **Bảo mật (Security)** | OWASP ASVS Level 2, HTTPS/HSTS, CSP, RBAC server-side, MFA cho Admin, Parameterized SQL, HMAC Webhook, không lưu PAN/CVV, không commit secret. | `docs/architecture/SYSTEM_ARCHITECTURE.md`, `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` | `PG-09` / `QG-D` |
| `NFR-03` | **SEO** | Dynamic Metadata, `sitemap.xml`, `robots.txt`, Canonical URL, Open Graph, Structured Data thật, chặn index `/checkout`, `/payment`, `/my-bookings`, `/profile`, `/partner`, `/admin`. | `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md` | `PG-04` / `QG-E` |
| `NFR-04` | **Accessibility** | WCAG 2.2 AA: tương phản `>= 4.5:1`, điều hướng bàn phím 100%, Focus state & Focus trap, Alt text, Form label + `aria-describedby`, `prefers-reduced-motion`. | `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md` | `PG-04` / `QG-E` |
| `NFR-05` | **Khả năng mở rộng (Scalability)** | Modular Monolith 8 modules + Adapter/Feature Flag sẵn sàng mở rộng vé xe/tàu/máy bay, lưu trú, combo, mobile app khi có nguồn cung. | `docs/architecture/SYSTEM_ARCHITECTURE.md` | `PG-02` / `QG-A` |
| `NFR-06` | **Khả năng bảo trì (Maintainability)** | TypeScript `strict: true`, Clean Architecture 5 lớp, không hardcode dữ liệu nghiệp vụ, error model chuẩn RFC 7807, logging có `correlation_id`. | `docs/architecture/SYSTEM_ARCHITECTURE.md`, `docs/api/API_CONTRACT_SPECIFICATION.md` | `PG-06` / `QG-B` |
| `NFR-07` | **Tính ổn định (Reliability)** | Xử lý lỗi mạng/timeout, bảo toàn dữ liệu form, đủ trạng thái `loading/empty/error/403/404/500`, SLO đề xuất `99.9%`, `RPO <= 15m`, `RTO <= 60m`. | `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`, `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` | `PG-11` / `QG-F` |
| `NFR-08` | **Quyền riêng tư (Privacy)** | Thu thập PII tối thiểu, tách biệt consent marketing, quy trình xuất/xóa dữ liệu cá nhân (`/profile`), redact PII/token khỏi log. | `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md` | `PG-09` / `QG-D` |
