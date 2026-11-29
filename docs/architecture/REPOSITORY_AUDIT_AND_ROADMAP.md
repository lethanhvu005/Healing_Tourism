# Báo Cáo Rà Soát Repository, Kiến Trúc Full-Stack & Kế Hoạch Phát Triển — Healing Tourism

> **Phiên bản**: 1.0 | **Ngày lập**: 2026-11-29 | **Tác giả**: `master-orchestrator` (Principal Software Architect & Master AI Agent Orchestrator)

---

## Phần I. Báo Cáo Repository Audit (`repository-audit`)

### 1. Kiểm kê hiện trạng Repository (Inventory & Baseline)

| Nhóm tài nguyên | Đường dẫn | Kích thước / Số lượng | Trạng thái & Đánh giá tương thích |
| :--- | :--- | :--- | :--- |
| **Workspace Rules** | `.agents/rules/00-agent-contract.md` .. `09-skill-routing.md` | 10 files (`15.107 bytes`) | **Tương thích 100%** với Google Antigravity (`trigger: always_on`, mỗi file `< 24 KB`, tổng dung lượng `~3.800 tokens < 20.000 tokens budget`). Đã giữ nguyên toàn bộ 10 Rules. |
| **Workspace Skills** | `.agents/skills/*/SKILL.md` | 23 folders (`23 SKILL.md`) | **Tương thích 100%** với chuẩn Progressive Disclosure của Google Antigravity (`name` trùng tên thư mục `kebab-case`, `description` rõ ràng). Đã giữ nguyên toàn bộ 23 Skills. |
| **Custom Agents** | `.agents/agents/*.md` | 8 files | **Đã chuẩn hóa & xác minh YAML (0 lỗi)**: 1 Main Agent (`master-orchestrator`) + 7 Specialist Subagents (`business-system-analyst`, `system-database-architect`, `product-ui-ux-designer`, `senior-backend-engineer`, `senior-frontend-engineer`, `qa-security-reviewer`, `devops-performance-engineer`). |
| **Multi-Agent Governance** | `.agents/context/*.md` | 5 files | Đã thiết lập `SHARED_CONTEXT.md`, `HANDOFF_PROTOCOL.md`, `TASK_BOARD.md`, `DECISION_LOG.md`, `QUALITY_GATES.md`. |
| **Tài liệu đặc tả** | `SRS.docx` | `117.056 bytes` (`1.235` dòng) | Đặc tả toàn diện: 22 chương, 6 vai trò, 26 trang độc lập (`PAGE-01`..`PAGE-26`), 42 nhóm yêu cầu chức năng (`FR-01`..`FR-42`), 8 nhóm yêu cầu phi chức năng (`NFR-01`..`NFR-08`), 21+ nhóm bảng dữ liệu và 16 kịch bản kiểm thử bắt buộc. |
| **Giao diện Trang chủ — Phần trên (Hero)** | `index.html`, `styles.css`, `background.jpg`, `assets/` | `10.174 B`, `13.388 B`, `2.02 MB` (4K) | Phần trên (Above-the-Fold) của Trang chủ (`PAGE-01: /`): Hero Banner toàn màn hình (`100vw x 100vh`) theo thẩm mỹ *Cinematic Nature + Glassmorphism*, ảnh nền 4K `3840 x 2160` sắc nét. |
| **Giao diện Trang chủ — Phần dưới (Body & Footer)** | `index_bottom.html` | `151.751 bytes` (`2.894` dòng) | Phần dưới (Below-the-Fold) của Trang chủ (`PAGE-01: /`), nối liền phía dưới `index.html` qua cầu chuyển tiếp sóng núi SVG (`HERO-TO-LIGHT SEAMLESS TRANSITION BRIDGE`), gồm `#destinations`, `#explore`, `#experiences`, `#about`, `#stories`, `#plan`, `#contact`, `#destination-modal`, `#planner-modal`. |
| **Backend / DB / Tests / CI** | *(Chưa khởi tạo)* | `0` files | Chưa có `package.json`, lockfile, framework, database schema, migration, test suite hay CI/CD workflow. |

---

### 2. Phân tích Khoảng cách & Rủi ro Kỹ thuật (Gap Analysis P0 – P3)

| Mã | Mức độ | Hạng mục & Bằng chứng (File / Line) | Phân tích Khoảng cách so với `SRS.docx` & Rules | Hướng khắc phục ở Giai đoạn Phát triển |
| :--- | :--- | :--- | :--- | :--- |
| **GAP-01** | **P0 (Blocker)** | Chưa có Backend, Database, Auth & Booking Engine | Toàn bộ 42 yêu cầu chức năng (`FR-01`..`FR-42`) về danh mục động, tìm kiếm server-side, giữ chỗ nguyên tử (`inventory_holds`), đặt tour, thanh toán sandbox, RBAC 6 vai trò và CMS hiện chưa có tầng backend và PostgreSQL. | Khởi tạo kiến trúc Modular Monolith (Django 5.2 LTS + DRF + ReactJS (Vite + TypeScript Strict) + PostgreSQL 16) theo từng Vertical Slice. |
| **GAP-02** | **P0 (Blocker)** | Kiến trúc đơn trang tĩnh so với yêu cầu 26 trang độc lập (`index.html`, `index_bottom.html`) | Mục 4 `SRS.docx` và Rule `05-ui-ux-accessibility.md` yêu cầu 26 routes độc lập (`/` đến `/admin`), hỗ trợ deep-linking, SSR/SEO và không nhồi toàn bộ chức năng vào một trang đơn. Trong `index.html` các liên kết đang trỏ tới `#`, `#plan`, `#explore`. | Tách `index.html` (Hero) và `index_bottom.html` (Body sections) thành các component tái sử dụng trong Design System và phân bổ đúng vào 26 routes độc lập, giữ nguyên file gốc làm chuẩn đối chiếu. |
| **GAP-03** | **P0 (Blocker)** | Logic tính giá & đặt tour giả lập ở Client (`index_bottom.html` dòng `1730–2880`, `#planner-modal`) | `index_bottom.html` đang tính tổng tiền chuyến đi bằng JavaScript phía client theo đơn vị USD và hiển thị thông báo giả lập thành công. Vi phạm Rule `01-product-scope.md`, `02-architecture-code.md`, `04-booking-payments.md` và `FR-19` (giá phải tính tại server bằng số nguyên VND, không giả lập giao dịch thành công). | Chuyển toàn bộ logic báo giá, kiểm tra điều kiện tham gia, kiểm tra tồn chỗ và giữ chỗ về Backend Service (`booking` & `inventory` modules) với tiền tệ VND (`BIGINT`). |
| **GAP-04** | **P1 (High)** | Số liệu thống kê và đánh giá cứng chưa kết nối DB (`index.html` dòng `151–195`; `index_bottom.html` `#stories`) | `index.html` đang hiển thị cứng `300+ Destinations`, `50K+ Happy Travelers`, `4.8 Average Rating` và `index_bottom.html` hiển thị các đánh giá mẫu cố định. Theo `FR-02`, `FR-07`, `FR-29` và Rule `01-product-scope.md`, dữ liệu phải lấy từ DB thực hoặc gắn nhãn Demo rõ ràng khi chưa có dữ liệu thật. | Kết nối số liệu/đánh giá từ bảng `tours`, `bookings`, `reviews` đã xác thực hoặc gắn badge `[Dữ liệu Demo]` rõ ràng trong môi trường thử nghiệm. |
| **GAP-05** | **P1 (High)** | Phụ thuộc Tailwind Play CDN & 24 ảnh Unsplash ngoài (`index_bottom.html` dòng `14` & 24 URL `images.unsplash.com`) | Dùng `<script src="https://cdn.tailwindcss.com"></script>` lúc runtime làm chậm LCP/INP và xung đột với CSP chặt chẽ (Rule `03-security-privacy.md`); 24 ảnh từ `images.unsplash.com` vi phạm Rule `05-ui-ux-accessibility.md` (*"Không phụ thuộc vào ảnh mẫu bên ngoài"*). | Biên dịch Tailwind CSS tại build-time, lưu trữ ảnh điểm đến Việt Nam hợp lệ trong kho tài nguyên/storage của dự án với định dạng WebP/AVIF và `srcset`/`sizes`. |
| **GAP-06** | **P2 (Medium)** | Nội dung ngôn ngữ & địa danh mẫu nước ngoài (`TrailNest`, `Banff National Park, Canada`) | Giao diện mẫu đang dùng thương hiệu tham chiếu `TrailNest` và địa danh Canada/Mỹ bằng tiếng Anh, trong khi Mục 1 & Mục 3.1 `SRS.docx` yêu cầu nền tảng **Healing Tourism tại Việt Nam** và không sao chép nguyên trạng thương hiệu/nội dung mẫu vào kinh doanh thực tế. | Bản địa hóa nội dung sang tiếng Việt (hỗ trợ đa ngôn ngữ `vi/en` nếu cần) với các điểm đến chữa lành & khám phá thiên nhiên tại Việt Nam (Đà Lạt, Tây Bắc, Ninh Bình, Quảng Bình, Phú Yên...). |
| **GAP-07** | **P2 (Medium)** | Khả năng tiếp cận (WCAG 2.2 AA) & Responsive trên Mobile (`index.html`, `styles.css`) | `index.html` hiện khóa `overflow: hidden` toàn màn hình `100vw x 100vh`, chưa có mobile drawer menu và cần bổ sung `prefers-reduced-motion`, focus trap cho modal, cùng kiểm tra độ tương phản chữ trên nền kính mờ ở màn hình `360px`/`390px`. | Bổ sung responsive layout cho mobile (`360px`–`768px`), semantic landmarks, keyboard focus management và `@media (prefers-reduced-motion: reduce)`. |

---

## Phần II. Đề Xuất Kiến Trúc Full-Stack (`system-architecture`)

### 1. Kiến trúc tổng thể: Modular Monolith (API-First & Spec-Driven)

```mermaid
flowchart TD
    subgraph Client["Presentation Layer (ReactJS 19 + TypeScript Strict + Vite + React Router v7)"]
        PublicUI["Public Discovery & SEO Pages (PAGE-01..09, 19..24)"]
        CustomerUI["Customer Booking, Payment & Account (PAGE-10..18)"]
        PartnerUI["Partner Portal (PAGE-25 /partner)"]
        AdminUI["Admin & Staff Dashboard (PAGE-26 /admin)"]
    end

    subgraph AppLayer["Application & Security Boundary Layer"]
        EdgeGuard["Rate Limiter + Security Headers (CSP/HSTS/CORS) + Correlation ID"]
        AuthGuard["Authn & Deny-by-Default RBAC + Tenant Isolation Middleware"]
        Validation["Runtime Schema Validation (Zod) + Idempotency Interceptor"]
    end

    subgraph DomainModules["Business Logic Layer — 8 Domain Modules (Modular Monolith)"]
        M_Catalog["1. catalog\n(Tours, Destinations, Activities,\nPackages, Departures, Safety)"]
        M_Identity["2. identity\n(Users, Profiles, Roles,\nPermissions, MFA, Sessions)"]
        M_Inventory["3. inventory\n(Capacity Pools, Atomic Holds,\nTTL Expiry Release)"]
        M_Booking["4. booking\n(Order Lifecycle, Eligibility,\nVND Price Snapshot, Coupons)"]
        M_Payment["5. payment\n(Sandbox Gateway, Webhook HMAC,\nRefunds, Reconciliation Ledger)"]
        M_Content["6. content\n(CMS Banners, Blog, FAQ,\nVerified Reviews, Favorites)"]
        M_Support["7. support\n(Support Tickets, Transactional\nOutbox Email/Notifications)"]
        M_Partner["8. partner\n(Partner Onboarding, Legal Verify,\nCommission & Settlements)"]
    end

    subgraph DataLayer["Data Access & Persistence Layer"]
        Postgres[("PostgreSQL 16 (Primary ACID DB)\n21+ Domain Tables + Outbox + Audit Logs")]
        PgBouncer["Connection Pooler (PgBouncer / Supavisor)\nBounded Pool Budget"]
        CDN["CDN / Public Edge Cache\n(Catalog & Static Media Only - Never PII/Booking)"]
    end

    subgraph External["Resilient External Adapters (Sandbox / Feature-Flagged)"]
        PayGateway["Payment Sandbox Adapter\n(PayOS / VNPay / MoMo)"]
        EmailSink["Transactional Email Adapter\n(Resend / Postmark / Dev Sink)"]
        MapTile["Interactive Map Adapter\n(Leaflet + OpenStreetMap Verified POIs)"]
        ObjStorage["Private & Public Media Storage\n(AVIF/WebP + Signed Private Uploads)"]
    end

    Client --> EdgeGuard --> AuthGuard --> Validation --> DomainModules
    DomainModules --> PgBouncer --> Postgres
    PublicUI -.-> CDN
    M_Payment --> PayGateway
    M_Support --> EmailSink
    PublicUI --> MapTile
    M_Catalog --> ObjStorage
```

### 2. Luồng Giao dịch Giữ chỗ Nguyên tử & Thanh toán (Atomic Booking & Webhook Sequence)

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Customer Browser
    participant API as Booking & Payment API
    participant DB as PostgreSQL (ACID)
    participant PG as Payment Gateway (Sandbox)
    participant Worker as Expiry & Outbox Worker

    Customer->>API: POST /api/v1/bookings/holds (Idempotency-Key, departureId, packageId, guests)
    API->>DB: BEGIN TRANSACTION
    API->>DB: Kiểm tra Idempotency-Key & điều kiện tham gia / độ tuổi / cutoff
    API->>DB: UPDATE tour_departures SET active_hold_seats = active_hold_seats + N<br/>WHERE id = $id AND confirmed_seats + active_hold_seats + N <= max_capacity
    alt Hết chỗ (0 rows updated)
        API->>DB: ROLLBACK
        API-->>Customer: 409 Conflict (SOLD_OUT)
    else Còn chỗ (1 row updated)
        API->>DB: INSERT inventory_holds (ACTIVE, expires_at = NOW() + 15m)
        API->>DB: INSERT bookings (PENDING_PAYMENT, VND price & policy snapshot)
        API->>DB: INSERT audit_logs & COMMIT
        API-->>Customer: 201 Created (bookingId, holdExpiresAt, itemizedTotalVnd)
    end

    Customer->>API: POST /api/v1/payments/create-intent (bookingId, Idempotency-Key)
    API->>DB: Kiểm tra hold còn ACTIVE & lấy tổng tiền VND từ snapshot DB
    API->>PG: Khởi tạo phiên thanh toán Hosted Checkout / QR (Sandbox)
    PG-->>API: paymentUrl / qrPayload + providerRef
    API->>DB: INSERT payments (INITIATED)
    API-->>Customer: Redirect / Hiển thị QR (Trạng thái: Chờ xác minh từ máy chủ)

    PG->>API: POST /api/v1/webhooks/payment (Raw Body + Signature + Event ID)
    API->>API: Xác minh chữ ký HMAC trên Raw Body + Timestamp
    API->>DB: BEGIN TRANSACTION
    API->>DB: INSERT payment_events (event_id UNIQUE) — Chống replay/duplicate
    API->>DB: SELECT booking & inventory_hold FOR UPDATE
    alt Hold còn ACTIVE và số tiền VND khớp 100%
        API->>DB: UPDATE inventory_holds SET status = 'CONVERTED'
        API->>DB: UPDATE tour_departures SET active_hold_seats = active_hold_seats - N, confirmed_seats = confirmed_seats + N
        API->>DB: UPDATE bookings SET status = 'CONFIRMED'
        API->>DB: UPDATE payments SET status = 'SUCCEEDED'
        API->>DB: INSERT outbox_events (BOOKING_CONFIRMED_EMAIL) & audit_logs
        API->>DB: COMMIT
        API-->>PG: 200 OK
    else Hold đã EXPIRED (Thanh toán muộn) hoặc lệch số tiền
        API->>DB: UPDATE payments SET status = 'SUCCEEDED_LATE_OR_MISMATCH'
        API->>DB: UPDATE bookings SET status = 'EXCEPTION_RECONCILE' (Không ép tăng confirmed_seats!)
        API->>DB: INSERT outbox_events (ALERT_STAFF_RECONCILE) & audit_logs
        API->>DB: COMMIT
        API-->>PG: 200 OK
    end
    Worker->>DB: Quét outbox_events -> Gửi email xác nhận (Idempotent + Retry với Jitter)
```

### 3. Thiết kế Cơ sở Dữ liệu Cốt lõi (24 Bảng Chuẩn Hóa theo SRS Section 15)

| Phân nhóm | Các bảng dữ liệu PostgreSQL | Ràng buộc toàn vẹn & Chỉ mục (Constraints & Indexes) |
| :--- | :--- | :--- |
| **1. Identity & RBAC** | `users`, `profiles`, `roles`, `permissions`, `role_permissions`, `user_roles` | `users.email UNIQUE`; mật khẩu băm Argon2id; cờ `mfa_enabled` bắt buộc cho `ADMIN`/`SUPER_ADMIN`; soft-revoke phiên đăng nhập. |
| **2. Partner & Safety** | `partners`, `safety_requirements` | `partners.verification_status` (`PENDING`, `VERIFIED`, `SUSPENDED`); chỉ `VERIFIED` partner mới được xuất bản tour có điều kiện an toàn. |
| **3. Catalog & Taxonomy** | `destinations`, `activities`, `tours`, `tour_activities`, `tour_images`, `tour_itineraries`, `tour_packages` | `slug UNIQUE`; `base_price_vnd BIGINT CHECK (base_price_vnd >= 0)`; `min_age`, `max_age`, `require_guardian_consent`, `fitness_level`; composite index `(status, destination_id, base_price_vnd)`. |
| **4. Inventory & Departures** | `tour_departures`, `inventory_holds` | `CHECK (confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity)`; index `(tour_id, start_date, status)` và `(status, expires_at)` trên `inventory_holds`. |
| **5. Booking & Guests** | `bookings`, `booking_guests`, `booking_status_history`, `coupons`, `coupon_usages` | `bookings.booking_code UNIQUE`; `idempotency_key UNIQUE (user_id, idempotency_key)`; cột `price_snapshot_jsonb` và `policy_snapshot_jsonb` bất biến (`IMMUTABLE`). |
| **6. Payment, Refund & Settlement** | `payments`, `transactions`, `refunds`, `partner_settlements` | `transactions.provider_event_id UNIQUE`; `CHECK (refund_amount_vnd > 0)`; trigger/check đảm bảo tổng hoàn lũy kế `<= paid_amount_vnd`. |
| **7. Content, Ops & Audit** | `reviews`, `favorites`, `notifications`, `posts`, `banners`, `support_tickets`, `audit_logs`, `outbox_events` | `favorites UNIQUE (user_id, tour_id)`; `reviews.booking_id REFERENCES bookings(id)` (chỉ đơn `COMPLETED` mới được tạo review xác thực); `audit_logs` chỉ cho phép `INSERT` (append-only). |

### 4. Mô hình Công suất & Khả năng Chịu tải (Capacity Model cho 1.000 CCU / 2.000 Spike)

- **Phân biệt CCU và RPS**:
  - Với `1.000 CCU` (người dùng hoạt động đồng thời) và thời gian suy nghĩ trung bình (think time) `10–15 giây/thao tác`, lưu lượng tương đương **~70–100 RPS** ở tải chuẩn, và **~140–200 RPS** ở đỉnh spike `2.000 CCU`.
  - Phân bổ workload theo skill `load-testing`: **70% Catalog/Search** (`~70 RPS`), **20% Tour Detail** (`~20 RPS`), **8% Booking/Hold** (`~8 RPS`), **2% Sandbox Payment/Webhook** (`~2 RPS`).
- **Chiến lược tối ưu**:
  1. **Public Catalog Caching**: Các trang công khai (`/`, `/explore`, `/tours`, `/destinations`, `/activities`) sử dụng ISR / Edge Cache với `stale-while-revalidate` và cache tag invalidation khi Admin cập nhật giá/lịch, giảm >85% tải đọc trực tiếp vào PostgreSQL.
  2. **Zero Cache-Lock Dependency cho Tồn chỗ**: Số chỗ hiển thị trên trang danh sách là tham khảo; tại bước giữ chỗ/checkout (`8%` lưu lượng), hệ thống truy vấn trực tiếp PostgreSQL với giao dịch ngắn (`< 15ms`), tuyệt đối không gọi API bên thứ ba bên trong DB transaction.
  3. **Connection Pool Budget**: Đặt PgBouncer ở chế độ `transaction pooling`, giới hạn tổng kết nối từ tất cả stateless app replicas ở mức `<= 80%` `max_connections` của PostgreSQL kèm `statement_timeout = 5000ms` và `lock_timeout = 2000ms`.

---

## Phần III. Kế Hoạch Phát Triển Theo Từng Giai Đoạn (Vertical Slice Roadmap)

### Giai đoạn 1: MVP — Nền tảng Khám phá & Đặt Tour Đầu-Cuối (5 Vertical Slices)

1. **Slice 1.1 — Foundation, Design System & Multi-Page Shell**:
   - Khởi tạo cấu trúc dự án Full-stack (Django 5.2 LTS + DRF + ReactJS (Vite + TypeScript Strict + Tailwind Build-time) + PostgreSQL 16), bảo toàn nguyên vẹn `index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/`.
   - Chuyển hóa hệ thống màu sắc và 20+ UI components (Mục 3.3 SRS) vào Design System; dựng bộ khung điều hướng cho 26 trang độc lập (`PAGE-01`..`PAGE-26`).
   - *Gate nghiệm thu*: `QG-01` (`lint`, `typecheck`, `build`, `migration dry-run` PASS).
2. **Slice 1.2 — Public Discovery, Tour Catalog & Advanced Search (`FR-01`..`FR-13`)**:
   - Triển khai Trang chủ (`/`), Khám phá (`/explore`), Danh sách & Chi tiết Tour (`/tours`, `/tours/[slug]`), Điểm đến (`/destinations`, `/destinations/[slug]`), Danh mục trải nghiệm (`/activities`, `/activities/[slug]`), Tìm kiếm & Bộ lọc đồng bộ URL (`/search`).
   - Hiển thị đầy đủ điều kiện tham gia, độ tuổi, mức độ vận động, đơn vị tổ chức đã xác minh, bảo hiểm và chính sách an toàn.
   - *Gate nghiệm thu*: `QG-02` (WCAG 2.2 AA, SEO metadata/sitemap/robots, p95 Read <= 300ms).
3. **Slice 1.3 — Identity, Authentication & 6-Role RBAC (`FR-25`, `FR-26`, `FR-28`, `FR-41`)**:
   - Đăng ký, đăng nhập, xác minh email, quên/đặt lại mật khẩu, hồ sơ cá nhân (`/login`, `/register`, `/profile`), danh sách yêu thích (`/favorites`).
   - Phân quyền server-side cho 6 vai trò (`Guest`, `Customer`, `Partner`, `Staff`, `Admin`, `Super Admin`), MFA cho Admin, bảo vệ CSRF, rate limiting và `audit_logs`.
   - *Gate nghiệm thu*: `QG-03` (Negative authz tests, session revocation, OWASP ASVS L2 Auth checklist).
4. **Slice 1.4 — Departures, Packages & Atomic Booking Hold Engine (`FR-14`..`FR-20`)**:
   - Quản lý lịch khởi hành (`tour_departures`), gói dịch vụ (`tour_packages`), kiểm tra điều kiện tuổi/người giám hộ/cutoff, giữ chỗ nguyên tử có TTL (`inventory_holds`), trang đặt tour (`/checkout`) và lưu snapshot giá VND (`BIGINT`) + chính sách hủy.
   - *Gate nghiệm thu*: `QG-04` (Kiểm thử tranh chấp ghế cuối cùng `TC-02`, `TC-03`, `TC-08`, `TC-13`, `TC-15`, `TC-16`).
5. **Slice 1.5 — Customer Bookings, Admin Dashboard & Core CMS (`FR-27`, `FR-32`..`FR-36`, `FR-39`)**:
   - Quản lý đơn đặt tour của khách (`/my-bookings`, `/my-bookings/[id]`), trang kết quả (`/booking-confirmation`).
   - Khu vực quản trị (`/admin`): Dashboard thống kê thực, CRUD Tour/Lịch khởi hành/Điểm đến/Đơn hàng/Khách hàng và CMS quản lý Banner, Blog (`/blog`, `/blog/[slug]`), Giới thiệu (`/about`), Liên hệ (`/contact`), FAQ (`/faq`), Chính sách (`/policies`).
   - *Gate nghiệm thu*: `QG-05` (Kiểm thử phân quyền `/admin` `TC-12`, chống XSS trong rich text CMS, ghi nhật ký kiểm toán).

### Giai đoạn 2: Production Readiness — Thanh toán, Hoàn tiền, Vận hành & Chịu tải (4 Vertical Slices)

6. **Slice 2.1 — Sandbox Payment Gateway, Webhook Security & Reconciliation (`FR-21`, `FR-22`, `FR-24`)**:
   - Trang thanh toán (`/payment`), tích hợp cổng thanh toán QR/Online qua Sandbox, xác minh chữ ký webhook trên raw body, chống xử lý trùng lặp (`TC-06`), kiểm tra khớp số tiền (`TC-07`), xử lý thanh toán muộn sau khi hết hạn hold (`EXCEPTION_RECONCILE`) và đối soát tự động.
7. **Slice 2.2 — Cancellation, Refunds, Vouchers & Durable Outbox Notifications (`FR-23`, `FR-30`, `FR-38`, `FR-40`)**:
   - Yêu cầu hủy tour và tính tiền hoàn theo snapshot chính sách (`TC-09`), quy trình nhân viên duyệt hoàn tiền một phần/toàn bộ không vượt số tiền đã thu (`TC-10`), quản lý mã giảm giá (`TC-04`), xuất báo cáo CSV/Excel theo quyền và gửi thông báo/email qua bảng `outbox_events`.
8. **Slice 2.3 — Verified Reviews, Interactive Map & Customer Support (`FR-12`, `FR-29`, `FR-31`)**:
   - Đánh giá 1–5 sao chỉ dành cho khách đã hoàn thành tour, kiểm duyệt review, bản đồ tương tác Leaflet/OpenStreetMap chỉ hiển thị điểm đã xác minh an toàn, và hệ thống quản lý ticket hỗ trợ khách hàng.
9. **Slice 2.4 — CI/CD, Observability, Backup/DR Drill & Staging Load Test (`NFR-01`..`NFR-08`, Section 17 & 18)**:
   - Thiết lập GitHub Actions CI/CD gate, structured logging (`correlation_id`), RED metrics & cảnh báo SLO, diễn tập sao lưu/khôi phục (`RPO <= 15m`, `RTO <= 60m`) và chạy benchmark k6 `1.000 CCU` / `2.000 Spike` trên môi trường staging được cấp phép.

### Giai đoạn 3: Partner Marketplace (`FR-37`, `FR-42`)
10. **Slice 3.1 — Partner Portal (`/partner`) & Multi-Tenant Isolation**: Đăng ký đối tác, thẩm định hồ sơ pháp lý & an toàn, đối tác đăng tour chờ duyệt, quản lý lịch/sức chứa/đơn hàng trong phạm vi tenant (`TC-11`).
11. **Slice 3.2 — Commission & Settlement Workflow**: Tính hoa hồng, đối soát kỳ thanh toán (`partner_settlements`) và báo cáo doanh thu đối tác.

### Giai đoạn 4: Travel Ecosystem (Định hướng mở rộng có Feature Flag)
12. **Slice 4.1 — Ecosystem Adapters**: Cổng kết nối đặt phương tiện, lưu trú, combo du lịch và gợi ý cá nhân hóa (chỉ bật khi có nguồn cung và yêu cầu kinh doanh chính thức).
