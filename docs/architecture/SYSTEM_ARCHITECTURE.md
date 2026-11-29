# ĐẶC TẢ KIẾN TRÚC HỆ THỐNG VÀ STACK CÔNG NGHỆ (SYSTEM ARCHITECTURE SPECIFICATION) — HEALING TOURISM

> **Mã tài liệu**: `ARCH-HT-0201` | **Phiên bản**: `1.0.0` | **Ngày lập**: `2026-11-29`  
> **Task ID**: `TASK-0201` (Phase 02 — Gate `PG-02`) | **Tác giả**: `backend-engineer` (`system-database-architect`)  
> **Tham chiếu**: `SRS.docx` (Mục 14, 16, 17), [`BUSINESS_AND_SYSTEM_ANALYSIS.md`](../specs/BUSINESS_AND_SYSTEM_ANALYSIS.md), [`REPOSITORY_AUDIT_AND_ROADMAP.md`](./REPOSITORY_AUDIT_AND_ROADMAP.md), `.agents/rules/02-architecture-code.md`, `03-security-privacy.md`, `04-booking-payments.md`, `06-performance-scale.md`, `08-devops-reliability.md`

---

## MỤC LỤC
1. [Tổng quan Kiến trúc 5 Lớp & Stack Công nghệ Full-Stack](#1-tổng-quan-kiến-trúc-5-lớp--stack-công-nghệ-full-stack)
2. [Ranh giới 8 Domain Modules trong Modular Monolith & Giao tiếp Liên Module](#2-ranh-giới-8-domain-modules-trong-modular-monolith--giao-tiếp-liên-module)
3. [Đặc tả 3 Máy Trạng thái Độc lập (`Booking`, `Payment`, `Refund`)](#3-đặc-tả-3-máy-trạng-thái-độc-lập-booking-payment-refund)
4. [Thiết kế Luồng Giao dịch Trọng yếu (Sequence Diagrams)](#4-thiết-kế-luồng-giao-dịch-trọng-yếu-sequence-diagrams)
5. [Mô hình Công suất & Khả năng Chịu tải (`1.000 CCU` / `2.000 CCU Spike`)](#5-mô-hình-công-suất--khả-năng-chịu-tải-1000-ccu--2000-ccu-spike)
6. [Kiến trúc Bảo mật theo Chuẩn OWASP ASVS Level 2](#6-kiến-trúc-bảo-mật-theo-chuẩn-owasp-asvs-level-2)
7. [Quan sát Hệ thống (Observability), Độ Tin cậy (SLO) & Phục hồi Thảm họa (`RPO/RTO`)](#7-quan-sát-hệ-thống-observability-độ-tin-cậy-slo--phục-hồi-thảm-họa-rporto)

---

## 1. Tổng quan Kiến trúc 5 Lớp & Stack Công nghệ Full-Stack

### 1.1. Sơ đồ Kiến trúc 5 Lớp & Ranh giới Tin cậy (5-Layer Modular Monolith Architecture)

Hệ thống **Healing Tourism** được thiết kế theo mô hình **Modular Monolith** (Stateless Application Replicas + Transactional PostgreSQL 16) phân tách chặt chẽ thành **5 lớp (Layers)** và **4 ranh giới tin cậy (Trust Boundaries `TB-01`..`TB-04`)**:

```mermaid
flowchart TD
    subgraph TB01["TB-01: Public Internet & Client Devices"]
        Browser["User Browser (Desktop / Mobile 360px-1440px)"]
        PayProvider["Payment Provider Webhook Server (PayOS / VNPay / MoMo Sandbox)"]
    end

    subgraph TB02["TB-02: Edge & Presentation Layer (Layer 1)"]
        CDN["Edge CDN & ISR Public Cache\n(Public Catalog & Static AVIF/WebP Only)"]
        NextPages["ReactJS + Vite + React Router (26 Independent Routes PAGE-01..PAGE-26)\nSSR / ISR Server Components + Minimal Client Islands"]
    end

    subgraph TB03["TB-03: Application & Security Boundary Layer (Layer 2)"]
        SecHeaders["Correlation ID + Security Headers (CSP, HSTS, CORS) + Rate Limiter (5 Tiers)"]
        AuthMiddleware["Authn Session Guard + Admin MFA Verifier + CSRF Protection"]
        AuthzGuard["Deny-by-Default RBAC + Ownership + Multi-Tenant Partner Isolation"]
        BoundaryVal["Zod Runtime Schema Validation + Idempotency-Key Interceptor + RFC 7807 Error Handler"]
    end

    subgraph Layer3_4["Use-Case Layer (Layer 3) & Domain Layer (Layer 4) — 8 Domain Modules"]
        M_Catalog["1. catalog\n(Tours, Destinations,\nActivities, Safety)"]
        M_Identity["2. identity\n(Auth, RBAC, MFA,\nProfiles, Audit Logs)"]
        M_Inventory["3. inventory\n(Departures, Capacity Pools,\nAtomic Holds, Expiry)"]
        M_Booking["4. booking\n(Order Lifecycle, Eligibility,\nVND Snapshots, Coupons)"]
        M_Payment["5. payment\n(Payment Intents, HMAC Webhook,\nRefunds, Reconciliation)"]
        M_Content["6. content\n(CMS Banners, Blog, FAQ,\nVerified Reviews, Favorites)"]
        M_Support["7. support\n(Support Tickets,\nTransactional Outbox)"]
        M_Partner["8. partner\n(Partner Onboarding, Legal Verify,\nTenant Ops, Settlements)"]
    end

    subgraph TB04["TB-04: Persistence & External Adapter Layer (Layer 5)"]
        PgBouncer["PgBouncer Connection Pooler (Transaction Mode, Bounded Pool Budget)"]
        Postgres[("PostgreSQL 16 Primary (ACID)\n28 Normalized Tables + Row Locks + Append-Only Audit")]
        Replica[("PostgreSQL Read Replica / Backup WAL\n(RPO <= 15m, RTO <= 60m)")]
        Adapters["Resilient External Adapters\n(Timeout + Retry w/ Jitter + Circuit Breaker + Feature Flags)"]
    end

    Browser --> CDN --> NextPages --> SecHeaders
    Browser --> SecHeaders
    PayProvider -->|"Signed HMAC Raw Body"| SecHeaders
    SecHeaders --> AuthMiddleware --> AuthzGuard --> BoundaryVal --> Layer3_4
    Layer3_4 --> PgBouncer --> Postgres
    Postgres -.->|"Streaming WAL / PITR"| Replica
    M_Payment --> Adapters
    M_Support --> Adapters
    M_Catalog --> Adapters
```

### 1.2. Đặc tả Trách nhiệm của 5 Lớp Kiến trúc (`NFR-05`, `NFR-06`)

| Lớp (Layer) | Thư mục Mã nguồn Dự kiến | Trách nhiệm Cốt lõi & Ràng buộc Kỹ thuật |
| :--- | :--- | :--- |
| **Layer 1: Presentation & Routing Layer** | `src/app/(public\|customer\|partner\|admin)/**`, `src/components/**`, `src/styles/**` | - Phục vụ 26 trang độc lập (`PAGE-01`..`PAGE-26`) theo kiến trúc đa trang (SSR/ISR cho SEO công khai, dynamic rendering cho trang cá nhân/quản trị).<br/>- **Không chứa logic tính giá, kiểm tra tồn chỗ hay phân quyền bảo mật thực sự**; mọi trạng thái hiển thị tồn chỗ trên UI chỉ mang tính tham khảo cho đến khi thực thi transaction tại Layer 3–5.<br/>- Bảo toàn 100% các file prototype gốc (`index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**`). |
| **Layer 2: Application & Security Boundary Layer** | `src/app/api/v1/**`, `src/server/http/**`, `src/server/middleware/**` | - Gắn `X-Correlation-Id` cho mọi request.<br/>- Thực thi Rate Limiting theo 5 phân tầng, kiểm tra CSRF/CORS, xác thực phiên (`Session`/`MFA`) và kiểm tra quyền **Deny-by-Default (`Role + Ownership + Tenant`)**.<br/>- Kiểm tra kiểu dữ liệu tại biên bằng **Zod**; kiểm tra `Idempotency-Key` + `request_fingerprint`; chuẩn hóa mọi lỗi đầu ra theo **RFC 7807 Problem Details** (tuyệt đối không lộ stack trace hay lỗi SQL thô). |
| **Layer 3: Use-Case / Application Service Layer** | `src/modules/<module>/application/**` | - Điều phối luồng nghiệp vụ đầu-cuối (ví dụ: `CreateBookingHoldUseCase`, `ProcessPaymentWebhookUseCase`, `ApproveRefundUseCase`).<br/>- Quản lý ranh giới giao dịch cơ sở dữ liệu (`Database Transaction Boundary`), đảm bảo việc cập nhật trạng thái nghiệp vụ, ghi `audit_logs` và ghi `outbox_events` diễn ra nguyên tử trong cùng 1 transaction ngắn (`< 15ms`), **không bao giờ gọi mạng ra bên ngoài bên trong DB transaction**. |
| **Layer 4: Domain Layer** | `src/modules/<module>/domain/**` | - Chứa Domain Entities, Value Objects (`VndAmount`, `DateRange`, `GuestEligibility`), các bộ kiểm tra bất biến (`INV-01`..`INV-08`) và 3 máy trạng thái độc lập (`BookingStateMachine`, `PaymentStateMachine`, `RefundStateMachine`).<br/>- Thuần túy TypeScript (`strict: true`), không phụ thuộc vào HTTP, ReactJS (Vite + React Router) & Django 5.2 LTS hay ORM. |
| **Layer 5: Persistence & Infrastructure Adapter Layer** | `src/modules/<module>/infrastructure/**`, `src/server/db/**`, `src/server/adapters/**` | - Thực thi truy vấn PostgreSQL thông qua Django ORM (Django 5.2 LTS + Psycopg 3) kết hợp Parameterized Raw SQL (`TourDeparture.objects.select_for_update()`) cho các câu lệnh khóa dòng (`SELECT ... FOR UPDATE`) và cập nhật tồn chỗ nguyên tử.<br/>- Bao bọc toàn bộ dịch vụ bên ngoài (Cổng thanh toán Sandbox, Email Sink/Provider, Object Storage, Map Tile) đằng sau các **Adapter Interfaces** có timeout cứng, retry có giới hạn và feature flag. |

### 1.3. Stack Công nghệ Chuẩn Hóa (`ADR-002`)
- **Ngôn ngữ & Runtime**: TypeScript `5.x` (`"strict": true`, `"noUncheckedIndexedAccess": true`) trên Node.js LTS (`20.x+`).
- **Web Framework**: ReactJS (Vite + React Router v7) + React 19 + Tailwind CSS (biên dịch hoàn toàn tại build-time, loại bỏ `cdn.tailwindcss.com` lúc runtime để tuân thủ CSP và tối ưu CWV).
- **Cơ sở dữ liệu & ORM**: **PostgreSQL 16** (nguồn sự thật duy nhất cho tồn chỗ, giá VND, đơn hàng và sổ cái) + **Django ORM (Django 5.2 LTS + Psycopg 3)** + **PgBouncer** (Transaction Pooling).
- **Validation & Security**: **Zod** (runtime validation), **Argon2id** (password hashing), **TOTP RFC 6238** (Admin MFA), **DOMPurify / isomorphic-dompurify** (HTML sanitization với allowlist cho CMS).
- **Testing & Quality Gate**: Vitest (Unit & DB Integration Tests), Playwright (E2E, WCAG 2.2 AA Axe checks & Responsive tests), k6 (Staging Load & Concurrency Testing).

---

## 2. Ranh giới 8 Domain Modules trong Modular Monolith & Giao tiếp Liên Module

### 2.1. Bảng Phân định Trách nhiệm & Quyền Ghi Độc Quyền (`Single-Writer Table Ownership`)

Để ngăn chặn sự phụ thuộc chằng chịt (spaghetti coupling), mỗi bảng trong PostgreSQL chỉ thuộc quyền **ghi (`INSERT/UPDATE/DELETE`)** của duy nhất **1 Domain Module sở hữu**:

| STT | Domain Module | Bảng DB Sở hữu Độc quyền (Write Owner) | Public Facade / Use-Case Interfaces Cung cấp cho Module Khác | Module Phụ thuộc (Allowed Outbound Dependencies) |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **`catalog`** | `destinations`, `activities`, `tours`, `tour_activities`, `tour_images`, `tour_itineraries`, `tour_packages`, `safety_requirements` | `ICatalogQueryFacade`:<br/>- `getPublishedTourForBooking(tourId, packageId)`<br/>- `validateGuestEligibility(tourId, guests)`<br/>- `invalidateCatalogCache(tourSlug)` | `partner` (kiểm tra trạng thái `partner.verification_status`), `identity` (`audit_logs`) |
| **2** | **`identity`** | `users`, `profiles`, `sessions`, `roles`, `permissions`, `role_permissions`, `user_roles`, `audit_logs` | `IIdentityFacade`:<br/>- `authenticateSession(token)`<br/>- `authorizeAction(actor, permission, resourceContext)`<br/>- `recordAuditLog(tx, auditEntry)`<br/>- `requestAccountErasure(userId)` | Không phụ thuộc vào module nghiệp vụ nào (Core Foundation). |
| **3** | **`inventory`** | `tour_departures`, `inventory_holds` | `IInventoryFacade`:<br/>- `acquireAtomicSeatHold(tx, departureId, seatCount, ttlMinutes)`<br/>- `convertHoldToConfirmed(tx, holdId)`<br/>- `releaseActiveHold(tx, holdId, reason)`<br/>- `releaseConfirmedSeatsOnCancel(tx, departureId, seatCount)`<br/>- `expireOverdueHoldsBatch(limit)` | `catalog` (đọc cấu hình tour), `identity` (`audit_logs`). |
| **4** | **`booking`** | `bookings`, `booking_guests`, `booking_status_history`, `idempotency_records`, `coupons`, `coupon_usages` | `IBookingFacade`:<br/>- `quoteBookingVnd(input)`<br/>- `createBookingWithAtomicHold(input, idempotencyKey)`<br/>- `confirmBookingFromPayment(tx, bookingId, paymentSummary)`<br/>- `markBookingExceptionReconcile(tx, bookingId, reason)`<br/>- `requestCancellation(bookingId, actor, reason)`<br/>- `hasCompletedBookingForTour(userId, tourId)` | `catalog`, `inventory`, `support` (ghi `outbox_events`), `identity` (`audit_logs`). |
| **5** | **`payment`** | `payments`, `transactions`, `refunds` | `IPaymentFacade`:<br/>- `createPaymentIntent(bookingId, actor, idempotencyKey)`<br/>- `handleProviderWebhook(provider, rawBody, headers)`<br/>- `createRefundRequest(tx, bookingId, quotedRefundVnd, reason)`<br/>- `approveAndProcessRefund(refundId, staffActor, approvedAmountVnd)` | `booking`, `inventory`, `support` (`outbox_events`), `identity` (`audit_logs`). |
| **6** | **`content`** | `posts`, `banners`, `faqs`, `policies`, `reviews`, `favorites` | `IContentFacade`:<br/>- `getHomeDiscoveryFeed()`<br/>- `createVerifiedReview(userId, bookingId, payload)`<br/>- `toggleFavorite(userId, tourId)` | `booking` (kiểm tra `hasCompletedBookingForTour`), `catalog`, `identity`. |
| **7** | **`support`** | `support_tickets`, `ticket_messages`, `notifications`, `outbox_events` | `ISupportOutboxFacade`:<br/>- `enqueueOutboxEvent(tx, eventType, deduplicationKey, payload)`<br/>- `processPendingOutboxBatch(batchSize)`<br/>- `createSupportTicket(payload)` | `identity` (`audit_logs`), External Email Adapter. |
| **8** | **`partner`** | `partners`, `partner_documents`, `partner_settlements` | `IPartnerFacade`:<br/>- `isPartnerVerified(partnerId)`<br/>- `assertTenantOwnership(actorPartnerId, resourcePartnerId)`<br/>- `calculatePeriodSettlement(partnerId, periodStart, periodEnd)` | `identity` (`audit_logs`), `booking` & `payment` (đọc dữ liệu đối soát qua Read Facade). |

### 2.2. Quy tắc Giao tiếp Liên Module (Inter-Module Communication Rules)
1. **Cấm truy cập xuyên tầng lưu trữ**: Module A không bao giờ được import Django ORM model hoặc viết câu lệnh `UPDATE`/`INSERT` trực tiếp lên bảng thuộc quyền sở hữu của Module B.
2. **Giao tiếp đồng bộ trong cùng Transaction (`In-Process Transactional Call`)**: Khi một Use-Case cần đảm bảo tính nguyên tử ACID giữa hai module (ví dụ: `booking` gọi `inventory.acquireAtomicSeatHold(tx, ...)` và `support.enqueueOutboxEvent(tx, ...)`), đối tượng `TransactionContext (tx)` được truyền qua Public Facade của module đích.
3. **Giao tiếp bất đồng bộ cho Tác vụ Ngoại vi (`Transactional Outbox Pattern`)**: Mọi tác vụ gửi email, gửi thông báo đẩy hoặc đồng bộ báo cáo đều được ghi vào bảng `outbox_events` trong cùng DB transaction với thay đổi nghiệp vụ, sau đó được `OutboxWorker` xử lý tách biệt ngoài luồng request của người dùng.

---

## 3. Đặc tả 3 Máy Trạng thái Độc lập (`Booking`, `Payment`, `Refund`)

Theo Rule `04-booking-payments.md` và `SRS.docx` (Mục 7, 8, 9), trạng thái của **Đơn đặt tour (`Booking`)**, **Giao dịch Thanh toán (`Payment`)** và **Yêu cầu Hoàn tiền (`Refund`)** được quản lý bởi 3 máy trạng thái tách biệt.

### 3.1. Máy Trạng thái Đơn đặt tour (`Booking State Machine`)

```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: Khách tạo đơn & giữ chỗ thành công (Hold ACTIVE, TTL 15m)
    PENDING_PAYMENT --> CONFIRMED: Webhook thanh toán SUCCEEDED khớp VND & Hold còn ACTIVE
    PENDING_PAYMENT --> PENDING_CONFIRMATION: Khách chọn chuyển khoản thủ công / chờ Staff xác minh trong TTL
    PENDING_CONFIRMATION --> CONFIRMED: Staff/Webhook xác nhận đã nhận đủ tiền khi Hold còn hợp lệ
    PENDING_PAYMENT --> EXPIRED: Quá hạn TTL 15m chưa thanh toán (Thu hồi active_hold_seats)
    PENDING_PAYMENT --> CANCELLED: Khách chủ động hủy đơn trước khi thanh toán (Thu hồi active_hold_seats)
    PENDING_CONFIRMATION --> EXPIRED: Quá hạn giữ chỗ chưa nhận được tiền
    EXPIRED --> EXCEPTION_RECONCILE: Webhook thanh toán SUCCEEDED đến muộn sau khi Hold đã EXPIRED (TC-08)
    PENDING_PAYMENT --> EXCEPTION_RECONCILE: Webhook SUCCEEDED nhưng lệch số tiền / tiền tệ (TC-07)
    EXCEPTION_RECONCILE --> CONFIRMED: Staff đối soát & cấp chỗ thủ công (Chỉ khi lịch còn chỗ trống!)
    EXCEPTION_RECONCILE --> CANCELLED: Staff đối soát & chuyển sang hoàn tiền 100% cho khách
    CONFIRMED --> IN_PROGRESS: Đến ngày khởi hành (start_date) & đoàn xuất phát
    IN_PROGRESS --> COMPLETED: Kết thúc chuyến đi (end_date) -> Mở quyền gửi Review xác thực
    CONFIRMED --> CANCELLED: Khách yêu cầu hủy hoặc Admin hủy do thời tiết/an toàn (TC-09, TC-14)
```

| Từ Trạng thái (`From`) | Sang Trạng thái (`To`) | Sự kiện Kích hoạt (`Trigger`) | Actor Được phép | Điều kiện Ràng buộc (Guards) & Tác vụ Tồn chỗ / Sổ cái |
| :--- | :--- | :--- | :--- | :--- |
| `(Initial)` | `PENDING_PAYMENT` | Tạo giữ chỗ & đặt tour | `CUSTOMER` | Đủ điều kiện tuổi/giám hộ (`INV-08`), `cutoff_at > NOW()`, cộng `active_hold_seats += N`, đóng băng `price_snapshot_jsonb` & `policy_snapshot_jsonb`. |
| `PENDING_PAYMENT` | `CONFIRMED` | Webhook `SUCCEEDED` | `SYSTEM (Webhook)` | Chữ ký HMAC hợp lệ, `hold.status == 'ACTIVE'`, `paid_amount_vnd == due_amount_vnd`; chuyển `active_hold_seats -= N` và `confirmed_seats += N`. |
| `PENDING_PAYMENT` | `EXPIRED` | Quá thời hạn `hold.expires_at` | `SYSTEM (ExpiryWorker)` | `hold.status == 'ACTIVE' AND hold.expires_at <= NOW()`; chuyển `hold.status = 'EXPIRED'`, giảm `active_hold_seats -= N` đúng 1 lần. |
| `PENDING_PAYMENT` | `CANCELLED` | Khách hủy khi chưa thanh toán | `CUSTOMER` (Owner) | Chưa có giao dịch `SUCCEEDED`; chuyển `hold.status = 'RELEASED'`, giảm `active_hold_seats -= N`. |
| `EXPIRED` / `PENDING_PAYMENT` | `EXCEPTION_RECONCILE` | Webhook muộn (`TC-08`) hoặc lệch tiền (`TC-07`) | `SYSTEM (Webhook)` | Ghi nhận số tiền đã thu vào `transactions`, **không tăng `confirmed_seats`**, phát cảnh báo khẩn cho `STAFF`/`ADMIN`. |
| `EXCEPTION_RECONCILE` | `CONFIRMED` | Nhân viên cấp chỗ sau đối soát | `STAFF`, `ADMIN` | Phải thu đủ tiền VND và câu lệnh `UPDATE tour_departures SET confirmed_seats = confirmed_seats + N WHERE confirmed_seats + active_hold_seats + N <= max_capacity` thành công. |
| `EXCEPTION_RECONCILE` | `CANCELLED` | Nhân viên hủy đơn ngoại lệ để hoàn tiền | `STAFF`, `ADMIN` | Không đụng vào `confirmed_seats` (vì chưa từng cấp chỗ); tự động khởi tạo `refunds` (`100%` số tiền đã thu). |
| `CONFIRMED` | `CANCELLED` | Khách hủy (`TC-09`) hoặc hủy do thời tiết (`TC-14`) | `CUSTOMER`, `STAFF`, `ADMIN` | Giảm `confirmed_seats -= N` đúng 1 lần; tính tiền hoàn theo `policy_snapshot_jsonb` (hoặc `100%` nếu hủy do thời tiết) và tạo bản ghi `refunds`. |
| `CONFIRMED` | `IN_PROGRESS` | Đoàn bắt đầu khởi hành | `SYSTEM` / `ADMIN` | `CURRENT_DATE >= departure.start_date`. |
| `IN_PROGRESS` | `COMPLETED` | Đoàn kết thúc hành trình an toàn | `SYSTEM` / `ADMIN` | `CURRENT_DATE >= departure.end_date`; mở khóa quyền gửi đánh giá xác thực (`FR-29`) và đưa vào kỳ đối soát đối tác (`partner_settlements`). |

### 3.2. Máy Trạng thái Thanh toán (`Payment State Machine`)

```mermaid
stateDiagram-v2
    [*] --> INITIATED: Tạo Payment Intent (QR / Hosted Checkout)
    INITIATED --> AUTHORIZED: Cổng thanh toán xác nhận ủy quyền (nếu áp dụng)
    INITIATED --> SUCCEEDED: Webhook xác nhận thu tiền VND thành công & khớp đơn
    AUTHORIZED --> SUCCEEDED: Capture thành công qua Webhook
    INITIATED --> SUCCEEDED_RECONCILE_REQUIRED: Webhook thu tiền thành công nhưng Hold đã EXPIRED hoặc lệch số tiền
    INITIATED --> FAILED: Cổng thanh toán báo lỗi / Khách hủy phiên thanh toán (TC-05)
    INITIATED --> EXPIRED: Phiên thanh toán hết hạn theo TTL của giữ chỗ
```

- **Quy tắc cốt lõi**: Một đơn hàng (`Booking`) có thể có nhiều bản ghi `Payment` (ví dụ: lần 1 `FAILED`, khách bấm thử lại tạo `Payment` lần 2 `SUCCEEDED`, hoặc lần 1 thanh toán cọc `SUCCEEDED` và lần 2 thanh toán phần còn lại `SUCCEEDED`). Tổng số tiền thực thu của đơn hàng luôn bằng tổng các `transactions` loại `CHARGE` có trạng thái `SUCCEEDED` hoặc `SUCCEEDED_RECONCILE_REQUIRED`.

### 3.3. Máy Trạng thái Hoàn tiền (`Refund State Machine`)

```mermaid
stateDiagram-v2
    [*] --> REQUESTED: Hệ thống tạo yêu cầu hoàn tiền khi hủy đơn hoặc từ EXCEPTION_RECONCILE
    REQUESTED --> UNDER_REVIEW: Staff/Admin mở hồ sơ thẩm định hoàn tiền
    REQUESTED --> APPROVED: Staff/Admin phê duyệt (Kiểm tra SUM(approved_refunds) <= paid_amount_vnd)
    UNDER_REVIEW --> APPROVED: Staff/Admin phê duyệt số tiền hoàn VND hợp lệ
    UNDER_REVIEW --> REJECTED: Từ chối hoàn tiền (Đơn hủy sát giờ có mức hoàn = 0 VND theo snapshot)
    APPROVED --> PROCESSED: Hoàn tiền thành công qua cổng thanh toán / chuyển khoản & lưu provider_refund_ref
    APPROVED --> FAILED_RETRYABLE: Lỗi kết nối cổng hoàn tiền tạm thời -> Cho phép Admin thực thi lại idempotent
    FAILED_RETRYABLE --> PROCESSED: Thực thi lại thành công
```

---

## 4. Thiết kế Luồng Giao dịch Trọng yếu (Sequence Diagrams)

### 4.1. Luồng (a): Giữ chỗ Nguyên tử & Đặt tour (`Atomic Inventory Hold & Checkout` — `TC-02`, `TC-03`, `TC-13`, `TC-15`, `TC-16`)

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Customer (/checkout)
    participant API as Layer 2: Booking API Boundary
    participant UC as Layer 3: CreateBookingHoldUseCase
    participant DB as Layer 5: PostgreSQL 16 (ACID)

    Customer->>API: POST /api/v1/bookings/holds<br/>Header: Idempotency-Key: <uuid><br/>Body: {departureId, packageId, guests[], couponCode}
    API->>API: Xác thực phiên CUSTOMER, Rate Limit Tier 2, Zod Schema Validation
    API->>API: Tính request_fingerprint = SHA256(canonical_body)
    API->>UC: execute(actor, payload, idempotencyKey, fingerprint)

    UC->>DB: BEGIN TRANSACTION (Isolation: READ COMMITTED + Row Lock)
    UC->>DB: INSERT INTO idempotency_records (user_id, key, fingerprint, status='IN_PROGRESS')<br/>ON CONFLICT (user_id, key) DO NOTHING
    alt Đã tồn tại Idempotency-Key
        UC->>DB: SELECT existing record
        alt Khác request_fingerprint
            UC->>DB: ROLLBACK
            UC-->>API: 422 IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_PAYLOAD
        else Cùng request_fingerprint (Double submit / Network retry - TC-13)
            UC->>DB: COMMIT
            UC-->>API: 200/201 Replay saved response (Không trừ chỗ lần 2)
        end
    else Request mới hợp lệ
        UC->>DB: SELECT tour, safety_requirements, tour_package, tour_departure
        UC->>UC: Kiểm tra tour.status == 'PUBLISHED' & partner == 'VERIFIED'<br/>Kiểm tra độ tuổi từng khách & người giám hộ (INV-08 / TC-15)<br/>Kiểm tra NOW() < departure.booking_cutoff_at
        alt Không đủ điều kiện độ tuổi / thiếu giám hộ / quá giờ cutoff
            UC->>DB: ROLLBACK
            UC-->>API: 422 INELIGIBLE_GUEST_AGE / GUARDIAN_CONSENT_REQUIRED / CUTOFF_PASSED
        else Đủ điều kiện tham gia
            UC->>DB: UPDATE tour_departures<br/>SET active_hold_seats = active_hold_seats + $seatCount, updated_at = NOW()<br/>WHERE id = $departureId AND status = 'OPEN'<br/>AND (confirmed_seats + active_hold_seats + $seatCount) <= max_capacity<br/>RETURNING id, confirmed_seats, active_hold_seats, max_capacity
            alt 0 rows returned (Hết chỗ hoặc thua trong Last-Seat Race - TC-02, TC-03)
                UC->>DB: ROLLBACK
                UC-->>API: 409 Conflict (DEPARTURE_SOLD_OUT)
            else 1 row returned (Giữ chỗ nguyên tử thành công)
                UC->>UC: Tính giá VND (BIGINT) tại server & kiểm tra/khóa Coupon (TC-04)<br/>Đóng băng price_snapshot_jsonb & policy_snapshot_jsonb (INV-04 / TC-16)
                UC->>DB: INSERT INTO inventory_holds (status='ACTIVE', expires_at=NOW()+'15m', seats=$seatCount)
                UC->>DB: INSERT INTO bookings (status='PENDING_PAYMENT', total_amount_vnd, price_snapshot_jsonb, policy_snapshot_jsonb)
                UC->>DB: INSERT INTO booking_guests & booking_status_history & audit_logs
                UC->>DB: UPDATE idempotency_records SET status='COMPLETED', response_jsonb=$res
                UC->>DB: COMMIT (Tổng thời gian giữ lock DB < 15ms)
                UC-->>API: 201 Created {bookingId, bookingCode, holdExpiresAt, totalAmountVnd, snapshot}
            end
        end
    end
    API-->>Customer: Trả về phản hồi JSON + X-Correlation-Id
```

### 4.2. Luồng (b): Xác minh Webhook HMAC & Đối soát Thanh toán Muộn (`HMAC Webhook & Late Payment Reconciliation` — `TC-05`, `TC-06`, `TC-07`, `TC-08`)

```mermaid
sequenceDiagram
    autonumber
    participant PG as Payment Gateway Sandbox
    participant API as Layer 2: Webhook Endpoint
    participant UC as Layer 3: ProcessWebhookUseCase
    participant DB as Layer 5: PostgreSQL 16 (ACID)

    PG->>API: POST /api/v1/webhooks/payment/{provider}<br/>Headers: X-Signature, X-Timestamp, X-Event-Id<br/>Raw Body: {...}
    API->>API: Đọc Raw Bytes, kiểm tra |NOW() - X-Timestamp| <= 300s<br/>Tính HMAC-SHA256(secret, timestamp + "." + rawBody)<br/>So sánh bằng crypto.timingSafeEqual()
    alt Chữ ký không hợp lệ hoặc Timestamp quá hạn
        API-->>PG: 401 Unauthorized (INVALID_WEBHOOK_SIGNATURE)
    else Chữ ký HMAC hợp lệ
        API->>UC: processVerifiedWebhook(provider, eventId, payload)
        UC->>DB: BEGIN TRANSACTION
        UC->>DB: INSERT INTO transactions (provider_name, provider_event_id, amount_vnd, currency, raw_payload)<br/>ON CONFLICT (provider_name, provider_event_id) DO NOTHING
        alt 0 rows inserted (Webhook gửi lặp lại - TC-06)
            UC->>DB: ROLLBACK
            UC-->>API: 200 OK (Idempotent Duplicate Ignored)
        else Sự kiện Webhook mới lần đầu
            UC->>DB: SELECT * FROM tour_departures WHERE id = $depId FOR UPDATE
            UC->>DB: SELECT * FROM inventory_holds WHERE booking_id = $bId FOR UPDATE
            UC->>DB: SELECT * FROM bookings WHERE id = $bId FOR UPDATE
            alt Hold còn ACTIVE và currency == 'VND' và amount_vnd == expected_due_vnd
                UC->>DB: UPDATE inventory_holds SET status = 'CONVERTED', updated_at = NOW()
                UC->>DB: UPDATE tour_departures<br/>SET active_hold_seats = active_hold_seats - $seats,<br/>confirmed_seats = confirmed_seats + $seats
                UC->>DB: UPDATE payments SET status = 'SUCCEEDED', paid_at = NOW()
                UC->>DB: UPDATE bookings SET status = 'CONFIRMED', paid_amount_vnd = paid_amount_vnd + $amount
                UC->>DB: INSERT INTO booking_status_history, audit_logs
                UC->>DB: INSERT INTO outbox_events (type='BOOKING_CONFIRMED', dedup_key='CONFIRM:'||$bId)
                UC->>DB: COMMIT
                UC-->>API: 200 OK (Confirmed)
            else Hold đã EXPIRED (Thanh toán muộn - TC-08) HOẶC Lệch số tiền/tiền tệ (TC-07)
                Note over UC,DB: Tuyệt đối KHÔNG cộng confirmed_seats để bảo toàn INV-03!
                UC->>DB: UPDATE payments SET status = 'SUCCEEDED_RECONCILE_REQUIRED'
                UC->>DB: UPDATE bookings<br/>SET status = 'EXCEPTION_RECONCILE',<br/>paid_amount_vnd = paid_amount_vnd + $amount
                UC->>DB: INSERT INTO booking_status_history (reason='LATE_WEBHOOK_OR_AMOUNT_MISMATCH')
                UC->>DB: INSERT INTO audit_logs (action='BOOKING_EXCEPTION_RECONCILE_TRIGGERED')
                UC->>DB: INSERT INTO outbox_events (type='STAFF_ALERT_EXCEPTION_RECONCILE', dedup_key='RECON:'||$eventId)
                UC->>DB: COMMIT
                UC-->>API: 200 OK (Recorded for Exception Reconciliation)
            end
        end
    end
```

### 4.3. Luồng (c): Hủy Tour & Phê duyệt Hoàn tiền Một phần / Toàn bộ (`Cancellation & Partial/Full Refund` — `TC-09`, `TC-10`, `TC-14`)

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Customer / Admin
    actor Staff as Staff / Admin (/admin)
    participant UC as Layer 3: Cancel & Refund UseCases
    participant DB as Layer 5: PostgreSQL 16 (ACID)
    participant Adapter as Layer 5: Payment Refund Adapter

    Customer->>UC: POST /api/v1/bookings/{id}/cancel (reason)
    UC->>DB: BEGIN TRANSACTION
    UC->>DB: SELECT departure, hold, booking FOR UPDATE (theo thứ tự khóa cố định)
    UC->>UC: Đọc booking.policy_snapshot_jsonb (hoặc cờ CANCELLED_BY_WEATHER_OR_SAFETY - TC-14)<br/>Tính số tiền hoàn dự kiến quoted_refund_vnd theo bậc ngày trước start_date (TC-09)
    alt Đơn từng ở trạng thái CONFIRMED
        UC->>DB: UPDATE tour_departures SET confirmed_seats = confirmed_seats - $seats
    else Đơn đang ở PENDING_PAYMENT (chưa thu tiền)
        UC->>DB: UPDATE tour_departures SET active_hold_seats = active_hold_seats - $seats
        UC->>DB: UPDATE inventory_holds SET status = 'RELEASED'
    end
    UC->>DB: UPDATE bookings SET status = 'CANCELLED', cancelled_at = NOW()
    opt Nếu booking.paid_amount_vnd > 0 và quoted_refund_vnd > 0
        UC->>DB: INSERT INTO refunds (booking_id, status='REQUESTED', requested_amount_vnd=$quoted)
    end
    UC->>DB: INSERT INTO booking_status_history, audit_logs, outbox_events
    UC->>DB: COMMIT

    Staff->>UC: POST /api/v1/admin/refunds/{refundId}/approve (approvedAmountVnd, reason)
    UC->>DB: BEGIN TRANSACTION
    UC->>DB: SELECT booking FROM bookings WHERE id = $bId FOR UPDATE
    UC->>DB: SELECT COALESCE(SUM(approved_amount_vnd), 0) AS total_approved<br/>FROM refunds WHERE booking_id = $bId AND status IN ('APPROVED', 'PROCESSED')
    alt (total_approved + approvedAmountVnd) > booking.paid_amount_vnd (Vi phạm INV-07 / TC-10)
        UC->>DB: ROLLBACK
        UC-->>Staff: 422 Unprocessable Entity (REFUND_EXCEEDS_PAID_AMOUNT)
    else Nằm trong giới hạn paid_amount_vnd
        UC->>DB: UPDATE refunds SET status = 'APPROVED', approved_amount_vnd = $amt, approved_by = $staffId
        UC->>DB: INSERT INTO audit_logs
        UC->>DB: COMMIT
        Note over UC,Adapter: Gọi cổng hoàn tiền bên ngoài DB Transaction để không giữ lock!
        UC->>Adapter: executeProviderRefund(booking.paymentRef, approvedAmountVnd, idempotencyKey)
        Adapter-->>UC: {providerRefundRef, status: 'SUCCESS'}
        UC->>DB: BEGIN TRANSACTION
        UC->>DB: UPDATE refunds SET status = 'PROCESSED', provider_refund_ref = $ref, processed_at = NOW()
        UC->>DB: INSERT INTO transactions (type='REFUND', amount_vnd=$amt) & outbox_events ('REFUND_PROCESSED')
        UC->>DB: COMMIT
        UC-->>Staff: 200 OK (Refund Processed)
    end
```

### 4.4. Luồng (d): Tiến trình Giải phóng Giữ chỗ Hết hạn & Gửi Thông báo Outbox (`Hold Expiry & Transactional Outbox Worker`)

```mermaid
sequenceDiagram
    autonumber
    participant Scheduler as Background Worker / Cron Trigger
    participant DB as PostgreSQL 16 (SKIP LOCKED)
    participant Email as External Email Adapter (Sandbox/Resend)

    rect rgb(240, 248, 245)
        Note over Scheduler,DB: 1. Hold Expiry Worker (Chạy mỗi 30 giây - Idempotent)
        Scheduler->>DB: BEGIN TRANSACTION
        Scheduler->>DB: SELECT id, booking_id, departure_id, seats FROM inventory_holds<br/>WHERE status = 'ACTIVE' AND expires_at <= NOW()<br/>ORDER BY departure_id, id LIMIT 100 FOR UPDATE SKIP LOCKED
        loop Cho mỗi hold quá hạn
            Scheduler->>DB: UPDATE tour_departures SET active_hold_seats = active_hold_seats - $seats WHERE id = $depId
            Scheduler->>DB: UPDATE inventory_holds SET status = 'EXPIRED', updated_at = NOW() WHERE id = $holdId
            Scheduler->>DB: UPDATE bookings SET status = 'EXPIRED' WHERE id = $bId AND status = 'PENDING_PAYMENT'
            Scheduler->>DB: INSERT INTO booking_status_history & outbox_events ('HOLD_EXPIRED')
        end
        Scheduler->>DB: COMMIT
    end

    rect rgb(248, 245, 240)
        Note over Scheduler,Email: 2. Transactional Outbox Worker (Không giữ DB lock khi gọi Email API)
        Scheduler->>DB: UPDATE outbox_events SET status = 'PROCESSING', locked_until = NOW() + '2m'<br/>WHERE id IN (SELECT id FROM outbox_events WHERE status = 'PENDING' AND next_attempt_at <= NOW()<br/>ORDER BY created_at LIMIT 50 FOR UPDATE SKIP LOCKED) RETURNING *
        loop Cho mỗi sự kiện outbox
            Scheduler->>Email: sendTransactionalEmail(deduplication_key, recipient, template, payload)
            alt Gửi thành công
                Scheduler->>DB: UPDATE outbox_events SET status = 'SENT', sent_at = NOW() WHERE id = $id
            else Lỗi tạm thời (Timeout / 5xx) và attempt_count < 5
                Scheduler->>DB: UPDATE outbox_events SET status = 'PENDING', attempt_count = attempt_count + 1,<br/>next_attempt_at = NOW() + ExponentialBackoffWithFullJitter(attempt_count)
            else Quá 5 lần thử thất bại
                Scheduler->>DB: UPDATE outbox_events SET status = 'DEAD_LETTER', last_error = $err
            end
        end
    end
```

---

## 5. Mô hình Công suất & Khả năng Chịu tải (`1.000 CCU` / `2.000 CCU Spike`)

> **Lưu ý tuân thủ Rule `06-performance-scale.md`**: Các thông số dưới đây là **Mục tiêu Thiết kế Công suất (Design Capacity Model)**. Hệ thống chỉ được ghi nhận kết quả chịu tải thực tế sau khi chạy kịch bản benchmark `k6` (`TASK-1001`) trên môi trường Staging được cấp phép.

### 5.1. Quy đổi từ CCU sang Lưu lượng Truy cập (RPS & Workload Mix)
Áp dụng Định luật Little ($L = \lambda \times W$) với thời gian suy nghĩ và đọc trang trung bình của người dùng du lịch (think time $W \approx 10\text{–}14 \text{ giây/yêu cầu}$):
- **Tải chuẩn (`1.000 CCU` hoạt động đồng thời)**: Tổng lưu lượng đạt **$\approx 70\text{–}100 \text{ RPS}$**.
- **Tải đỉnh (`2.000 CCU Spike`)**: Tổng lưu lượng đạt **$\approx 140\text{–}200 \text{ RPS}$**.

| Nhóm Workload | Tỷ trọng Lưu lượng | RPS tại `1.000 CCU` | RPS tại `2.000 CCU Spike` | Mục tiêu Độ trễ `p95` | Chiến lược Phục vụ & Giảm tải DB |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Public Catalog & Search** (`/`, `/explore`, `/tours`, `/destinations`, `/activities`, `/blog`) | **70%** | `~55–70 RPS` | `~100–140 RPS` | **`<= 300ms`** | Edge CDN + ReactJS (Vite + React Router) & Django 5.2 LTS ISR (`stale-while-revalidate = 60s` + On-demand Tag Invalidation); tỷ lệ Cache Hit kỳ vọng `>= 85%`, chỉ `~10–20 RPS` chạm tới PostgreSQL qua Composite Indexes. |
| **2. Tour Detail & Departure Availability** (`/tours/[slug]`, `/departures`) | **20%** | `~15–20 RPS` | `~28–40 RPS` | **`<= 300ms`** | Nội dung tĩnh của tour được cache theo tag `tour:{slug}`; bảng lịch khởi hành truy vấn nhẹ theo index `(tour_id, start_date, status)` trả về trong `< 8ms`. |
| **3. Transactional Booking & Atomic Hold** (`POST /api/v1/bookings/holds`, `/quote`) | **8%** | `~6–8 RPS` | `~12–16 RPS` | **`<= 800ms`** | **Bypass toàn bộ cache**; đi thẳng vào PostgreSQL qua PgBouncer với transaction cực ngắn (`< 15ms` giữ lock), không gọi mạng bên ngoài trong transaction. |
| **4. Payment Intents & Webhooks** (`/payments/intents`, `/webhooks/payment`) | **2%** | `~1.5–2 RPS` | `~3–4 RPS` | **`<= 800ms`** (nội bộ) | Xác minh HMAC tại bộ nhớ ứng dụng (`< 1ms`), ghi DB nguyên tử kèm `outbox_events` (`< 12ms`). Đo tách biệt độ trễ gọi Sandbox Gateway bên ngoài. |

### 5.2. Nguyên tắc Zero Cache-Lock Dependency cho Tồn chỗ (`Rule 04` & `Rule 06`)
1. **Không dùng Redis/Cache Lock làm hàng rào chống Oversell duy nhất**: Mọi hiển thị số chỗ còn lại trên trang danh sách là dữ liệu tham khảo. Tại thời điểm khách bấm *"Giữ chỗ / Đặt tour"*, PostgreSQL là nguồn sự thật duy nhất thực thi ràng buộc `confirmed_seats + active_hold_seats <= max_capacity`.
2. **Phân tách tuyệt đối Cache Công khai và Dữ liệu Nhạy cảm**:
   - **Được phép Cache ở CDN/Edge**: Danh sách tour, chi tiết điểm đến, danh mục trải nghiệm, bài viết blog, FAQ, chính sách công khai (`Cache-Control: public, s-maxage=60, stale-while-revalidate=300`).
   - **Cấm tuyệt đối Cache chung (`Cache-Control: private, no-store, no-cache, must-revalidate`)**: Mọi API và trang liên quan đến `/api/v1/auth/*`, `/api/v1/me/*`, `/api/v1/bookings/*`, `/api/v1/payments/*`, `/api/v1/partner/*`, `/api/v1/admin/*`, `/checkout`, `/payment`, `/my-bookings`, `/profile`.

### 5.3. Ngân sách Kết nối Cơ sở Dữ liệu (`PgBouncer Connection Pool Budget`)
Để chịu tải `2.000 CCU Spike` mà không làm cạn kiệt kết nối của PostgreSQL:
- **Cấu hình PostgreSQL Primary**: Giả định `max_connections = 200` (dành riêng `20` kết nối cho superuser/admin/replication/backup, còn lại `180` kết nối khả dụng).
- **Cấu hình PgBouncer (Transaction Pooling Mode)**:
  - `default_pool_size = 60` kết nối vật lý tới PostgreSQL (chỉ chiếm `30%` `max_connections`, thấp hơn nhiều ngưỡng an toàn `80%`).
  - `max_client_conn = 1000` kết nối logic từ các Stateless App Replicas.
- **Cấu hình Stateless Application Replicas**:
  - Triển khai `2` đến `4` replicas; mỗi replica giới hạn Django ORM connection pool `connection_limit = 20` kết nối tới PgBouncer (`4 replicas x 20 = 80` kết nối, không bao giờ gây bão kết nối).
- **Timeouts & Backpressure Bảo vệ DB**:
  - `statement_timeout = 5000ms` (5 giây)
  - `lock_timeout = 2000ms` (2 giây — tránh xếp hàng chờ lock vô hạn khi một lịch khởi hành quá nóng)
  - `idle_in_transaction_session_timeout = 10000ms` (10 giây)
  - HTTP Request Timeout cho External Payment/Email Adapter: `connect_timeout = 2000ms`, `read_timeout = 5000ms`, kết hợp **Circuit Breaker** (mở mạch nếu tỷ lệ lỗi provider `> 50%` trong cửa sổ 20 request liên tiếp, tự động thử đóng lại sau `30 giây`).

---

## 6. Kiến trúc Bảo mật theo Chuẩn OWASP ASVS Level 2

### 6.1. Xác thực (Authentication), Quản lý Phiên & Bắt buộc MFA (`ASVS V2, V3`)
- **Mật khẩu**: Băm bằng **Argon2id** (`memoryCost = 65536 KB`, `timeCost = 3`, `parallelism = 4`). Kiểm tra chống mật khẩu phổ biến/rò rỉ.
- **Phiên đăng nhập (Session Management)**:
  - Sử dụng Session Token ngẫu nhiên mật mã học (`256-bit` entropy) lưu trong cookie `HttpOnly; Secure; SameSite=Lax; Path=/`, trong DB chỉ lưu bản băm `SHA-256(session_token)`.
  - Thời hạn phiên (TTL): `24 giờ` cho `CUSTOMER`/`PARTNER` (sliding expiry tối đa `7 ngày`), và **`8 giờ` (idle timeout `30 phút`)** cho `STAFF`/`ADMIN`/`SUPER_ADMIN`.
  - Xoay vòng (rotate) session ID ngay sau khi đăng nhập hoặc nâng cấp MFA; thu hồi toàn bộ phiên trong DB ngay khi người dùng đổi mật khẩu, yêu cầu xóa tài khoản hoặc bị Admin khóa.
- **Xác thực Đa yếu tố (MFA — TOTP RFC 6238)**:
  - Bắt buộc đối với `ADMIN` và `SUPER_ADMIN`. Phiên đăng nhập của Admin chưa qua bước xác thực TOTP có cờ `mfa_verified = false` và bị `AuthzGuard` chặn mọi truy cập vào `/admin` và `/api/v1/admin/*` (`TC-12`).

### 6.2. Phân tầng Giới hạn Tốc độ (`5-Tier Rate Limiting & Abuse Protection`)

| Phân tầng (Tier) | Nhóm Endpoint Áp dụng | Ngưỡng Giới hạn (Sliding Window) | Khóa Định danh (Rate Limit Key) | Hành vi Khi Vượt ngưỡng |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Auth & Account Recovery** | `/api/v1/auth/login`, `/register`, `/forgot-password`, `/mfa/verify` | `5 requests / 15 phút` | `IP + Normalized Email` | Trả về `429 Too Many Requests` kèm header `Retry-After`, ghi `audit_logs` (`RATE_LIMIT_AUTH_EXCEEDED`). |
| **Tier 2: Transactional Booking & Payment** | `POST /api/v1/bookings/holds`, `/bookings/quote`, `/payments/intents` | `10 requests / 1 phút` | `Authenticated user_id` (kèm `IP` fallback) | Trả về `429 Too Many Requests` để ngăn bot gom giữ hết chỗ (`Inventory Hoarding / DoS`). |
| **Tier 3: Public Search & Catalog API** | `GET /api/v1/tours`, `/search`, `/destinations`, `/activities` | `120 requests / 1 phút` | `Client IP` | Trả về `429 Too Many Requests` kèm `Retry-After`. |
| **Tier 4: User Mutations & File Uploads** | `POST /api/v1/support/tickets`, `/reviews`, `/uploads` | `5 requests / 10 phút` | `user_id` hoặc `Client IP` | Chặn spam ticket/review và bảo vệ băng thông lưu trữ. |
| **Tier 5: Webhook Ingestion** | `POST /api/v1/webhooks/payment/{provider}` | `300 requests / 1 phút` | `Provider IP Allowlist / Signature` | Kiểm tra chữ ký HMAC trước khi mở transaction DB. |

### 6.3. Bảo mật HTTP Headers, CSP, CSRF & Chống XSS (`ASVS V4, V5, V14`)
- **HTTP Security Headers chuẩn trên mọi phản hồi**:
  - `Content-Security-Policy`: `default-src 'self'; script-src 'self' 'nonce-<random>'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://*.tile.openstreetmap.org; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'; upgrade-insecure-requests;` (Loại bỏ hoàn toàn `cdn.tailwindcss.com` lúc runtime đã phát hiện ở `GAP-05`).
  - `Strict-Transport-Security`: `max-age=63072000; includeSubDomains; preload` (Production HTTPS).
  - `X-Frame-Options`: `DENY`
  - `X-Content-Type-Options`: `nosniff`
  - `Referrer-Policy`: `strict-origin-when-cross-origin`
  - `Permissions-Policy`: `camera=(), microphone=(), geolocation=(self), payment=()`
- **Chống CSRF**: Kiểm tra `Origin` / `Referer` khớp domain được phép kết hợp `SameSite=Lax` cookie và header tùy chỉnh / CSRF Token trên toàn bộ các request thay đổi trạng thái (`POST`, `PATCH`, `PUT`, `DELETE`).
- **Chống XSS**:
  - Loại bỏ việc nối chuỗi HTML trực tiếp bằng `innerHTML` (khắc phục dứt điểm lỗi `BUG-SEC-001` trong `showToast()` của prototype khi đưa vào code ReactJS (Vite + React Router)).
  - Mọi nội dung Rich Text trong CMS (`posts.content_html`, `tours.description_html`) bắt buộc đi qua bộ lọc Sanitizer với allowlist thẻ văn bản thuần túy, cấm hoàn toàn `<script>`, `<iframe>`, `<object>`, `<embed>`, `<svg onload>` và các thuộc tính `on*`.

### 6.4. Bảo vệ Upload Tệp tin & Chống SSRF (`ASVS V10, V12`)
- **Kiểm soát Tải tệp lên (File Upload Security)**:
  - Giới hạn kích thước: `<= 5 MB` cho ảnh đánh giá/avatar, `<= 10 MB` cho hồ sơ pháp lý đối tác (`PDF/JPG/PNG`).
  - Xác minh định dạng thực tế bằng **Magic Bytes (File Signature)** tại server, không tin tưởng `Content-Type` hay đuôi file từ client.
  - Đổi tên file lưu trữ thành `UUIDv4` ngẫu nhiên, không bao giờ dùng tên file gốc của người dùng làm đường dẫn.
  - Phân tách kho lưu trữ: Ảnh danh mục tour công khai đặt ở bucket public qua CDN; hồ sơ pháp lý đối tác và chứng từ hoàn tiền đặt ở **Private Storage**, chỉ truy cập được qua **Pre-signed URL có thời hạn ngắn (`TTL <= 5 phút`)** sau khi đã kiểm tra RBAC & Tenant Isolation.
- **Chống Server-Side Request Forgery (SSRF)**:
  - Không cho phép client truyền URL tùy ý để server tải ảnh hoặc gọi webhook.
  - Mọi kết nối outbound từ server chỉ được gọi tới danh sách domain được cấu hình cứng trong allowlist (`Payment Sandbox Host`, `Email API Host`), chặn hoàn toàn dải IP nội bộ/loopback/metadata (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`).

---

## 7. Quan sát Hệ thống (Observability), Độ Tin cậy (SLO) & Phục hồi Thảm họa (`RPO/RTO`)

### 7.1. Structured Logging, RED Metrics & Cảnh báo Vận hành (`Rule 08-devops-reliability.md`)
- **Structured JSON Logs**: Mọi dòng log xuất ra ở định dạng JSON có trường `timestamp` (UTC), `level`, `correlation_id`, `module`, `event_code`, `duration_ms`, `actor_role`. Áp dụng bộ lọc **Automatic PII/Secret Redaction** để che hoàn toàn `password`, `token`, `cookie`, `authorization`, `email`, `phone_number`, `id_document_number` trước khi ghi log.
- **Chỉ số RED (Rate, Errors, Duration) & Saturation**:
  - Theo dõi tốc độ request, tỷ lệ lỗi `4xx`/`5xx`, phân vị độ trễ `p50`/`p95`/`p99` cho từng nhóm API.
  - Theo dõi độ bão hòa PgBouncer connection pool, số lượng `inventory_holds` đang `ACTIVE`, độ trễ hàng đợi `outbox_events` (`queue_lag_seconds`), và số lượng đơn rơi vào trạng thái `EXCEPTION_RECONCILE`.
- **Ngưỡng Cảnh báo Tự động (Alert Thresholds)**:
  - **P0 (Critical Alert)**: Xuất hiện bất kỳ đơn hàng nào ở trạng thái `EXCEPTION_RECONCILE`; hoặc phát hiện lỗi vi phạm constraint tồn chỗ; hoặc tỷ lệ `5xx > 1%` trong 5 phút liên tiếp; hoặc `outbox_events` có bản ghi chuyển sang `DEAD_LETTER`.
  - **P1 (High Alert)**: Độ trễ `p95 Booking Hold > 800ms` trong 10 phút; hoặc mức sử dụng PgBouncer pool `> 80%`; hoặc tiến trình `HoldExpiryWorker` bị trễ `> 2 phút`.

### 7.2. Mục tiêu SLO, Sao lưu & Diễn tập Khôi phục Thảm họa (`RPO <= 15m`, `RTO <= 60m`)
- **Mục tiêu SLO Đề xuất**: Độ sẵn sàng (Availability) **`99.9% / tháng`** cho luồng khám phá và đặt tour chính; **`0%` sai lệch sổ cái tài chính** (`Zero Financial Discrepancy`).
- **Chiến lược Sao lưu & Khôi phục (Backup & Disaster Recovery)**:
  - **RPO (Recovery Point Objective) `<= 15 phút`**: Sử dụng cơ chế truyền nhật ký giao dịch liên tục (**Continuous WAL Archiving / Point-in-Time Recovery - PITR**) của PostgreSQL kết hợp bản sao lưu toàn phần (Full Encrypted Snapshot) hàng ngày.
  - **RTO (Recovery Time Objective) `<= 60 phút`**: Quy trình khôi phục tự động từ snapshot + replay WAL lên instance PostgreSQL thay thế, tiếp theo là bước chạy script **Kiểm chứng Toàn vẹn Sau Khôi phục (Post-Restore Integrity Verification Script)** kiểm tra:
    1. Không có dòng `tour_departures` nào vi phạm `confirmed_seats + active_hold_seats <= max_capacity`.
    2. Tổng `paid_amount_vnd` trên `bookings` khớp với tổng giao dịch `SUCCEEDED` trong `transactions`.
    3. Đối soát lại các sự kiện webhook phát sinh trong cửa sổ 15 phút với cổng thanh toán trước khi mở lại lưu lượng ghi.
