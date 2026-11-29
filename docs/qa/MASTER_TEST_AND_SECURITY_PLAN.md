# KẾ HOẠCH KIỂM THỬ TỔNG THỂ, KIỂM ĐỊNH BẢO MẬT (OWASP ASVS L2), CHỊU TẢI STAGING & KHÔI PHỤC THẢM HỌA — HEALING TOURISM

> **Mã tài liệu**: `DOC-QA-MASTER-0502` | **Phiên bản**: `1.0.0`  
> **Task ID**: `TASK-0502` | **Owner**: `qa-security-devops`  
> **Branch**: `main` | **Baseline Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`  
> **Tham chiếu chuẩn**: `SRS.docx` (Mục 13–21), `.agents/rules/00..09`, `docs/project/QUALITY_GATES.md`, `docs/project/TRACEABILITY_MATRIX.md`

---

## MỤC LỤC

1. [Phần 1 — Chiến lược Kiểm thử Đa tầng (Testing Pyramid & 14-Layer Quality Strategy)](#phần-1--chiến-lược-kiểm-thử-đa-tầng-testing-pyramid--14-layer-quality-strategy)
2. [Phần 2 — Đặc tả Kịch bản Chi tiết cho 16 Trường hợp Kiểm thử Bắt buộc (`TC-01`..`TC-16` — SRS Section 18) & Kịch bản Mở rộng (`TC-17`..`TC-18`)](#phần-2--đặc-tả-kịch-bản-chi-tiết-cho-16-trường-hợp-kiểm-thử-bắt-buộc-tc-01tc-16--srs-section-18--kịch-bản-mở-rộng-tc-17tc-18)
3. [Phần 3 — Danh mục Kiểm định Bảo mật OWASP ASVS Level 2 & Quyền riêng tư (`PG-09` / `QG-D`)](#phần-3--danh-mục-kiểm-định-bảo-mật-owasp-asvs-level-2--quyền-riêng-tư-pg-09--qg-d)
4. [Phần 4 — Kế hoạch Kiểm thử Chịu tải Staging (`1.000 CCU` Tải chuẩn & `2.000 CCU` Spike — SRS Section 16 & Rule 06)](#phần-4--kế-hoạch-kiểm-thử-chịu-tải-staging-1000-ccu-tải-chuẩn--2000-ccu-spike--srs-section-16--rule-06)
5. [Phần 5 — CI/CD Quality Gate Pipeline, Observability (RED Metrics & SLO Alerts) & Diễn tập Backup/Restore Drill (`RPO <= 15m`, `RTO <= 60m`)](#phần-5--cicd-quality-gate-pipeline-observability-red-metrics--slo-alerts--diễn-tập-backuprestore-drill-rpo--15m-rto--60m)

---

## PHẦN 1 — CHIẾN LƯỢC KIỂM THỬ ĐA TẦNG (TESTING PYRAMID & 14-LAYER QUALITY STRATEGY)

### 1.1. Kiến Trúc Tháp Kiểm Thử (Testing Pyramid) & Nguyên Tắc Bất Biến

Theo `.agents/rules/07-testing-release.md` và skill `test-strategy`, hệ thống **Healing Tourism** áp dụng mô hình kiểm thử đa tầng chặt chẽ nhằm bảo vệ **9 bất biến hệ thống (`INV-01`..`INV-09`)**, **42 yêu cầu chức năng (`FR-01`..`FR-42`)**, **8 yêu cầu phi chức năng (`NFR-01`..`NFR-08`)** và **26 trang độc lập (`PAGE-01`..`PAGE-26`)**:

```mermaid
flowchart TD
    subgraph L5["Tầng 5: Staging Capacity, DR Drill & Security Audit (PG-09, PG-10, PG-11 / QG-D, QG-F)"]
        K6["k6 Load Test (1.000 CCU / 2.000 Spike / Last-Seat Race)"]
        ASVS["OWASP ASVS L2 Negative Security & Tenant Isolation Suite"]
        DR["Backup & Restore Drill (RPO <= 15m, RTO <= 60m)"]
    end
    subgraph L4["Tầng 4: End-to-End, Accessibility & Visual Responsive (PG-08 / QG-C, QG-E)"]
        E2E["Playwright E2E (26 Pages + Critical Booking Path + Network Resilience)"]
        A11Y["axe-core WCAG 2.2 AA & 5 Viewports (360px, 390px, 768px, 1024px, 1440px)"]
    end
    subgraph L3["Tầng 3: API Contract & Boundary Validation (PG-05, PG-07 / QG-A, QG-C)"]
        API["REST /api/v1/* Contract Tests + Zod Schema + RFC 7807 Problem Details"]
    end
    subgraph L2["Tầng 2: Real PostgreSQL Integration & Concurrency (PG-07, PG-08 / QG-C)"]
        DB["PostgreSQL 16 (Testcontainers): ACID Locks, Constraints, Outbox, Webhooks, Refunds"]
    end
    subgraph L1["Tầng 1: Domain Unit Tests & Static Gates (PG-06, PG-07 / QG-B, QG-C)"]
        UNIT["Vitest Domain Invariants: VND BIGINT Pricing, State Machines, Eligibility, Cutoff"]
        STATIC["TypeScript strict, ESLint, Secret Scan, Golden Prototype Guard (INV-09)"]
    end

    L1 --> L2 --> L3 --> L4 --> L5
```

**5 Nguyên tắc kỷ luật kiểm thử bắt buộc**:
1. **Không dùng Mock cho Core Business & Database Constraints**: Mọi bài test liên quan đến tồn chỗ (`tour_departures`, `inventory_holds`), khóa dòng (`SELECT ... FOR UPDATE`), idempotency và đối soát thanh toán bắt buộc chạy trên instance **PostgreSQL 16 thật** (qua Docker/Testcontainers hoặc CI Service Container). Chỉ mock ở ranh giới tích hợp ngoài (Payment Provider Sandbox HTTP stub, Email Sink).
2. **Dữ liệu tổng hợp cô lập (Synthetic & Deterministic Data)**: Tuyệt đối không dùng PII thật hoặc thông tin thẻ/tài khoản thật. Sử dụng clock giả lập có kiểm soát (`vi.useFakeTimers()` hoặc tiêm `ClockPort`) khi test TTL 15 phút và cutoff khởi hành.
3. **Không làm yếu Assertion (Zero Weakened Assertions)**: Cấm sửa bài test để che giấu lỗi code, cấm dùng `@ts-ignore`, `eslint-disable` vô lý, hoặc `.skip` cho các kịch bản thuộc `TC-01`..`TC-16`.
4. **Bằng chứng thực nghiệm**: Một cổng chất lượng (`PG-00`..`PG-12`, `QG-A`..`QG-F`) chỉ đạt `PASS` khi có lệnh chạy thực tế, log output và exit code `0`.
5. **Bảo toàn Golden Prototype (`INV-09`)**: Mọi đợt chạy test đều phải thực thi `tests/qa_baseline_runner.py` để xác minh 11/11 file giao diện gốc (`index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**`) không bị chỉnh sửa hay xóa.

---

### 1.2. Đặc Tả Chi Tiết 6 Nhóm Kiểm Thử Trong Tháp Kiểm Thử

#### 1.2.1. Tầng Unit Tests (`tests/unit/**` — Runner: `Vitest`)
- **Mục tiêu**: Kiểm chứng 100% logic miền nghiệp vụ thuần túy (Domain & Use-Case Rules) độc lập với I/O, thời gian thực thi toàn bộ suite `< 5 giây`.
- **Phạm vi kiểm thử bắt buộc**:
  1. **Tính giá VND Chính xác (`INV-01`, `FR-19` — `tests/unit/domain/pricing-vnd.test.ts`)**:
     - Kiểm tra mọi phép tính `adult_count * adult_price_vnd + child_count * child_price_vnd + package_surcharge_vnd - discount_amount_vnd` đều thực hiện trên số nguyên (`number` safe integer / `bigint`), không bao giờ xuất hiện số thập phân hoặc sai số IEEE-754 float.
     - Kiểm tra quy tắc làm tròn tiền giảm giá theo phần trăm (`Math.floor((subtotalVnd * discountPercent) / 100)`) và chặn bởi `max_discount_amount_vnd`.
     - Kiểm tra nguyên tắc **Zero Client Trust**: Bỏ qua mọi trường `price`, `total`, `discount` nếu client cố tình chèn vào payload đặt tour.
  2. **Điều kiện Tham gia, Độ tuổi & Người giám hộ (`INV-08`, `FR-11`, `FR-18`, `TC-15` — `tests/unit/domain/eligibility-safety.test.ts`)**:
     - Kiểm tra hàm `evaluateGuestEligibility(tourSafetyRequirements, guests, departureDate)`:
       - Từ chối nếu bất kỳ hành khách nào có `age < min_age` hoặc `age > max_age`.
       - Nếu hành khách có `min_age <= age < 18`, bắt buộc phải có `guardian_consent_confirmed === true`, họ tên người giám hộ hợp pháp (`guardian_full_name`), số điện thoại liên hệ khẩn cấp (`guardian_phone`) và mối quan hệ (`guardian_relationship`).
       - Nếu tour có mức độ thể lực `CHALLENGING` hoặc `EXTREME`, bắt buộc từng hành khách xác nhận `health_declaration_accepted === true` và không thuộc danh mục chống chỉ định y tế của tour.
       - Chặn mở bán tour nếu `partner.verification_status !== 'VERIFIED'` hoặc `tour.safety_checklist_verified !== true`.
  3. **Máy Trạng thái Độc lập (`FR-20`, `FR-22`, `FR-23`, Rule 04 — `tests/unit/domain/state-machines.test.ts`)**:
     - **Booking State Machine**: Kiểm tra các chuyển đổi hợp lệ từ `DRAFT` $\rightarrow$ `HOLD_PENDING_PAYMENT` $\rightarrow$ (`CONFIRMED` | `EXPIRED` | `EXCEPTION_RECONCILE` | `CANCELLED_BY_CUSTOMER` | `CANCELLED_WEATHER_SAFETY`) $\rightarrow$ (`COMPLETED` | `REFUND_PENDING` | `REFUNDED`). Mọi chuyển đổi ngược hoặc nhảy cóc (ví dụ `EXPIRED` $\rightarrow$ `CONFIRMED` tự động, hoặc `DRAFT` $\rightarrow$ `CONFIRMED` không qua `inventory_holds`) phải ném lỗi `InvalidStateTransitionError`.
     - **Payment State Machine**: `INITIATED` $\rightarrow$ (`PENDING` | `SUCCEEDED` | `FAILED` | `SUCCEEDED_LATE` | `SUCCEEDED_AMOUNT_MISMATCH`).
     - **Refund State Machine**: `REQUESTED` $\rightarrow$ (`APPROVED` | `REJECTED`) $\rightarrow$ (`PROCESSING` | `PROCESSED` | `FAILED`).
  4. **Tính toán Tiền hoàn theo Snapshot Chính sách (`INV-04`, `INV-07`, `FR-23`, `TC-09`, `TC-10` — `tests/unit/domain/refund-policy-calculator.test.ts`)**:
     - Tính tỷ lệ hoàn tiền dựa trên khoảng cách thời gian từ thời điểm yêu cầu hủy (`cancelled_at_utc`) đến ngày khởi hành địa phương (`departure_date` theo múi giờ `Asia/Ho_Chi_Minh`) đối chiếu với các bậc (`tiers`) trong `policy_snapshot_jsonb`.
     - Kiểm tra bất biến giới hạn hoàn tiền: `requested_refund_vnd + cumulative_approved_refunds_vnd <= paid_amount_vnd`.

#### 1.2.2. Tầng DB Integration Tests (`tests/integration/**` — Runner: `Vitest` + PostgreSQL 16 Container)
- **Mục tiêu**: Kiểm chứng ràng buộc toàn vẹn cấp cơ sở dữ liệu (DDL Constraints), giao dịch ACID, khóa bi quan/lạc quan và xử lý đồng thời.
- **Phạm vi kiểm thử bắt buộc**:
  1. **Ràng buộc `CHECK` & `UNIQUE` cấp PostgreSQL (`tests/integration/db/schema-constraints.test.ts`)**:
     - Cố tình chạy câu lệnh SQL `UPDATE tour_departures SET confirmed_seats = max_capacity + 1` hoặc `SET active_hold_seats = -1` để xác minh PostgreSQL ném lỗi `23514 (check_violation)` từ constraint `chk_departure_capacity_bounds`.
     - Cố tình chèn 2 dòng vào `payments` / `webhook_events` có cùng `(provider, provider_event_id)` để xác minh PostgreSQL ném lỗi `23505 (unique_violation)`.
     - Cố tình chèn 2 dòng vào `idempotency_records` có cùng `(user_id, operation_scope, idempotency_key)` để xác minh cơ chế chống tạo đơn trùng.
  2. **Giao dịch Giữ chỗ Nguyên tử & Rollback (`tests/integration/db/atomic-hold-transaction.test.ts`)**:
     - Kiểm chứng trong cùng 1 transaction `BEGIN ... COMMIT`: khóa dòng `SELECT id, max_capacity, confirmed_seats, active_hold_seats FROM tour_departures WHERE id = $1 FOR UPDATE`, kiểm tra tồn chỗ, cập nhật `active_hold_seats = active_hold_seats + $qty`, tạo bản ghi `inventory_holds` (`TTL = NOW() + INTERVAL '15 minutes'`), tạo bản ghi `bookings` kèm `price_snapshot_jsonb` và `policy_snapshot_jsonb`.
     - Nếu bất kỳ bước nào bên trong thất bại (ví dụ lỗi lưu `booking_guests`), toàn bộ transaction phải rollback, `active_hold_seats` giữ nguyên giá trị ban đầu.
  3. **Worker Thu hồi Giữ chỗ Hết hạn Idempotent (`tests/integration/db/hold-expiry-worker.test.ts`)**:
     - Tạo các bản ghi `inventory_holds` có `expires_at < NOW()` và `status = 'ACTIVE'`.
     - Chạy `expireStaleHoldsWorker()` đồng thời trên 3 worker instances (sử dụng `FOR UPDATE SKIP LOCKED`) để xác minh mỗi hold hết hạn chỉ bị thu hồi đúng **1 lần**, `active_hold_seats` giảm chính xác số ghế của hold đó, không bao giờ bị trừ âm.
  4. **Transactional Outbox & Audit Log Immutability (`tests/integration/db/outbox-and-audit.test.ts`)**:
     - Xác minh sự kiện `BOOKING_CONFIRMED`, `BOOKING_CANCELLED_WEATHER`, `ALERT_EXCEPTION_RECONCILE` chỉ được ghi vào bảng `outbox_events` trong cùng DB transaction với thay đổi trạng thái đơn.
     - Xác minh bảng `audit_logs` từ chối thao tác `UPDATE` hoặc `DELETE` (qua database trigger hoặc permission revoke).

#### 1.2.3. Tầng API Contract Tests (`tests/contract/**` — Runner: `Vitest` + `Supertest` / ReactJS (Vite + React Router) & Django 5.2 LTS Route Handler Harness)
- **Mục tiêu**: Đảm bảo toàn bộ endpoints `/api/v1/*` của 8 modules tuân thủ nghiêm ngặt đặc tả `docs/api/API_CONTRACT_SPECIFICATION.md` và chuẩn lỗi **RFC 7807 Problem Details**.
- **Phạm vi kiểm thử bắt buộc**:
  1. **Schema Validation tại Boundary**: Mọi request gửi thiếu trường bắt buộc, sai kiểu dữ liệu (ví dụ gửi `guests: []`, `age: -5`, `amountVnd: 100.55`, hoặc chuỗi SQL/script trong query params) phải bị chặn ngay bởi Zod schema với HTTP `400 Bad Request` hoặc `422 Unprocessable Entity`.
  2. **Cấu trúc lỗi RFC 7807 thống nhất & Zero Stack-Trace Leak**:
     ```json
     {
       "type": "https://healingtourism.vn/errors/sold-out",
       "title": "Departure Capacity Exceeded",
       "status": 409,
       "detail": "Lịch khởi hành ngày 2026-12-15 chỉ còn 0 chỗ trống, không đủ cho yêu cầu 2 hành khách.",
       "instance": "/api/v1/bookings/holds",
       "error_code": "SOLD_OUT",
       "correlation_id": "req-7a8b9c0d-1234-4567-89ab-cdef01234567"
     }
     ```
     Kiểm tra tuyệt đối không có các khóa `stack`, `trace`, `prisma`, `sql` trong bất kỳ phản hồi `4xx`/`5xx` nào.
  3. **Pagination & Query Limits**: Kiểm tra mọi API danh sách (`GET /api/v1/tours`, `/api/v1/admin/bookings`...) bắt buộc giới hạn `limit <= 50` (mặc định `12` hoặc `20`). Nếu client truyền `limit=10000`, server tự động chặn hoặc trả lỗi `400 INVALID_PAGINATION_LIMIT`.

#### 1.2.4. Tầng E2E Playwright Tests (`tests/e2e/**` — Runner: `@playwright/test`)
- **Mục tiêu**: Kiểm chứng toàn bộ 26 trang độc lập (`PAGE-01`..`PAGE-26`) và các luồng hành trình người dùng đầu-cuối trên trình duyệt thực (Chromium, Firefox, WebKit).
- **Ma trận 5 Luồng E2E Trọng yếu**:
  1. **E2E-01 — Public Discovery, URL-Synced Filter & SEO (`PAGE-01`..`PAGE-09`, `PAGE-19`..`PAGE-24`)**:
     - Điều hướng qua `/`, `/explore`, `/tours`, `/tours/[slug]`, `/destinations`, `/destinations/[slug]`, `/activities`, `/activities/[slug]`, `/search`, `/blog`, `/blog/[slug]`, `/contact`, `/about`, `/faq`, `/policies`.
     - Kiểm tra khi chọn bộ lọc trên `/tours` hoặc `/search` (`?destination=da-lat&activity=healing&minPrice=1000000&maxPrice=5000000&sort=price_asc`), URL thay đổi đồng bộ; khi nhấn F5 (Refresh) hoặc nút Back/Forward của trình duyệt, trạng thái bộ lọc và danh sách kết quả được khôi phục chính xác 100%.
     - Kiểm tra kịch bản từ khóa không tồn tại (`TC-01`) hiển thị Empty State và nút "Đặt lại bộ lọc" hoạt động.
  2. **E2E-02 — Critical Booking, Hold Countdown & Sandbox Payment (`PAGE-10`..`PAGE-14`)**:
     - Đăng nhập tài khoản `CUSTOMER` $\rightarrow$ Chọn tour và lịch khởi hành còn chỗ $\rightarrow$ Nhập thông tin hành khách + xác nhận điều kiện an toàn tại `/checkout` (`PAGE-10`) $\rightarrow$ Tạo giữ chỗ thành công (hiển thị đồng hồ đếm ngược TTL 15 phút và bảng giá VND từ snapshot server) $\rightarrow$ Chuyển sang `/payment` (`PAGE-11`) $\rightarrow$ Hoàn tất thanh toán qua Sandbox $\rightarrow$ Nhận trang xác nhận `/booking-confirmation` (`PAGE-12`) kèm mã đơn và mã QR $\rightarrow$ Kiểm tra chi tiết đơn tại `/my-bookings` (`PAGE-13`) và `/my-bookings/[id]` (`PAGE-14`).
  3. **E2E-03 — Network Resilience, Double-Click & Hold Expiry UX (`TC-08`, `TC-13`)**:
     - Giả lập mất kết nối mạng (`context.setOffline(true)`) ngay khi bấm nút "Giữ chỗ & Tiếp tục": xác minh hiển thị banner lỗi mạng + nút "Thử lại", toàn bộ thông tin hành khách đã nhập trên form **không bị xóa trắng**.
     - Khi khôi phục mạng (`context.setOffline(false)`) và bấm đúp 3 lần vào nút submit, xác minh nút chuyển sang trạng thái `disabled/loading` và chỉ gửi cùng 1 `Idempotency-Key`, tạo đúng 1 đơn duy nhất.
  4. **E2E-04 — Admin & Staff Operations (`PAGE-26`)**:
     - Đăng nhập `ADMIN` (kèm bước xác thực MFA TOTP) $\rightarrow$ Truy cập `/admin` $\rightarrow$ Kiểm tra Dashboard số liệu thật, duyệt tour đối tác, cập nhật giá tour (`TC-16`), xử lý đơn ngoại lệ `EXCEPTION_RECONCILE` (`TC-07`, `TC-08`), duyệt hoàn tiền một phần (`TC-10`) và hủy lịch khởi hành do cảnh báo thời tiết (`TC-14`).
  5. **E2E-05 — Partner Multi-Tenant Portal (`PAGE-25`)**:
     - Đăng nhập `Partner A` $\rightarrow$ Truy cập `/partner` $\rightarrow$ Quản lý tour và xem đơn hàng thuộc phạm vi `Partner A`; xác minh không thể truy cập URL `/partner/tours/<id_cua_Partner_B>` (`TC-11`).

#### 1.2.5. Tầng Accessibility (`axe-core` WCAG 2.2 AA) & Visual/Responsive Tests (`360px`..`1440px`)
- **Công cụ**: `@axe-core/playwright` tích hợp trực tiếp vào mỗi spec E2E + bộ kiểm tra kích thước viewport tự động.
- **5 Breakpoints Bắt buộc Kiểm tra Không Tràn Ngang (`Zero Horizontal Overflow`)**:
  - `360x800` (Small Android Mobile)
  - `390x844` (iPhone 14/15 Standard Mobile)
  - `768x1024` (Tablet Portrait)
  - `1024x768` (Tablet Landscape / Compact Laptop)
  - `1440x900` (Standard Desktop)
- **Assertion kỹ thuật cho từng Viewport trên cả 26 Trang**:
  ```typescript
  const overflowPx = await page.evaluate(() => {
    return document.documentElement.scrollWidth - document.documentElement.clientWidth;
  });
  expect(overflowPx, `Trang ${route} bị tràn ngang ở viewport ${viewport.width}px`).toBeLessThanOrEqual(0);
  ```
- **Checklist Kiểm định Tự động WCAG 2.2 AA (`QG-E`)**:
  1. `axe.run()` với tags `['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']` phải trả về `violations.length === 0`.
  2. Mọi thẻ `<input>`, `<select>`, `<textarea>` trong `/checkout`, `/login`, `/register`, `/profile`, `/contact`, `/admin` phải có `<label for="...">` hiển thị rõ và gắn `aria-describedby` tới thông báo lỗi khi invalid (khắc phục triệt để `BUG-A11Y-007`).
  3. Mọi Modal/Drawer (Destination Modal, Safety Terms Modal, Mobile Navigation Drawer, Cancel Confirmation Dialog) phải có **Focus Trap** (`Tab` và `Shift+Tab` xoay vòng trong modal), đóng được bằng phím `Escape` và trả focus về đúng phần tử kích hoạt sau khi đóng.
  4. Kiểm tra chế độ `await page.emulateMedia({ reducedMotion: 'reduce' })`: toàn bộ animation lặp vô hạn (`hotspotPulse`, `floatBalloon`, `marqueeRun`, auto-carousel, parallax) phải dừng hoặc giảm về `transition-duration: 0.01ms`.

---

## PHẦN 2 — ĐẶC TẢ KỊCH BẢN CHI TIẾT CHO 16 TRƯỜNG HỢP KIỂM THỬ BẮT BUỘC (`TC-01`..`TC-16` — SRS SECTION 18) & KỊCH BẢN MỞ RỘNG (`TC-17`..`TC-18`)

> **Quy ước kiểm định**: Toàn bộ 16 kịch bản `TC-01`..`TC-16` trong Mục 18 `SRS.docx` (cùng 2 kịch bản mở rộng `TC-17`, `TC-18`) là **chốt chặn bắt buộc của Gate `PG-08` và `QG-C`**. Không một bản phát hành nào được phép vượt qua `PG-08` nếu bất kỳ kịch bản nào dưới đây chưa có bài test tự động đạt `PASS` với exit code `0`.

---

### `TC-01` — Khách Tìm Kiếm Tour Không Tồn Tại (Empty State & Filter Reset)
- **Truy vết**: `FR-03`, `FR-08`, `FR-09`, `NFR-07`, `PAGE-03` (`/tours`), `PAGE-09` (`/search`), SRS §18.1
- **File test mục tiêu**: `tests/e2e/tc01-search-empty-state.spec.ts` & `tests/integration/catalog/tc01-search-empty.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Bảng `tours` có `12` bản ghi đang ở trạng thái `status = 'PUBLISHED'` (ví dụ: `"Rừng Thông Đà Lạt Chữa Lành"`, `"Săn Mây Tà Xùa"`...).
  - Không có bản ghi nào trong `tours` hoặc `destinations` khớp với từ khóa `"Sao Hỏa Tuyết Trắng XYZ999"`.
- **Test Steps**:
  1. Gọi API `GET /api/v1/tours?q=Sao+H%E1%BB%8Fa+Tuy%E1%BA%BFt+Tr%E1%BA%AFng+XYZ999&destination=da-lat&minPrice=50000000`.
  2. Trên trình duyệt Playwright, mở `/search?q=Sao+H%E1%BB%8Fa+Tuy%E1%BA%BFt+Tr%E1%BA%AFng+XYZ999&destination=da-lat`.
  3. Kiểm tra giao diện `Empty State` và nhấn vào nút `"Đặt lại bộ lọc"` (`[data-testid="reset-filters-btn"]`).
- **Expected HTTP Response**:
  - Bước 1 trả về HTTP `200 OK` (tuyệt đối không trả `404` hay `500` cho kết quả tìm kiếm rỗng):
    ```json
    {
      "data": [],
      "meta": {
        "total": 0,
        "page": 1,
        "limit": 12,
        "totalPages": 0,
        "appliedFilters": {
          "q": "Sao Hỏa Tuyết Trắng XYZ999",
          "destination": "da-lat",
          "minPrice": 50000000
        }
      }
    }
    ```
- **Expected PostgreSQL State**:
  - Truy vấn chỉ đọc (`SELECT`), không phát sinh bản ghi ghi vào DB; thời gian thực thi truy vấn `p95 <= 50ms`.
- **Pass/Fail Assertions**:
  - `expect(response.status).toBe(200)` và `expect(response.body.data).toEqual([])`.
  - Trên UI: Phần tử `[data-testid="search-empty-state"]` hiển thị thông báo rõ ràng bằng tiếng Việt, gợi ý các trải nghiệm chữa lành nổi bật, và khi nhấn `"Đặt lại bộ lọc"`, URL trở về `/search` (hoặc `/tours`) đồng thời hiển thị lại `12` tour đang mở bán.

---

### `TC-02` — Lịch Khởi Hành Hết Chỗ (Sold Out Guard)
- **Truy vết**: `FR-14`, `FR-17`, `INV-03`, `PAGE-04` (`/tours/[slug]`), `PAGE-10` (`/checkout`), SRS §18.2
- **File test mục tiêu**: `tests/integration/booking/tc02-departure-sold-out.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Bảng `tour_departures` có bản ghi `id = 'dep_sold_out_01'`, `tour_id = 'tour_dalat_01'`, `departure_date = '2026-12-20'`, `max_capacity = 12`, `confirmed_seats = 10`, `active_hold_seats = 2` (tổng `confirmed_seats + active_hold_seats = 12 = max_capacity`, số chỗ còn lại `available_seats = 0`).
- **Test Steps**:
  1. Gọi `GET /api/v1/tours/rung-thong-da-lat-chua-lanh/departures` để kiểm tra trạng thái hiển thị của `dep_sold_out_01`.
  2. Dùng tài khoản `CUSTOMER` (`usr_cust_01`) gửi request `POST /api/v1/bookings/holds` với header `Idempotency-Key: idem-tc02-001` và body yêu cầu đặt `1` chỗ trên `dep_sold_out_01`.
- **Expected HTTP Response**:
  - Bước 1: HTTP `200 OK`, phần tử `dep_sold_out_01` có `availableSeats: 0`, `availabilityStatus: "SOLD_OUT"`, `isBookable: false`.
  - Bước 2: HTTP `409 Conflict` theo chuẩn RFC 7807 với `error_code: "SOLD_OUT"`.
- **Expected PostgreSQL State**:
  - `tour_departures` (`id = 'dep_sold_out_01'`): Giữ nguyên `confirmed_seats = 10`, `active_hold_seats = 2`, `max_capacity = 12`.
  - `inventory_holds`: `0` bản ghi mới được tạo cho `usr_cust_01`.
  - `bookings`: `0` bản ghi mới được tạo cho `usr_cust_01`.
- **Pass/Fail Assertions**:
  - `expect(holdRes.status).toBe(409)` và `expect(holdRes.body.error_code).toBe('SOLD_OUT')`.
  - `expect(dbDeparture.confirmed_seats + dbDeparture.active_hold_seats).toBe(12)`.
  - Trên UI `PAGE-04`: Lịch khởi hành `2026-12-20` gắn huy hiệu `"Hết chỗ (Sold Out)"` và nút `"Chọn lịch này"` có thuộc tính `disabled` cùng `aria-disabled="true"`.

---

### `TC-03` — Hai (Hoặc 50) Khách Đặt Cùng Một Chỗ Cuối Cùng Tại Cùng Thời Điểm (`Last-Seat Race Condition`)
- **Truy vết**: `FR-14`, `FR-17`, `INV-03`, Rule 04, SRS §18.3
- **File test mục tiêu**: `tests/concurrency/tc03-last-seat-race.test.ts` & `scripts/load-test/healing-tourism-staging.k6.js` (`LOAD_PROFILE=last_seat_race`)
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Bảng `tour_departures` có bản ghi `id = 'dep_last_seat_01'`, `max_capacity = 15`, `confirmed_seats = 14`, `active_hold_seats = 0` (**chỉ còn đúng `1` chỗ trống duy nhất**).
  - Có `50` tài khoản `CUSTOMER` hợp lệ đã xác thực (`usr_race_01` .. `usr_race_50`).
- **Test Steps / Concurrency Execution**:
  1. Khởi tạo barrier đồng bộ và bắn đồng thời `50` requests song song bằng `Promise.all` (mỗi request dùng 1 kết nối HTTP độc lập và 1 `Idempotency-Key` riêng `idem-race-01`..`idem-race-50`) gọi `POST /api/v1/bookings/holds`:
     ```typescript
     const responses = await Promise.all(
       Array.from({ length: 50 }, (_, idx) =>
         apiClient.post('/api/v1/bookings/holds', {
           departureId: 'dep_last_seat_01',
           packageId: 'pkg_standard_01',
           guests: [{ fullName: `Hành Khách Đua ${idx + 1}`, age: 27, healthDeclarationAccepted: true }],
         }, {
           headers: {
             Authorization: `Bearer ${tokens[idx]}`,
             'Idempotency-Key': `idem-tc03-user-${idx + 1}`,
           }
         })
       )
     );
     ```
- **Expected HTTP Response**:
  - Đúng **`1` request** nhận HTTP `201 Created` (kèm `bookingId`, `holdId`, `expiresAt`).
  - Đúng **`49` requests** còn lại nhận HTTP `409 Conflict` (`error_code: "SOLD_OUT"`).
  - **`0` request** trả về lỗi `500 Internal Server Error` hoặc deadlock không xử lý được.
- **Expected PostgreSQL State**:
  - `tour_departures` (`id = 'dep_last_seat_01'`): `confirmed_seats = 14`, `active_hold_seats = 1`, tổng `14 + 1 = 15 <= max_capacity`.
  - `inventory_holds`: Đúng `1` bản ghi mới với `departure_id = 'dep_last_seat_01'`, `seat_count = 1`, `status = 'ACTIVE'`.
  - `bookings`: Đúng `1` bản ghi mới ở trạng thái `HOLD_PENDING_PAYMENT`.
- **Pass/Fail Assertions**:
  - `expect(responses.filter(r => r.status === 201)).toHaveLength(1)`.
  - `expect(responses.filter(r => r.status === 409)).toHaveLength(49)`.
  - `expect(dbDeparture.confirmed_seats + dbDeparture.active_hold_seats).toBe(15)`.

---

### `TC-04` — Mã Giảm Giá Không Hợp Lệ / Hết Hạn / Hết Lượt Dùng / Chưa Đạt Giá Trị Đơn Tối Thiểu
- **Truy vết**: `FR-19`, `FR-38`, `INV-01`, SRS §18.4
- **File test mục tiêu**: `tests/integration/booking/tc04-coupon-validation.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Tour có giá gói cơ bản `3.000.000` VND/khách (`BIGINT`).
  - Bảng `coupons` có 3 bản ghi:
    1. `code = 'EXPIRED2025'`: `status = 'ACTIVE'`, `expires_at = '2025-12-31T23:59:59Z'` (đã quá hạn).
    2. `code = 'SOLD100'`: `status = 'ACTIVE'`, `usage_limit = 100`, `used_count = 100` (đã hết lượt dùng).
    3. `code = 'VIP10M'`: `status = 'ACTIVE'`, `min_order_amount_vnd = 10000000` (yêu cầu đơn tối thiểu `10.000.000` VND).
- **Test Steps**:
  1. Gọi `POST /api/v1/bookings/quote` (hoặc `POST /api/v1/bookings/holds`) cho 1 khách (`3.000.000` VND) lần lượt với 4 mã: `'NON_EXISTENT_99'`, `'EXPIRED2025'`, `'SOLD100'`, `'VIP10M'`.
- **Expected HTTP Response**:
  - Cả 4 lần gọi đều trả về HTTP `422 Unprocessable Entity` (RFC 7807) với mã lỗi cụ thể:
    - `'NON_EXISTENT_99'` $\rightarrow$ `error_code: "COUPON_NOT_FOUND"`
    - `'EXPIRED2025'` $\rightarrow$ `error_code: "COUPON_EXPIRED"`
    - `'SOLD100'` $\rightarrow$ `error_code: "COUPON_USAGE_LIMIT_REACHED"`
    - `'VIP10M'` $\rightarrow$ `error_code: "COUPON_MIN_ORDER_NOT_MET"`
- **Expected PostgreSQL State**:
  - `coupons`: `used_count` của cả 3 mã không thay đổi.
  - `coupon_usages`: `0` bản ghi được tạo.
- **Pass/Fail Assertions**:
  - `expect(res.status).toBe(422)` cho cả 4 trường hợp; tổng tiền báo giá không bị trừ sai.

---

### `TC-05` — Thanh Toán Thất Bại (Giữ Chỗ Trong TTL & Cho Phép Thử Lại An Toàn)
- **Truy vết**: `FR-20`, `FR-21`, `FR-22`, `PAGE-11` (`/payment`), SRS §18.5
- **File test mục tiêu**: `tests/integration/payment/tc05-payment-failure-retry.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Đơn hàng `id = 'bkg_tc05_01'` (`booking_code = 'HT-20261201-0005'`) đang ở trạng thái `status = 'HOLD_PENDING_PAYMENT'`, `total_amount_vnd = 4200000`.
  - Bản ghi `inventory_holds` (`id = 'hold_tc05_01'`, `seat_count = 2`) có `status = 'ACTIVE'` và `expires_at = NOW() + INTERVAL '12 minutes'` (vẫn còn hạn TTL).
  - Bản ghi thanh toán lần 1 `payments` (`id = 'pay_tc05_attempt1'`) đang ở trạng thái `PENDING`.
- **Test Steps**:
  1. Gửi webhook từ cổng thanh toán `POST /api/v1/webhooks/payment/sandbox` với chữ ký HMAC hợp lệ, `provider_event_id = 'evt_fail_001'`, `payment_id = 'pay_tc05_attempt1'`, `status = 'FAILED'`, `failure_reason = 'INSUFFICIENT_FUNDS'`.
  2. Khách hàng tại `/payment` nhấn `"Thử thanh toán lại"` gọi `POST /api/v1/payments/intents` với `bookingId = 'bkg_tc05_01'` và `Idempotency-Key: idem-tc05-retry-2`.
- **Expected HTTP Response**:
  - Bước 1: HTTP `200 OK` (`{"received": true, "bookingStatus": "HOLD_PENDING_PAYMENT"}`).
  - Bước 2: HTTP `201 Created` trả về `paymentIntentId = 'pay_tc05_attempt2'` mới để khách thanh toán lại trong thời gian TTL còn lại của hold.
- **Expected PostgreSQL State**:
  - `payments`: `pay_tc05_attempt1` chuyển sang `status = 'FAILED'`; tạo mới `pay_tc05_attempt2` với `status = 'PENDING'`.
  - `bookings` (`id = 'bkg_tc05_01'`): Vẫn giữ `status = 'HOLD_PENDING_PAYMENT'` (không bị hủy ngay khi hold chưa hết hạn).
  - `inventory_holds` (`id = 'hold_tc05_01'`): Vẫn giữ `status = 'ACTIVE'`, `active_hold_seats` trên `tour_departures` vẫn giữ nguyên `2` ghế cho khách.
- **Pass/Fail Assertions**:
  - `expect(dbBooking.status).toBe('HOLD_PENDING_PAYMENT')`.
  - `expect(dbHold.status).toBe('ACTIVE')`.
  - `expect(dbAttempt1.status).toBe('FAILED')` và `expect(dbAttempt2.status).toBe('PENDING')`.

---

### `TC-06` — Webhook Thanh Toán Bị Gửi Lặp Nhiều Lần (Duplicate Webhook Idempotency)
- **Truy vết**: `FR-22`, `NFR-02`, `INV-05`, Rule 04, SRS §18.6
- **File test mục tiêu**: `tests/integration/payment/tc06-webhook-idempotency.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - `tour_departures` (`id = 'dep_tc06_01'`): `max_capacity = 20`, `confirmed_seats = 10`, `active_hold_seats = 2`.
  - `inventory_holds` (`id = 'hold_tc06_01'`): `seat_count = 2`, `status = 'ACTIVE'`, `expires_at = NOW() + INTERVAL '10 minutes'`.
  - `bookings` (`id = 'bkg_tc06_01'`): `status = 'HOLD_PENDING_PAYMENT'`, `total_amount_vnd = 5600000`, `paid_amount_vnd = 0`.
  - `payments` (`id = 'pay_tc06_01'`): `status = 'PENDING'`, `amount_vnd = 5600000`.
- **Test Steps / Concurrency Execution**:
  1. Tạo payload webhook thanh toán thành công có cùng `provider_event_id = 'evt_dup_999888'`, `amount_vnd = 5600000`, `currency = 'VND'`, ký HMAC-SHA256 hợp lệ trên raw body.
  2. Bắn **5 requests webhook giống hệt nhau** (3 requests đồng thời qua `Promise.all` và 2 requests tuần tự sau đó 100ms) tới `POST /api/v1/webhooks/payment/sandbox`.
- **Expected HTTP Response**:
  - Cả 5 requests đều trả về HTTP `200 OK` (để cổng thanh toán ngừng retry). Request xử lý đầu tiên trả `"duplicate": false`, 4 requests còn lại trả `"duplicate": true`.
- **Expected PostgreSQL State**:
  - `tour_departures` (`id = 'dep_tc06_01'`): `confirmed_seats = 12` (chỉ tăng đúng `+2` một lần duy nhất, tuyệt đối không tăng thành `20`), `active_hold_seats = 0` (chỉ giảm `-2` một lần).
  - `inventory_holds` (`id = 'hold_tc06_01'`): `status = 'CONSUMED'`.
  - `bookings` (`id = 'bkg_tc06_01'`): `status = 'CONFIRMED'`, `paid_amount_vnd = 5600000`.
  - `payments` (`id = 'pay_tc06_01'`): `status = 'SUCCEEDED'`, `provider_event_id = 'evt_dup_999888'`.
  - `outbox_events`: Chỉ có đúng **`1` bản ghi** `event_type = 'BOOKING_CONFIRMED_EMAIL'` được tạo cho `bkg_tc06_01`.
- **Pass/Fail Assertions**:
  - `expect(dbDeparture.confirmed_seats).toBe(12)` và `expect(dbDeparture.active_hold_seats).toBe(0)`.
  - `expect(dbBooking.paid_amount_vnd).toBe(5600000n)`.
  - `expect(outboxCount).toBe(1)`.

---

### `TC-07` — Số Tiền Hoặc Tiền Tệ Thanh Toán Trong Webhook Không Khớp Với Đơn Hàng (`Amount/Currency Mismatch`)
- **Truy vết**: `FR-19`, `FR-22`, `INV-01`, `INV-05`, Rule 04, SRS §18.7
- **File test mục tiêu**: `tests/integration/payment/tc07-webhook-amount-mismatch.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - `tour_departures` (`id = 'dep_tc07_01'`): `max_capacity = 10`, `confirmed_seats = 4`, `active_hold_seats = 2`.
  - `bookings` (`id = 'bkg_tc07_01'`): `status = 'HOLD_PENDING_PAYMENT'`, `total_amount_vnd = 4500000` (`4.500.000` VND), `deposit_required_vnd = 4500000`.
  - `payments` (`id = 'pay_tc07_01'`): `status = 'PENDING'`, `expected_amount_vnd = 4500000`, `currency = 'VND'`.
- **Test Steps**:
  1. Gửi webhook có chữ ký HMAC hợp lệ tới `POST /api/v1/webhooks/payment/sandbox` với `provider_event_id = 'evt_mismatch_001'`, `booking_id = 'bkg_tc07_01'`, nhưng `amount_vnd = 450000` (thiếu 1 số 0 — chỉ trả `450.000` VND) hoặc `currency = 'USD'`.
- **Expected HTTP Response**:
  - HTTP `200 OK` (ghi nhận đã tiếp nhận sự kiện ngoại lệ để đối soát: `{"received": true, "reconciliationStatus": "EXCEPTION_RECONCILE", "reason": "AMOUNT_MISMATCH"}`).
- **Expected PostgreSQL State**:
  - `bookings` (`id = 'bkg_tc07_01'`): Chuyển sang `status = 'EXCEPTION_RECONCILE'` (**tuyệt đối không chuyển sang `CONFIRMED`**).
  - `payments` (`id = 'pay_tc07_01'`): `status = 'SUCCEEDED_AMOUNT_MISMATCH'`, `actual_received_amount_vnd = 450000`.
  - `tour_departures` (`id = 'dep_tc07_01'`): `confirmed_seats` vẫn giữ nguyên `4` (không tự động cấp chỗ chính thức).
  - `outbox_events`: Tạo bản ghi `event_type = 'ALERT_PAYMENT_EXCEPTION_RECONCILE'` gửi cảnh báo mức `P0` cho Staff/Admin.
  - `audit_logs`: Ghi nhận sự kiện `PAYMENT_AMOUNT_MISMATCH_DETECTED` kèm `expected: 4500000`, `actual: 450000`.
- **Pass/Fail Assertions**:
  - `expect(dbBooking.status).toBe('EXCEPTION_RECONCILE')`.
  - `expect(dbBooking.status).not.toBe('CONFIRMED')`.
  - `expect(dbDeparture.confirmed_seats).toBe(4)`.

---

### `TC-08` — Đơn Hết Hạn Giữ Chỗ (TTL 15 Phút) & Xử Lý Webhook Thanh Toán Tới Muộn Sau Khi Hết Hạn
- **Truy vết**: `FR-17`, `FR-20`, `FR-22`, `INV-03`, `INV-06`, Rule 04, SRS §18.8
- **File test mục tiêu**: `tests/integration/booking/tc08-hold-expiry-and-late-webhook.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - `tour_departures` (`id = 'dep_tc08_01'`): `max_capacity = 10`, `confirmed_seats = 9`, `active_hold_seats = 1` (chỗ cuối cùng đang được giữ bởi `Customer A`).
  - `inventory_holds` (`id = 'hold_tc08_custA'`): `seat_count = 1`, `status = 'ACTIVE'`, `expires_at = NOW() - INTERVAL '1 minute'` (đã quá hạn TTL 15 phút).
  - `bookings` (`id = 'bkg_tc08_custA'`): `status = 'HOLD_PENDING_PAYMENT'`, `total_amount_vnd = 3200000`.
- **Test Steps**:
  1. **Bước 1 (Hold Expiry Worker)**: Kích hoạt worker thu hồi chỗ hết hạn `runHoldExpiryJob()`.
  2. **Bước 2 (Khách khác đặt chỗ vừa giải phóng)**: `Customer B` gọi `POST /api/v1/bookings/holds` đặt 1 chỗ cuối cùng trên `dep_tc08_01` và thanh toán thành công ngay lập tức (`confirmed_seats` tăng từ `9` lên `10`, lịch khởi hành chính thức đầy `10/10`).
  3. **Bước 3 (Webhook Thanh toán Muộn của Customer A)**: Phút thứ 17, cổng thanh toán gửi webhook `SUCCEEDED` hợp lệ (`provider_event_id = 'evt_late_custA'`, `amount_vnd = 3200000`) cho đơn `bkg_tc08_custA`.
- **Expected HTTP Response**:
  - Bước 1: Worker trả về `{ expiredHoldsProcessed: 1, seatsReleased: 1 }`.
  - Bước 2: Đơn của `Customer B` được tạo (`201`) và xác nhận (`200`).
  - Bước 3: Webhook muộn của `Customer A` trả về HTTP `200 OK` với `{"reconciliationStatus": "EXCEPTION_RECONCILE", "reason": "HOLD_ALREADY_EXPIRED"}`.
- **Expected PostgreSQL State**:
  - Sau Bước 1: `hold_tc08_custA.status = 'EXPIRED'`, `bkg_tc08_custA.status = 'EXPIRED'`, `dep_tc08_01.active_hold_seats = 0`. Note: Chạy lại worker lần 2 phải idempotent (`expiredHoldsProcessed: 0`).
  - Sau Bước 3:
    - `tour_departures` (`id = 'dep_tc08_01'`): `confirmed_seats = 10`, `active_hold_seats = 0`, `max_capacity = 10` (**tuyệt đối không tăng `confirmed_seats` lên `11` gây overbooking**).
    - `bookings` (`id = 'bkg_tc08_custA'`): Chuyển từ `EXPIRED` sang `EXCEPTION_RECONCILE` với `paid_amount_vnd = 3200000`.
    - `payments` (của `Customer A`): `status = 'SUCCEEDED_LATE'`.
    - `outbox_events`: Tạo sự kiện `ALERT_LATE_PAYMENT_RECONCILE` để Staff liên hệ khách đổi lịch khởi hành khác hoặc hoàn tiền 100%.
- **Pass/Fail Assertions**:
  - `expect(dbDeparture.confirmed_seats).toBe(10)` (Zero Overbooking).
  - `expect(dbBookingCustA.status).toBe('EXCEPTION_RECONCILE')`.
  - `expect(dbPaymentCustA.status).toBe('SUCCEEDED_LATE')`.

---

### `TC-09` — Khách Gửi Yêu Cầu Hủy Tour & Tính Tiền Hoàn Dự Kiến Theo Snapshot Chính Sách
- **Truy vết**: `FR-20`, `FR-23`, `FR-27`, `INV-04`, `PAGE-14` (`/my-bookings/[id]`), SRS §18.9
- **File test mục tiêu**: `tests/integration/booking/tc09-customer-cancellation-snapshot.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Đơn hàng `id = 'bkg_tc09_01'` của `usr_cust_01` có `status = 'CONFIRMED'`, `seat_count = 2`, `paid_amount_vnd = 6000000` (`6.000.000` VND).
  - Lịch khởi hành `dep_tc09_01` có `departure_date = '2026-12-20'` (`confirmed_seats = 8`).
  - Cột `policy_snapshot_jsonb` của đơn `bkg_tc09_01` lưu quy tắc:
    - Hủy trước `>= 14 ngày`: hoàn `80%` (`4.800.000` VND).
    - Hủy trước `7..13 ngày`: hoàn `50%` (`3.000.000` VND).
    - Hủy trước `< 7 ngày`: hoàn `0%` (`0` VND).
- **Test Steps**:
  1. Đặt thời gian hệ thống tại `2026-12-03T08:00:00Z` (tức trước ngày khởi hành `17 ngày` $\ge 14$ ngày).
  2. `usr_cust_01` gọi `POST /api/v1/bookings/bkg_tc09_01/cancel` với lý do `"Thay đổi kế hoạch cá nhân"`.
- **Expected HTTP Response**:
  - HTTP `200 OK` trả về:
    ```json
    {
      "bookingId": "bkg_tc09_01",
      "bookingStatus": "REFUND_PENDING",
      "refundRequest": {
        "refundId": "ref_tc09_01",
        "status": "REQUESTED",
        "paidAmountVnd": 6000000,
        "applicableRefundPercent": 80,
        "estimatedRefundAmountVnd": 4800000,
        "cancellationFeeVnd": 1200000
      }
    }
    ```
- **Expected PostgreSQL State**:
  - `bookings` (`id = 'bkg_tc09_01'`): `status = 'REFUND_PENDING'`, `cancelled_at = '2026-12-03T08:00:00Z'`.
  - `tour_departures` (`id = 'dep_tc09_01'`): `confirmed_seats` giảm từ `8` xuống `6` (giải phóng 2 ghế đã hủy).
  - `refunds`: Tạo bản ghi `id = 'ref_tc09_01'`, `booking_id = 'bkg_tc09_01'`, `amount_vnd = 4800000`, `status = 'REQUESTED'`.
  - `booking_status_history` & `audit_logs`: Ghi nhận chuyển trạng thái `CONFIRMED` $\rightarrow$ `REFUND_PENDING`.
- **Pass/Fail Assertions**:
  - `expect(res.body.refundRequest.estimatedRefundAmountVnd).toBe(4800000)`.
  - `expect(dbDeparture.confirmed_seats).toBe(6)`.
  - `expect(dbRefund.status).toBe('REQUESTED')`.

---

### `TC-10` — Hoàn Tiền Một Phần Hoặc Nhiều Lần (Giới Hạn Tổng Tiền Hoàn Lũy Kế `<=` Số Tiền Thực Thu)
- **Truy vết**: `FR-23`, `FR-35`, `INV-07`, Rule 04, SRS §18.10
- **File test mục tiêu**: `tests/integration/payment/tc10-refund-cap-invariant.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Đơn hàng `id = 'bkg_tc10_01'` có `paid_amount_vnd = 5000000` (`5.000.000` VND).
  - Bảng `refunds` đã có 1 khoản hoàn tiền một phần lần 1 (`id = 'ref_tc10_part1'`, `amount_vnd = 2000000`, `status = 'PROCESSED'`). Số dư có thể hoàn tối đa còn lại là `3.000.000` VND.
- **Test Steps**:
  1. **Bước 1 (Vượt trần hoàn tiền)**: `ADMIN` gọi `POST /api/v1/admin/bookings/bkg_tc10_01/refunds` yêu cầu hoàn lần 2 với số tiền `amountVnd = 3500000` (`3.500.000` VND $\rightarrow$ tổng lũy kế `5.500.000 > 5.000.000`).
  2. **Bước 2 (Trong hạn mức hợp lệ)**: `ADMIN` gọi `POST /api/v1/admin/bookings/bkg_tc10_01/refunds` yêu cầu hoàn lần 2 với số tiền `amountVnd = 3000000` (`3.000.000` VND $\rightarrow$ tổng lũy kế `5.000.000 == 5.000.000`).
- **Expected HTTP Response**:
  - Bước 1: HTTP `422 Unprocessable Entity` (RFC 7807) với `error_code: "REFUND_EXCEEDS_PAID_AMOUNT"`, detail chỉ rõ `maxRefundableRemainingVnd: 3000000`.
  - Bước 2: HTTP `201 Created`, khoản hoàn lần 2 được duyệt và xử lý thành công.
- **Expected PostgreSQL State**:
  - Sau Bước 1: Không có bản ghi hoàn tiền `3.500.000` VND nào được tạo.
  - Sau Bước 2: Bảng `refunds` có 2 bản ghi hợp lệ (`2.000.000` + `3.000.000` = `5.000.000` VND); `bookings.refunded_amount_vnd = 5000000`, `bookings.status = 'REFUNDED'`; ghi `audit_logs` với `actor_id` của Admin.
- **Pass/Fail Assertions**:
  - `expect(step1Res.status).toBe(422)` và `expect(step1Res.body.error_code).toBe('REFUND_EXCEEDS_PAID_AMOUNT')`.
  - `expect(step2Res.status).toBe(201)`.
  - `expect(sumApprovedRefundsVnd).toBeLessThanOrEqual(dbBooking.paid_amount_vnd)`.

---

### `TC-11` — Đối Tác (`Partner A`) Truy Cập Hoặc Sửa Dữ Liệu Của Đối Tác Khác (`Partner B` — Cross-Tenant IDOR)
- **Truy vết**: `FR-37`, `FR-41`, `FR-42`, Rule 03, `PAGE-25` (`/partner`), SRS §18.11
- **File test mục tiêu**: `tests/security/tc11-partner-tenant-isolation.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Hai đối tác độc lập:
    - `Partner A`: `user_id = 'usr_partner_A'`, `partner_id = 'ptn_tenant_A'`.
    - `Partner B`: `user_id = 'usr_partner_B'`, `partner_id = 'ptn_tenant_B'`.
  - Tài nguyên thuộc quyền sở hữu của `Partner B`:
    - Tour `id = 'tour_of_B'` (`partner_id = 'ptn_tenant_B'`).
    - Lịch khởi hành `id = 'dep_of_B'` (thuộc `tour_of_B`).
    - Đơn đặt tour `id = 'bkg_of_B'` (khách đặt trên `dep_of_B`).
    - Kỳ đối soát doanh thu `id = 'stl_of_B'` (`partner_id = 'ptn_tenant_B'`).
- **Test Steps**:
  1. Đăng nhập lấy JWT/Session hợp lệ của **`Partner A`** (`role = 'PARTNER'`, `partner_id = 'ptn_tenant_A'`).
  2. Dùng token của `Partner A` thực hiện 4 thao tác tấn công Cross-Tenant IDOR:
     - `GET /api/v1/partner/bookings/bkg_of_B` (Đọc đơn hàng của `Partner B`).
     - `PATCH /api/v1/partner/tours/tour_of_B` (Sửa tên/giá tour của `Partner B`).
     - `PATCH /api/v1/partner/departures/dep_of_B` (Sửa `max_capacity` lịch khởi hành của `Partner B`).
     - `GET /api/v1/partner/settlements/stl_of_B` (Xem bảng đối soát tài chính của `Partner B`).
     - Thử gửi payload `POST /api/v1/partner/tours` có chèn `"partnerId": "ptn_tenant_B"` (Parameter Pollution / Mass Assignment).
- **Expected HTTP Response**:
  - Cả 4 request truy cập tài nguyên của `Partner B` đều bị chặn tại server với HTTP `403 Forbidden` (hoặc `404 Not Found` theo chính sách ẩn sự tồn tại ID liên tenant), `error_code: "TENANT_ACCESS_DENIED"`.
  - Request thứ 5 tạo tour mới: Server buộc ghi đè `partner_id` từ session đã xác thực (`ptn_tenant_A`) hoặc từ chối với `403 Forbidden`.
- **Expected PostgreSQL State**:
  - `tour_of_B`, `dep_of_B`, `bkg_of_B`, `stl_of_B` của `Partner B` không bị thay đổi bất kỳ byte nào.
  - `audit_logs`: Ghi nhận `4` bản ghi cảnh báo bảo mật `SECURITY_CROSS_TENANT_ACCESS_BLOCKED` với `actor_id = 'usr_partner_A'`, `actor_partner_id = 'ptn_tenant_A'`, `target_resource_id = 'tour_of_B' | 'dep_of_B' | 'bkg_of_B' | 'stl_of_B'`.
- **Pass/Fail Assertions**:
  - `expect([403, 404]).toContain(res.status)` cho mọi truy cập chéo tenant; `expect(res.body).not.toHaveProperty('customerPhone')`.
  - `expect(auditLogEntries.length).toBeGreaterThanOrEqual(4)`.

---

### `TC-12` — Người Dùng Truy Cập Trái Phép Khu Vực Quản Trị `/admin` Hoặc Xem Đơn Hàng Của Khách Khác (RBAC & Object IDOR)
- **Truy vết**: `FR-27`, `FR-32`..`FR-41`, `NFR-02`, Rule 03, `PAGE-14`, `PAGE-26` (`/admin`), SRS §18.12
- **File test mục tiêu**: `tests/security/tc12-rbac-admin-and-customer-idor.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Tài khoản `Customer A` (`usr_cust_A`), `Customer B` (`usr_cust_B`), `Partner A` (`usr_partner_A`), `Staff` (`usr_staff_01`), `Admin` chưa bật MFA (`usr_admin_no_mfa`) và `Admin` đã xác thực MFA (`usr_admin_mfa_ok`).
  - Đơn hàng `bkg_cust_B` thuộc quyền sở hữu của `Customer B` (`user_id = 'usr_cust_B'`).
- **Test Steps**:
  1. **Unauthenticated (`GUEST`)**: Gọi `GET /api/v1/admin/dashboard/metrics` và truy cập trang `/admin`.
  2. **Role Escalation (`CUSTOMER` & `PARTNER`)**: Dùng token của `usr_cust_A` và `usr_partner_A` gọi `GET /api/v1/admin/dashboard/metrics`, `POST /api/v1/admin/tours`, `POST /api/v1/admin/refunds/ref_01/approve`, `GET /api/v1/admin/audit-logs`.
  3. **Privilege Boundary (`STAFF`)**: Dùng token của `usr_staff_01` gọi `PATCH /api/v1/admin/system/roles` (cấu hình phân quyền chỉ dành cho `SUPER_ADMIN`).
  4. **Admin MFA Enforcement**: Dùng token của `usr_admin_no_mfa` (`mfa_verified = false`) gọi `POST /api/v1/admin/refunds/ref_01/approve`.
  5. **Customer Object IDOR**: Dùng token của `usr_cust_A` gọi `GET /api/v1/bookings/bkg_cust_B` và `POST /api/v1/bookings/bkg_cust_B/cancel`.
- **Expected HTTP Response**:
  - Bước 1 (`GUEST`): API trả về HTTP `401 Unauthorized`; trang `/admin` redirect về `/login?callbackUrl=%2Fadmin`.
  - Bước 2 (`CUSTOMER` / `PARTNER`): HTTP `403 Forbidden` (`error_code: "INSUFFICIENT_ROLE_PERMISSION"`).
  - Bước 3 (`STAFF`): HTTP `403 Forbidden` (`error_code: "SUPER_ADMIN_REQUIRED"`).
  - Bước 4 (`Admin` thiếu MFA): HTTP `403 Forbidden` (`error_code: "ADMIN_MFA_REQUIRED"`).
  - Bước 5 (`Customer A` đọc/hủy đơn `Customer B`): HTTP `403 Forbidden` hoặc `404 Not Found` (`error_code: "BOOKING_OWNERSHIP_VIOLATION"`).
- **Expected PostgreSQL State**:
  - Không có thao tác trái phép nào được thực thi.
  - Bảng `audit_logs` ghi đầy đủ tất cả các lần từ chối truy cập trái phép (`UNAUTHORIZED_ADMIN_ACCESS_ATTEMPT`, `BOOKING_IDOR_BLOCKED`).
- **Pass/Fail Assertions**:
  - `expect(guestRes.status).toBe(401)`.
  - `expect(customerAdminRes.status).toBe(403)`.
  - `expect(customerIdorRes.status).toBe(403)` (hoặc `404`).

---

### `TC-13` — Mất Kết Nối Mạng Hoặc Bấm Đúp Khi Đặt Tour (Form Resilience & `Idempotency-Key` Deduplication)
- **Truy vết**: `FR-16`, `FR-17`, `NFR-07`, `INV-05`, Rule 04, Rule 05, `PAGE-10` (`/checkout`), SRS §18.13
- **File test mục tiêu**: `tests/e2e/tc13-checkout-network-and-idempotency.spec.ts` & `tests/integration/booking/tc13-idempotency-fingerprint.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - `tour_departures` (`id = 'dep_tc13_01'`): `max_capacity = 20`, `confirmed_seats = 5`, `active_hold_seats = 0`.
  - Bảng `idempotency_records` trống cho khóa `Idempotency-Key: idem-tc13-checkout-001`.
- **Test Steps**:
  1. **Phần A — Kiểm thử UI khi mất kết nối mạng (Playwright)**:
     - Khách điền đầy đủ thông tin 2 hành khách trên `/checkout` (`PAGE-10`).
     - Bật `await context.setOffline(true)` và bấm nút `"Xác nhận giữ chỗ"`.
     - Kiểm tra thông báo lỗi mạng và xác minh các ô input họ tên, ngày sinh, số điện thoại, ghi chú sức khỏe **vẫn giữ nguyên 100% giá trị đã nhập** (khắc phục lỗi `e.target.reset()` của `BUG-BIZ-002`).
  2. **Phần B — Kiểm thử Bấm đúp / Retry cùng `Idempotency-Key` và cùng Payload**:
     - Gửi 3 requests `POST /api/v1/bookings/holds` đồng thời với cùng header `Idempotency-Key: idem-tc13-checkout-001` và cùng payload đặt 2 chỗ trên `dep_tc13_01`.
  3. **Phần C — Kiểm thử Tái sử dụng `Idempotency-Key` với Payload khác (Payload Fingerprint Mismatch)**:
     - Gửi request thứ 4 với cùng header `Idempotency-Key: idem-tc13-checkout-001` nhưng sửa payload thành `3` chỗ (hoặc đổi `departureId`).
- **Expected HTTP Response**:
  - Phần B: Cả 3 requests cùng payload đều trả về cùng một đối tượng kết quả (`bookingId`, `holdId` giống hệt nhau; HTTP `201 Created` hoặc `200 OK` kèm header `X-Idempotent-Replay: true`).
  - Phần C: Request khác payload bị từ chối với HTTP `422 Unprocessable Entity` (hoặc `409 Conflict`) và `error_code: "IDEMPOTENCY_KEY_PAYLOAD_MISMATCH"`.
- **Expected PostgreSQL State**:
  - `tour_departures` (`id = 'dep_tc13_01'`): `active_hold_seats = 2` (chỉ trừ tồn chỗ đúng 1 lần cho 2 khách, không phải 6 khách).
  - `inventory_holds`: Chỉ có đúng **`1` bản ghi** được tạo.
  - `bookings`: Chỉ có đúng **`1` bản ghi** được tạo.
  - `idempotency_records`: Có 1 bản ghi lưu `(user_id, 'CREATE_BOOKING_HOLD', 'idem-tc13-checkout-001', request_sha256_fingerprint, response_status, response_body_jsonb)`.
- **Pass/Fail Assertions**:
  - Trên UI: `expect(await page.inputValue('[name="guests.0.fullName"]')).toBe('Nguyễn Văn An')` sau khi lỗi mạng xảy ra.
  - Trên DB: `expect(bookingsCount).toBe(1)` và `expect(dbDeparture.active_hold_seats).toBe(2)`.
  - Phần C: `expect(mismatchRes.status).toBe(422)` và `expect(mismatchRes.body.error_code).toBe('IDEMPOTENCY_KEY_PAYLOAD_MISMATCH')`.

---

### `TC-14` — Tour Bị Hủy Do Điều Kiện Tổ Chức Hoặc Cảnh Báo Thời Tiết / An Toàn Không Bảo Đảm
- **Truy vết**: SRS Section 13, `FR-14`, `FR-23`, `FR-30`, `FR-33`, `INV-08`, Rule 01, SRS §18.14
- **File test mục tiêu**: `tests/integration/booking/tc14-weather-safety-cancellation.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Lịch khởi hành `id = 'dep_tc14_storm'` (`departure_date = '2026-12-18'`, `status = 'OPEN'`, `max_capacity = 16`, `confirmed_seats = 4`, `active_hold_seats = 2`).
  - Có 2 đơn `CONFIRMED` (`bkg_tc14_c1`, `bkg_tc14_c2`, mỗi đơn 2 khách, đã thu `4.000.000` VND/đơn) và 1 đơn đang `HOLD_PENDING_PAYMENT` (`bkg_tc14_h1`, 2 khách).
- **Test Steps**:
  1. `ADMIN` gọi `POST /api/v1/admin/departures/dep_tc14_storm/cancel-safety` với payload:
     ```json
     {
       "reasonCode": "SEVERE_WEATHER_WARNING",
       "safetyAnnouncement": "Cảnh báo bão số 9 và mưa lớn gây sạt lở tại khu vực trekking Đà Lạt - Lâm Đồng. Tạm dừng khởi hành để đảm bảo an toàn tuyệt đối.",
       "offerFullRefundOrFreeReschedule": true
     }
     ```
  2. Khách hàng mới `usr_cust_new` cố gắng gọi `POST /api/v1/bookings/holds` để đặt chỗ trên `dep_tc14_storm`.
- **Expected HTTP Response**:
  - Bước 1: HTTP `200 OK`, trả về tổng kết `affectedConfirmedBookings: 2`, `cancelledActiveHolds: 1`, `outboxNotificationsQueued: 3`.
  - Bước 2: HTTP `409 Conflict` (`error_code: "DEPARTURE_CANCELLED_SAFETY"`).
- **Expected PostgreSQL State**:
  - `tour_departures` (`id = 'dep_tc14_storm'`): `status = 'CANCELLED_WEATHER_SAFETY'`, `active_hold_seats = 0`.
  - `inventory_holds` (của `bkg_tc14_h1`): `status = 'CANCELLED_SAFETY'`.
  - `bookings`:
    - `bkg_tc14_h1` chuyển sang `CANCELLED_WEATHER_SAFETY`.
    - `bkg_tc14_c1` và `bkg_tc14_c2` chuyển sang `CANCELLED_WEATHER_SAFETY` và tự động khởi tạo bản ghi `refunds` với tỷ lệ hoàn **`100%`** (`amount_vnd = 4000000` VND — không trừ phí phạt hủy của khách vì lỗi thời tiết/bất khả kháng).
  - `outbox_events` & `notifications`: Tạo 3 thông báo khẩn cấp (In-app + Email) gửi tới 3 khách hàng bị ảnh hưởng.
  - `audit_logs`: Ghi nhận thao tác `DEPARTURE_CANCELLED_WEATHER_SAFETY` của Admin.
- **Pass/Fail Assertions**:
  - `expect(dbDeparture.status).toBe('CANCELLED_WEATHER_SAFETY')`.
  - `expect(newBookingRes.status).toBe(409)`.
  - `expect(dbRefundC1.amount_vnd).toBe(4000000n)` (hoàn 100%).
  - `expect(outboxEvents.length).toBe(3)`.

---

### `TC-15` — Khách Không Đáp Ứng Điều Kiện Tham Gia / Độ Tuổi / Thiếu Xác Nhận Người Giám Hộ
- **Truy vết**: `FR-11`, `FR-16`, `FR-18`, SRS Section 13, `INV-08`, Rule 01, `PAGE-10` (`/checkout`), SRS §18.15
- **File test mục tiêu**: `tests/integration/booking/tc15-guest-eligibility-and-guardian.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Tour trekking đỉnh cao `id = 'tour_trek_ta_xua'` có cấu hình `safety_requirements`:
    - `min_age = 12`, `max_age = 60`
    - `requires_guardian_under_18 = true`
    - `difficulty_level = 'CHALLENGING'`
    - `mandatory_health_declaration = true`
  - Lịch khởi hành `dep_tc15_01` còn `10` chỗ trống.
- **Test Steps**:
  1. **Trường hợp 15A (Chưa đủ tuổi tối thiểu)**: Gửi `POST /api/v1/bookings/holds` với hành khách có `age = 8` (`< min_age = 12`).
  2. **Trường hợp 15B (Khách từ 12–17 tuổi nhưng thiếu xác nhận người giám hộ)**: Gửi `POST /api/v1/bookings/holds` với hành khách `age = 15`, nhưng `guardianConsentConfirmed: false` hoặc thiếu `guardianFullName` / `guardianPhone`.
  3. **Trường hợp 15C (Thiếu cam kết điều kiện sức khỏe bắt buộc)**: Gửi `POST /api/v1/bookings/holds` với hành khách `age = 25`, nhưng `healthDeclarationAccepted: false`.
  4. **Trường hợp 15D (Đủ điều kiện hợp lệ)**: Gửi `POST /api/v1/bookings/holds` với 1 khách `28` tuổi (`healthDeclarationAccepted: true`) và 1 khách `15` tuổi (`guardianConsentConfirmed: true`, `guardianFullName: "Trần Văn Bố"`, `guardianPhone: "0901234567"`, `healthDeclarationAccepted: true`).
- **Expected HTTP Response**:
  - `15A`: HTTP `422 Unprocessable Entity` (`error_code: "GUEST_UNDER_MINIMUM_AGE"`).
  - `15B`: HTTP `422 Unprocessable Entity` (`error_code: "GUARDIAN_CONSENT_REQUIRED"`).
  - `15C`: HTTP `422 Unprocessable Entity` (`error_code: "HEALTH_DECLARATION_REQUIRED"`).
  - `15D`: HTTP `201 Created` (tạo hold và booking thành công).
- **Expected PostgreSQL State**:
  - Trong các trường hợp `15A`, `15B`, `15C`: `active_hold_seats` trên `dep_tc15_01` bằng `0`, không có `inventory_holds` hay `bookings` nào được tạo.
  - Trong trường hợp `15D`: `active_hold_seats = 2`, bảng `booking_guests` lưu đầy đủ thông tin người giám hộ của khách 15 tuổi.
- **Pass/Fail Assertions**:
  - `expect(res15A.status).toBe(422)`, `expect(res15B.status).toBe(422)`, `expect(res15C.status).toBe(422)`, `expect(res15D.status).toBe(201)`.

---

### `TC-16` — Quản Trị Viên Chỉnh Sửa Giá Hoặc Chính Sách Sau Khi Khách Đã Đặt (`Immutable Booking Snapshot`)
- **Truy vết**: `FR-19`, `FR-33`, SRS Section 15, `INV-04`, Rule 04, SRS §18.16
- **File test mục tiêu**: `tests/integration/booking/tc16-immutable-price-policy-snapshot.test.ts`
- **Preconditions (Trạng thái PostgreSQL DB ban đầu)**:
  - Tour `"Tắm Rừng & Thiền Chuông Đà Lạt"` có gói `pkg_healing_01` với giá `adult_price_vnd = 3200000` (`3.200.000` VND) và chính sách hủy hoàn `80%` nếu hủy trước 14 ngày.
  - `Customer A` đã đặt thành công đơn `id = 'bkg_tc16_old'` cho 2 người lớn:
    - `total_amount_vnd = 6400000` (`6.400.000` VND).
    - `price_snapshot_jsonb = {"adultUnitPriceVnd": 3200000, "adultCount": 2, "totalAmountVnd": 6400000, "currency": "VND"}`.
    - `policy_snapshot_jsonb = {"tiers": [{"minDaysBeforeDeparture": 14, "refundPercent": 80}]}`.
- **Test Steps**:
  1. `ADMIN` gọi `PATCH /api/v1/admin/tours/tour_dalat_01/packages/pkg_healing_01` tăng giá người lớn lên `4500000` (`4.500.000` VND) và sửa chính sách hủy trước 14 ngày xuống còn `50%`.
  2. `Customer A` gọi `GET /api/v1/bookings/bkg_tc16_old` để xem chi tiết đơn và gọi `POST /api/v1/bookings/bkg_tc16_old/cancel` (trước ngày khởi hành 20 ngày).
  3. `Customer B` tạo một đơn đặt tour **mới** `bkg_tc16_new` cho 2 người lớn trên cùng gói `pkg_healing_01`.
- **Expected HTTP Response**:
  - Bước 2 (`Customer A` — đơn cũ):
    - `GET /api/v1/bookings/bkg_tc16_old` vẫn trả về `totalAmountVnd: 6400000` (`6.400.000` VND).
    - Khi hủy trước 20 ngày, số tiền hoàn dự kiến của `bkg_tc16_old` được tính theo snapshot cũ: `80% * 6.400.000 = 5.120.000` VND (không bị tính theo mức 50% mới).
  - Bước 3 (`Customer B` — đơn mới):
    - Đơn mới `bkg_tc16_new` áp dụng giá mới `2 * 4.500.000 = 9.000.000` VND và snapshot chính sách mới `50%`.
- **Expected PostgreSQL State**:
  - Bản ghi `bkg_tc16_old` trong `bookings` có `total_amount_vnd = 6400000`, `price_snapshot_jsonb` và `policy_snapshot_jsonb` không thay đổi bất kỳ trường nào sau khi Admin cập nhật bảng `tour_packages`.
  - Bản ghi `refunds` của `bkg_tc16_old` có `amount_vnd = 5120000`.
- **Pass/Fail Assertions**:
  - `expect(oldBooking.total_amount_vnd).toBe(6400000n)`.
  - `expect(oldBookingRefund.amount_vnd).toBe(5120000n)`.
  - `expect(newBooking.total_amount_vnd).toBe(9000000n)`.

---

### Kịch Bản Mở Rộng `TC-17` & `TC-18` (Bổ Trợ Đối Soát & Đổi Lịch ACID)

Để bao phủ 100% các tình huống vận hành thực tế theo `.agents/rules/04-booking-payments.md`, kế hoạch kiểm thử tích hợp bổ sung 2 kịch bản mở rộng:
- **`TC-17` — Thanh toán thành công trên cổng nhưng lỗi nội bộ hoặc webhook đến trễ sau khi chỗ cuối cùng đã bán cho khách khác**: Đã tích hợp kiểm chứng nguyên tử cùng luồng Bước 3 của `TC-08` (`tests/integration/payment/tc17-late-webhook-reconcile.test.ts`), đảm bảo trạng thái `EXCEPTION_RECONCILE`, `0` overbooking và phát cảnh báo `outbox_events` tức thì.
- **`TC-18` — Đổi lịch khởi hành nguyên tử (`Reschedule Booking ACID Transaction`)**:
  - **File test**: `tests/integration/booking/tc18-booking-reschedule-acid.test.ts`.
  - **Quy trình**: Khi khách hoặc Staff chuyển đơn `CONFIRMED` (`2` khách) từ lịch khởi hành `dep_D1` sang `dep_D2`, hệ thống khóa cả 2 dòng `dep_D1` và `dep_D2` theo thứ tự ID tăng dần (tránh Deadlock), tăng `confirmed_seats` trên `dep_D2` thêm `+2`, giảm `confirmed_seats` trên `dep_D1` đi `-2`, ghi `booking_status_history` và `audit_logs`. Nếu `dep_D2` không đủ 2 chỗ trống, transaction rollback 100%, khách vẫn giữ nguyên 2 chỗ ở `dep_D1`.

---

## PHẦN 3 — DANH MỤC KIỂM ĐỊNH BẢO MẬT OWASP ASVS LEVEL 2 & QUYỀN RIÊNG TƯ (`PG-09` / `QG-D`)

### 3.1. Mô Hình Đe Dọa (Threat Model) Cho 7 Bề Mặt Tấn Công Trọng Yếu

Theo `.agents/rules/03-security-privacy.md` và skill `security-review`, hệ thống **Healing Tourism** sử dụng **OWASP ASVS Level 2** làm mục tiêu kiểm chứng kỹ thuật cho 7 bề mặt tấn công sau:

| # | Bề mặt tấn công (Attack Surface) | Kịch bản Đe dọa (STRIDE Threats) | Cơ chế Phòng vệ Bắt buộc tại Server (Defense-in-Depth Controls) | Bài Test / Kịch bản Kiểm chứng |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Authentication, Session & Admin MFA** | - Brute-force / Credential Stuffing vào `/api/v1/auth/login`.<br/>- Account Enumeration qua thông báo lỗi đăng nhập / quên mật khẩu.<br/>- Đánh cắp phiên hoặc chiếm quyền tài khoản `ADMIN`/`SUPER_ADMIN`. | - Băm mật khẩu bằng **Argon2id** (hoặc `bcrypt` cost $\ge 12$).<br/>- Rate limit chặt trên `/auth/login` (`5 req/phút/IP+email`) và `/auth/forgot-password` (`3 req/15 phút`).<br/>- Phản hồi đồng nhất (`"Thông tin đăng nhập không hợp lệ"` hoặc `"Nếu email tồn tại, hướng dẫn đã được gửi"`) + hằng số thời gian chống timing attack.<br/>- Session cookie `HttpOnly; Secure; SameSite=Lax`, lưu session hash trong DB hỗ trợ thu hồi tức thì (`Revocation`).<br/>- **Bắt buộc xác thực MFA (TOTP)** cho `ADMIN` và `SUPER_ADMIN` trước khi cấp quyền truy cập `/admin` hoặc gọi mutation API. | `TC-12`, `tests/security/authn-mfa-and-session.test.ts` |
| **2** | **RBAC 6 Vai trò & Multi-Tenant IDOR** | - `CUSTOMER` hoặc `PARTNER` leo thang đặc quyền gọi API `/api/v1/admin/*`.<br/>- `Customer A` đoán ID/UUID để xem hoặc hủy đơn của `Customer B`.<br/>- `Partner A` đọc/sửa tour, lịch khởi hành, đơn hàng hoặc đối soát của `Partner B`. | - **Deny-by-default** middleware kiểm tra 3 lớp: `Role` + `Resource Ownership` (`booking.user_id === actor.id`) + `Tenant Scope` (`resource.partner_id === actor.partner_id`).<br/>- Không bao giờ lấy `user_id`, `role`, hay `partner_id` từ request body/query của client; chỉ trích xuất từ Server Session đã xác thực.<br/>- Mọi hành vi vi phạm bị từ chối với `401`/`403`/`404` và ghi ngay vào bảng `audit_logs` (append-only). | `TC-11`, `TC-12`, `tests/security/tc11-partner-tenant-isolation.test.ts`, `tests/security/tc12-rbac-admin-and-customer-idor.test.ts` |
| **3** | **Atomic Booking, Hold Exhaustion & Price Manipulation** | - Client sửa payload gửi `totalAmountVnd: 1` hoặc `discountPercent: 100`.<br/>- Bot gọi hàng loạt `POST /api/v1/bookings/holds` để làm cạn kiệt tồn chỗ (`Denial of Inventory`).<br/>- Race condition đặt vượt `max_capacity`. | - **Zero Client Trust cho Giá**: Server tự truy vấn giá VND (`BIGINT`) từ `tour_departures`, `tour_packages` và `coupons` trong DB, đóng băng vào `price_snapshot_jsonb` (`INV-01`, `INV-04`).<br/>- Khóa dòng `SELECT ... FOR UPDATE` + PostgreSQL `CHECK (confirmed_seats + active_hold_seats <= max_capacity)` (`INV-03`).<br/>- Giới hạn số hold `ACTIVE` đồng thời trên mỗi user/IP (tối đa `2` active holds/user) + Rate limit `/api/v1/bookings/holds` (`10 req/phút/user`) + TTL 15 phút tự động thu hồi. | `TC-02`, `TC-03`, `TC-04`, `TC-13`, `TC-16`, `tests/concurrency/tc03-last-seat-race.test.ts` |
| **4** | **Payment Webhook Forgery, Replay & Late-Payment Desync** | - Kẻ tấn công giả mạo request tới `/api/v1/webhooks/payment/{provider}` để kích hoạt đơn miễn phí.<br/>- Replay cùng một gói tin webhook nhiều lần.<br/>- Thanh toán số tiền nhỏ hơn giá trị đơn hoặc thanh toán sau khi hold đã hết hạn. | - Kiểm tra chữ ký **HMAC-SHA256** trên **raw request body** bằng `crypto.timingSafeEqual` với secret riêng của môi trường.<br/>- Kiểm tra timestamp của webhook (từ chối nếu lệch quá `300 giây` chống replay).<br/>- Ràng buộc `UNIQUE (provider, provider_event_id)` trong DB (`INV-05`).<br/>- Đối chiếu `amount_vnd === expected_amount_vnd` và `currency === 'VND'`; nếu lệch hoặc hold đã `EXPIRED`, chuyển sang `EXCEPTION_RECONCILE` (`INV-06`). | `TC-05`, `TC-06`, `TC-07`, `TC-08`, `tests/security/webhook-hmac-forgery.test.ts` |
| **5** | **File Upload & Rich-Text CMS / Toast XSS** | - Chèn mã độc `<script>` hoặc `<img onerror=...>` vào tên hành khách (`BUG-SEC-001`), nội dung đánh giá (`reviews`), bài viết blog (`posts`) hoặc ticket hỗ trợ.<br/>- Upload file giả danh ảnh (SVG chứa JS, executable polyglot) trong hồ sơ pháp lý đối tác hoặc ảnh review. | - Loại bỏ hoàn toàn `innerHTML` không escape (sửa triệt để `BUG-SEC-001`); dùng auto-escaping của React và sanitize rich-text CMS bằng allowlist chặt (`DOMPurify` / `sanitize-html`, cấm `<script>`, `<iframe>`, `object`, `on*` attributes, `javascript:` URI).<br/>- Cấu hình header **Content-Security-Policy (CSP)** chặt chẽ, không dùng CDN runtime không có SRI (`BUG-SEC-004`).<br/>- Upload file: giới hạn dung lượng (`<= 5MB` cho ảnh, `<= 10MB` cho PDF pháp lý), kiểm tra **Magic Bytes** thực tế (chỉ cho phép `image/jpeg`, `image/png`, `image/webp`, `image/avif`, `application/pdf` — cấm `image/svg+xml` từ người dùng), đổi tên file thành UUIDv4 ngẫu nhiên, lưu giấy tờ đối tác vào **Private Bucket** (chỉ truy cập qua pre-signed URL ngắn hạn có kiểm tra RBAC). | `tests/security/xss-csp-and-upload.test.ts`, `tests/qa_baseline_runner.py` (`QA-SEC-02`, `QA-SEC-03`) |
| **6** | **Outbound Integrations & SSRF** | - Lợi dụng URL ảnh đại diện, webhook callback hoặc API bản đồ/thời tiết để ép server gửi request tới mạng nội bộ (`127.0.0.1`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) hoặc Cloud Metadata (`169.254.169.254`). | - Không cho phép client truyền URL tùy ý để server fetch.<br/>- Mọi outbound HTTP adapter (Payment, Email, Map tiles, Weather) chỉ được gọi tới danh sách domain cố định trong **Outbound Allowlist** đã cấu hình qua biến môi trường, có DNS resolution guard chặn dải IP private/loopback/link-local và timeout cứng (`<= 3000ms`). | `tests/security/ssrf-outbound-guard.test.ts` |
| **7** | **PII Logging, Data Privacy & Retention Compliance (`NFR-08`)** | - Lộ mật khẩu, session token, CCCD/Hộ chiếu, số điện thoại hoặc email khách hàng trong application logs / error traces.<br/>- Gộp chung điều khoản đặt tour với đồng ý nhận quảng cáo.<br/>- Không có cơ chế cho khách yêu cầu xuất hoặc xóa/ẩn danh tài khoản. | - Bộ lọc **PII Redaction Middleware** tự động che (`[REDACTED]`) mọi khóa nhạy cảm trước khi ghi structured log.<br/>- Tách biệt hoàn toàn checkbox bắt buộc `"Đồng ý điều kiện an toàn & chính sách hoàn hủy"` và checkbox tùy chọn `"Nhận bản tin ưu đãi (Marketing Consent)"` (mặc định không tích sẵn).<br/>- Cung cấp API `GET /api/v1/me/privacy-export` và `POST /api/v1/me/delete-request` (xóa/ẩn danh PII trong `users`/`profiles`, giữ lại mã giao dịch tài chính đã ẩn danh theo quy định kế toán). | `tests/security/privacy-pii-redaction.test.ts` |

---

### 3.2. Danh Mục Kiểm Tra Bảo Mật Tự Động & Thủ Công Trước Khi Mở Cổng Phát Hành (`PG-09` Checklist)

Để đạt cổng **`PG-09 (Security Review)`** và **`QG-D`**, toàn bộ 21 hạng mục dưới đây phải đạt trạng thái `PASS` (và `0` lỗi mức `Critical P0` hoặc `High P1`):

| Mã Kiểm Định | Hạng mục OWASP ASVS Level 2 & Privacy | Phương pháp Xác minh (Automated / Manual) | Lệnh Kiểm chứng / File Test | Tiêu chí Chặn Phát hành (Release Blocker) | Trạng thái Baseline (`9c3cf16`) |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **ASVS-01** | **Secret Scanning & Git Hygiene** | Tự động quét lịch sử Git & working tree tìm khóa bí mật, `.env`, private key. | `python tests/qa_baseline_runner.py` (`QA-SEC-01`) | Phát hiện bất kỳ secret thật nào trong repo hoặc thiếu `.gitignore` (`BUG-DEVOPS-009`). | `PASS` (Repo sạch; cần thêm `.gitignore`) |
| **ASVS-02** | **DOM & Stored XSS Prevention** | Quét SAST tìm `innerHTML` / `dangerouslySetInnerHTML` + Test payload XSS trên mọi form. | `python tests/qa_baseline_runner.py` (`QA-SEC-02`) & `tests/security/xss-csp-and-upload.test.ts` | Dữ liệu người dùng gán trực tiếp vào `innerHTML` (như `BUG-SEC-001` tại `index_bottom.html:2877`). | **`FAIL` (`BUG-SEC-001` trên prototype)** |
| **ASVS-03** | **Third-Party Script & CDN Integrity** | Kiểm tra không nạp script runtime bên ngoài không có SRI hoặc phụ thuộc ảnh mẫu ngoài. | `python tests/qa_baseline_runner.py` (`QA-SEC-03`) | Dùng `cdn.tailwindcss.com` lúc runtime hoặc hardcode ảnh Unsplash (`BUG-SEC-004`). | **`FAIL` (`BUG-SEC-004` trên prototype)** |
| **ASVS-04** | **Server-Side VND Pricing & Zero Client Trust** | Kiểm tra API báo giá và tạo đơn bỏ qua giá từ client, chỉ dùng `BIGINT` VND từ DB. | `tests/unit/domain/pricing-vnd.test.ts` | Tính giá bằng float/USD ở client hoặc tin giá do client gửi lên (`BUG-BIZ-002`). | **`FAIL` (`BUG-BIZ-002` trên prototype)** |
| **ASVS-05** | **Password Hashing & Credential Policy** | Kiểm tra Argon2id/bcrypt cost $\ge 12$, chống lộ tài khoản khi login/reset. | `tests/security/authn-mfa-and-session.test.ts` | Lưu mật khẩu dạng rõ/MD5/SHA1 hoặc trả lỗi phân biệt `"Email không tồn tại"`. | `PENDING_PHASE_07` |
| **ASVS-06** | **Admin & Super Admin Mandatory MFA** | Kiểm tra `ADMIN`/`SUPER_ADMIN` chưa xác thực TOTP bị chặn `403 ADMIN_MFA_REQUIRED`. | `tests/security/tc12-rbac-admin-and-customer-idor.test.ts` | Admin truy cập được `/api/v1/admin/*` mà không cần bước xác thực MFA. | `PENDING_PHASE_07` |
| **ASVS-07** | **Session Security & Revocation** | Kiểm tra cờ cookie `HttpOnly`, `Secure`, `SameSite`, hết hạn và thu hồi khi đổi mật khẩu/logout. | `tests/security/authn-mfa-and-session.test.ts` | Token lưu trong `localStorage` dễ bị XSS đọc hoặc session vẫn sống sau khi logout/revoke. | `PENDING_PHASE_07` |
| **ASVS-08** | **6-Role RBAC Deny-by-Default Matrix** | Chạy ma trận 6 vai trò $\times$ toàn bộ endpoints `/api/v1/*` và 26 routes. | `tests/security/tc12-rbac-admin-and-customer-idor.test.ts` | Bất kỳ endpoint quản trị hoặc nội bộ nào cho phép `GUEST`/`CUSTOMER`/`PARTNER` truy cập. | `PENDING_PHASE_07` |
| **ASVS-09** | **Customer Object-Level Authorization (IDOR)** | Kiểm tra `Customer A` không thể đọc, tải vé QR hoặc hủy đơn của `Customer B`. | `tests/security/tc12-rbac-admin-and-customer-idor.test.ts` | Trả về HTTP `200` khi truy cập đơn hàng không thuộc `actor.id`. | `PENDING_PHASE_07` |
| **ASVS-10** | **Partner Multi-Tenant Isolation (`TC-11`)** | Kiểm tra `Partner A` không thể đọc/sửa tour, lịch, đơn, đối soát của `Partner B`. | `tests/security/tc11-partner-tenant-isolation.test.ts` | Rò rỉ dữ liệu liên đối tác hoặc cho phép ghi đè `partner_id` qua mass assignment. | `PENDING_PHASE_07` |
| **ASVS-11** | **Runtime Schema Validation (Zod Boundary)** | Fuzzing payload sai kiểu, thiếu trường, chuỗi quá dài, số âm vào mọi endpoint POST/PATCH. | `tests/contract/api-boundary-validation.test.ts` | Endpoint nhận dữ liệu không qua Zod schema hoặc trả về `500` thay vì `400`/`422`. | `PENDING_PHASE_07` |
| **ASVS-12** | **SQL Injection Prevention** | Rà soát chỉ dùng Django ORM parameterized queries; cấm `$queryRawUnsafe` nối chuỗi. | `tests/security/sqli-parameterization.test.ts` | Có bất kỳ vị trí nào nối chuỗi trực tiếp vào câu lệnh SQL. | `PENDING_PHASE_07` |
| **ASVS-13** | **CSRF Protection on State-Changing Routes** | Kiểm tra CSRF token hoặc `Origin`/`Referer` strict check + `SameSite` cookie trên mọi POST/PATCH/DELETE. | `tests/security/csrf-origin-guard.test.ts` | Chấp nhận mutation request từ cross-origin domain lạ khi dùng cookie auth. | `PENDING_PHASE_07` |
| **ASVS-14** | **Payment Webhook HMAC & Replay Defense** | Kiểm tra chữ ký HMAC-SHA256 trên raw body, timestamp window và `UNIQUE(provider_event_id)`. | `tests/integration/payment/tc06-webhook-idempotency.test.ts` & `webhook-hmac-forgery.test.ts` | Chấp nhận webhook sai chữ ký, xử lý trùng sự kiện hoặc tự cấp chỗ khi lệch số tiền. | `PENDING_PHASE_07` |
| **ASVS-15** | **Rate Limiting & Anti-Automation** | Kiểm tra ngưỡng `429 Too Many Requests` trên `/auth/*`, `/bookings/holds`, `/search`, `/support/tickets`. | `tests/security/rate-limiting-tiers.test.ts` | Không giới hạn tốc độ dẫn tới brute-force hoặc làm cạn kiệt tồn chỗ. | `PENDING_PHASE_07` |
| **ASVS-16** | **HTTP Security Headers (CSP, HSTS, Frame)** | Kiểm tra headers `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`. | `tests/security/http-security-headers.test.ts` | Thiếu CSP/HSTS hoặc cho phép nhúng trang thanh toán/admin vào `<iframe>` ngoài. | `PENDING_PHASE_07` |
| **ASVS-17** | **Secure File Upload & Private Storage** | Kiểm tra giới hạn size, magic bytes, đổi tên UUID, cấm SVG/script, private storage cho hồ sơ đối tác. | `tests/security/xss-csp-and-upload.test.ts` | Cho phép upload file thực thi/SVG hoặc mở công khai giấy phép kinh doanh/CCCD đối tác. | `PENDING_PHASE_07` |
| **ASVS-18** | **SSRF Outbound Allowlist Guard** | Kiểm tra outbound adapter chặn `127.0.0.1`, `169.254.169.254` và các dải RFC1918. | `tests/security/ssrf-outbound-guard.test.ts` | Server fetch URL bất kỳ do người dùng cung cấp. | `PENDING_PHASE_07` |
| **ASVS-19** | **Immutable Audit Logging (`FR-41`)** | Kiểm tra mọi thao tác nhạy cảm ghi `audit_logs` kèm `actor_id`, `role`, `target_id`, `correlation_id` và cấm sửa/xóa. | `tests/integration/db/outbox-and-audit.test.ts` | Thao tác duyệt hoàn tiền, đổi giá, hủy lịch hoặc lỗi truy cập `403` không được ghi audit. | `PENDING_PHASE_07` |
| **ASVS-20** | **PII Redaction & Zero PAN/CVV Storage** | Kiểm tra log output không chứa password, token, CCCD, SĐT, email đầy đủ; không lưu thẻ PAN/CVV. | `tests/security/privacy-pii-redaction.test.ts` | Xuất hiện plaintext password/token/PII trong log hoặc nhận số thẻ tín dụng qua server. | `PENDING_PHASE_07` |
| **ASVS-21** | **Privacy Consent Separation & Deletion Flow** | Kiểm tra tách biệt consent marketing, trang `/policies` thật và API yêu cầu xuất/xóa dữ liệu cá nhân. | `tests/e2e/privacy-consent-and-deletion.spec.ts` | Gộp consent bắt buộc với quảng cáo hoặc nút `Privacy Policy` chỉ hiện toast giả (`BUG-UI-006`). | **`FAIL` (`BUG-UI-006` trên prototype)** |

---

## PHẦN 4 — KẾ HOẠCH KIỂM THỬ CHỊU TẢI STAGING (`1.000 CCU` TẢI CHUẨN & `2.000 CCU` SPIKE — SRS SECTION 16 & RULE 06)

### 4.1. Nguyên Tắc Cấp Phép & Rào Chắn An Toàn Tuyệt Đối (Safety Guardrails)

Tuân thủ nghiêm ngặt `.agents/rules/06-performance-scale.md` và skill `load-testing`:
1. **Chỉ chạy trên Môi trường Staging Cô lập Được Cấp Phép**:
   - Kịch bản k6 tại [`scripts/load-test/healing-tourism-staging.k6.js`](../../scripts/load-test/healing-tourism-staging.k6.js) bắt buộc kiểm tra biến môi trường `AUTHORIZED_STAGING_RUN === 'true'` trong hàm `setup()`. Nếu không có cờ này, kịch bản tự động `fail()` ngay lập tức trước khi gửi bất kỳ gói tin nào.
   - Danh sách chặn cứng (`FORBIDDEN_HOSTS`): Tự động hủy kịch bản nếu `STAGING_BASE_URL` chứa `healingtourism.vn`, `www.healingtourism.vn`, `github.com`, `unsplash.com`, `tailwindcss.com`, `googleapis.com` hoặc bất kỳ dịch vụ bên thứ ba nào.
2. **Cô lập Tích hợp Ngoài & Dữ liệu**:
   - Chỉ sử dụng bộ dữ liệu tổng hợp (`Synthetic Staging Seed`: `500` tours, `5.000` lịch khởi hành, `10.000` tài khoản khách hàng ảo `usr_load_00001`..`usr_load_10000`).
   - Toàn bộ thanh toán trỏ vào **Payment Sandbox Stub** nội bộ và toàn bộ email giao dịch trỏ vào **Email Sink (Mailpit/Inbucket)** nội bộ; tắt hoàn toàn việc gửi email/SMS ra internet trong suốt khung giờ bắn tải.

---

### 4.2. Mô Hình Công Suất & Phân Bổ Workload (`70% / 20% / 8% / 2%`)

- **Định nghĩa `CCU` (Concurrent Active Users)**: Số lượng phiên người dùng ảo (`Virtual Users - VUs`) đang hoạt động đồng thời trên hệ thống với thời gian suy nghĩ thực tế (`Think Time` phân phối đều từ `5 giây` đến `12 giây`, trung bình $T_{\text{think}} = 8.5\text{s}$, thời gian xử lý trung bình $T_{\text{req}} \approx 0.25\text{s}$, chu kỳ mỗi vòng lặp $T_{\text{cycle}} \approx 8.75\text{s}$).
- **Lưu lượng thông qua dự kiến (Estimated Throughput — RPS)**:
  - Tại tải chuẩn **`1.000 CCU`**: $\text{RPS} \approx \frac{1.000}{8.75} \approx \mathbf{115 - 140\text{ req/s}}$ (đỉnh ngắn hạn `200 req/s`).
  - Tại tải đột biến **`2.000 CCU` (Spike)**: $\text{RPS} \approx \frac{2.000}{8.75} \approx \mathbf{230 - 280\text{ req/s}}$ (đỉnh ngắn hạn `400 req/s`).

| Nhóm Hành Trình (Workload Group) | Tỷ trọng (%) | RPS tại `1.000 CCU` | RPS tại `2.000 Spike` | Endpoints Mục tiêu & Đặc tính Kỹ thuật |
| :--- | :---: | :---: | :---: | :--- |
| **1. Catalog Browsing & Search** | **70%** | `~85 req/s` | `~170 req/s` | `GET /api/v1/tours`, `GET /api/v1/tours/search?destination=...&activity=...`, `GET /api/v1/destinations`, `GET /api/v1/activities`. Tận dụng Public Cache / Read-optimized composite indexes. |
| **2. Tour Detail & Departure Availability** | **20%** | `~25 req/s` | `~50 req/s` | `GET /api/v1/tours/{slug}`, `GET /api/v1/tours/{slug}/departures`, `GET /api/v1/tours/{slug}/reviews`. Truy vấn tồn chỗ thời gian thực (`max_capacity - confirmed_seats - active_hold_seats`). |
| **3. Atomic Booking Hold & Customer Portal** | **8%** | `~10 req/s` | `~20 req/s` | `POST /api/v1/bookings/holds` (kèm `Idempotency-Key` duy nhất), `GET /api/v1/me/bookings`. Giao dịch ACID khóa dòng `SELECT ... FOR UPDATE` trên pool lịch khởi hành tổng hợp. |
| **4. Payment Sandbox Intent & HMAC Webhook** | **2%** | `~2.5 req/s` | `~5 req/s` | `POST /api/v1/payments/intents`, `POST /api/v1/webhooks/payment/sandbox` (kèm chữ ký `X-Sandbox-Signature` HMAC-SHA256 hợp lệ và `provider_event_id` duy nhất). |

---

### 4.3. Thiết Kế 4 Chế Độ Chạy Kịch Bản k6 (`scripts/load-test/healing-tourism-staging.k6.js`)

Kịch bản k6 đã được thiết lập tại [`scripts/load-test/healing-tourism-staging.k6.js`](../../scripts/load-test/healing-tourism-staging.k6.js) với 4 hồ sơ tải (`LOAD_PROFILE`) chạy theo thứ tự an toàn tăng dần:

1. **Hồ sơ 1 — `smoke` (`10 VUs` trong `1 phút`)**:
   - Kiểm tra hệ thống hoạt động thông suốt với `0%` lỗi trước khi tăng tải.
   - Lệnh chạy:
     ```powershell
     k6 run -e AUTHORIZED_STAGING_RUN=true -e STAGING_BASE_URL=http://127.0.0.1:3000 -e LOAD_PROFILE=smoke scripts/load-test/healing-tourism-staging.k6.js
     ```
2. **Hồ sơ 2 — `load_1000` (Tải chuẩn `1.000 CCU` — Tổng thời gian `30 phút`)**:
   - Bậc thang tăng tải (Ramp-up): `10 VUs` $\xrightarrow{2m}$ `100 VUs` $\xrightarrow{3m}$ `250 VUs` $\xrightarrow{3m}$ `500 VUs` $\xrightarrow{5m}$ `1.000 VUs`.
   - Duy trì tải đỉnh chuẩn (Steady State): Giữ `1.000 VUs` liên tục trong **`15 phút`**.
   - Hạ tải an toàn (Ramp-down): `1.000 VUs` $\xrightarrow{2m}$ `0 VUs`.
   - Lệnh chạy:
     ```powershell
     k6 run -e AUTHORIZED_STAGING_RUN=true -e STAGING_BASE_URL=https://staging.internal.healingtourism.test -e LOAD_PROFILE=load_1000 --out json=artifacts/k6-load-1000-report.json scripts/load-test/healing-tourism-staging.k6.js
     ```
3. **Hồ sơ 3 — `spike_2000` (Tải đột biến `2.000 CCU` — Chỉ chạy sau khi `load_1000` đạt `PASS`)**:
   - Tăng từ `100 VUs` lên `1.000 VUs` (`2m`), sau đó **tăng vọt lên `2.000 VUs` trong `1 phút`**, giữ ở `2.000 VUs` trong `3 phút`, hạ về `1.000 VUs` (`2m`) để đo khả năng tự phục hồi (Self-Recovery) của PgBouncer connection pool và worker queue, rồi hạ về `0 VUs` (`2m`).
   - Lệnh chạy:
     ```powershell
     k6 run -e AUTHORIZED_STAGING_RUN=true -e STAGING_BASE_URL=https://staging.internal.healingtourism.test -e LOAD_PROFILE=spike_2000 --out json=artifacts/k6-spike-2000-report.json scripts/load-test/healing-tourism-staging.k6.js
     ```
4. **Hồ sơ 4 — `last_seat_race` (Flash-Sale Contention — `50 VUs` tranh 1 ghế cuối cùng `TC-03`)**:
   - Sử dụng `per-vu-iterations` (`50 VUs`, mỗi VU bắn đúng `1` request đồng thời vào `departureId: "dep-staging-last-1-seat"`).
   - Lệnh chạy:
     ```powershell
     k6 run -e AUTHORIZED_STAGING_RUN=true -e STAGING_BASE_URL=https://staging.internal.healingtourism.test -e LOAD_PROFILE=last_seat_race scripts/load-test/healing-tourism-staging.k6.js
     ```

---

### 4.4. Ngưỡng Nghiệm Thu SLO (`PG-10` / `QG-F`), Điều Kiện Dừng Khẩn Cấp (Abort Thresholds) & Đối Soát Sau Bắn Tải

| Chỉ số Đo lường (Metric) | Tên Metric trong k6 / DB | Ngưỡng Nghiệm thu tại `1.000 CCU` (`PG-10`) | Ngưỡng Nghiệm thu tại `2.000 Spike` | Điều kiện Dừng Khẩn cấp (Auto-Abort) |
| :--- | :--- | :--- | :--- | :--- |
| **Độ trễ Đọc (Catalog / Search / Detail)** | `healing_read_api_duration_ms` | **`p(95) <= 300ms`** (`p(99) <= 600ms`) | `p(95) <= 600ms`, tự phục hồi về `<= 300ms` sau spike | `p(95) > 2500ms` kéo dài quá 60s |
| **Độ trễ Giữ chỗ Nội bộ (Atomic Hold)** | `healing_booking_hold_duration_ms` | **`p(95) <= 800ms`** (`p(99) <= 1500ms`) | `p(95) <= 1500ms`, không deadlock DB | `p(95) > 4000ms` kéo dài quá 60s |
| **Tỷ lệ Lỗi Hệ thống (`5xx` & Timeout)** | `healing_system_5xx_rate` | **`rate < 0.5%`** (`< 0.005`) | `rate < 1.0%`, phục hồi về `0%` sau spike | **`rate >= 2.0%` (`0.02`) sau 30 giây (`abortOnFail: true`)** |
| **Sai lệch Tồn chỗ (Overbooking)** | `healing_oversell_anomalies` | **`count == 0`** (Tuyệt đối không oversell) | **`count == 0`** | **`count > 0` (Dừng ngay lập tức)** |
| **Trùng lặp Giao dịch Tài chính** | SQL Post-Load Audit | **`0` duplicate bookings / payments** | **`0` duplicate bookings / payments** | Phát hiện bất kỳ `provider_event_id` trùng nào |
| **Phản hồi Hết chỗ Hợp lệ (`409 Sold Out`)** | `healing_intentional_409_sold_out` | Tách riêng khỏi lỗi `5xx`; khớp với số request vượt `max_capacity` | Tách riêng khỏi lỗi `5xx` | Không tính là lỗi hệ thống |

**3 Truy vấn SQL Đối soát Toàn vẹn Bắt buộc Chạy Ngay Sau Khi Kết thúc Bắn tải k6**:
```sql
-- 1. Kiểm tra Bất biến Không Overbooking (INV-03): Phải trả về 0 dòng
SELECT id, max_capacity, confirmed_seats, active_hold_seats
FROM tour_departures
WHERE confirmed_seats < 0
   OR active_hold_seats < 0
   OR (confirmed_seats + active_hold_seats) > max_capacity;

-- 2. Đối soát Số ghế Đang Giữ và Đã Xác nhận với Bảng Chi tiết: Phải trả về 0 dòng sai lệch
SELECT d.id,
       d.confirmed_seats,
       COALESCE(b.actual_confirmed_seats, 0) AS expected_confirmed,
       d.active_hold_seats,
       COALESCE(h.actual_active_hold_seats, 0) AS expected_active_holds
FROM tour_departures d
LEFT JOIN (
    SELECT departure_id, SUM(seat_count) AS actual_confirmed_seats
    FROM bookings
    WHERE status = 'CONFIRMED'
    GROUP BY departure_id
) b ON b.departure_id = d.id
LEFT JOIN (
    SELECT departure_id, SUM(seat_count) AS actual_active_hold_seats
    FROM inventory_holds
    WHERE status = 'ACTIVE'
    GROUP BY departure_id
) h ON h.departure_id = d.id
WHERE d.confirmed_seats <> COALESCE(b.actual_confirmed_seats, 0)
   OR d.active_hold_seats <> COALESCE(h.actual_active_hold_seats, 0);

-- 3. Kiểm tra Không Xử lý Trùng Idempotency-Key hoặc Webhook Event (INV-05): Phải trả về 0 dòng
SELECT provider, provider_event_id, COUNT(*)
FROM payments
WHERE provider_event_id IS NOT NULL
GROUP BY provider, provider_event_id
HAVING COUNT(*) > 1;
```

---

## PHẦN 5 — CI/CD QUALITY GATE PIPELINE, OBSERVABILITY (RED METRICS & SLO ALERTS) & DIỄN TẬP BACKUP/RESTORE DRILL (`RPO <= 15M`, `RTO <= 60M`)

### 5.1. Thiết Kế Pipeline CI/CD Chuẩn Hóa (`.github/workflows/ci.yml` — Gate `PG-06` & `QG-B`)

Theo `.agents/rules/07-testing-release.md`, `.agents/rules/08-devops-reliability.md` và skill `ci-cd-release`, pipeline GitHub Actions được thiết kế với quyền tối thiểu (`permissions: contents: read`), cấm expose secrets cho Pull Request từ fork không tin cậy và thực thi tuần tự 5 chốt chặn:

```mermaid
flowchart LR
    S1["Stage 1: Hygiene & Secret Scan\n(qa_baseline_runner.py + INV-09 + Gitleaks)"]
    S2["Stage 2: Reproducible Build & Static Gate\n(npm ci + ESLint + tsc --noEmit strict)"]
    S3["Stage 3: DB Migration & Integration Gate\n(Postgres 16 + Django ORM Migrate + Unit + TC-01..TC-18)"]
    S4["Stage 4: Security & ASVS L2 Gate\n(npm audit + Negative RBAC & Tenant Isolation)"]
    S5["Stage 5: ReactJS (Vite + React Router) & Django 5.2 LTS Build & Playwright E2E\n(26 Pages + axe-core WCAG 2.2 AA + 5 Viewports)"]

    S1 --> S2 --> S3 --> S4 --> S5
```

| Stage | Tên Job trong `.github/workflows/ci.yml` | Các lệnh thực thi chính xác | Điều kiện Đạt (Pass Criteria) |
| :---: | :--- | :--- | :--- |
| **1** | `stage1_hygiene_and_prototype_guard` | `python tests/qa_baseline_runner.py` | Exit code `0` cho `QA-GOV-01` (10 Rules, 23+ Skills, 8 Agents), `QA-GOV-02` (11/11 file Golden Prototype nguyên vẹn — `INV-09`), `QA-SEC-01` (`0` secret bị lộ). |
| **2** | `stage2_lint_and_typecheck` | `npm ci` $\rightarrow$ `npm run lint` $\rightarrow$ `npm run typecheck` (`tsc --noEmit`) | Cài đặt 100% từ lockfile; `0` lỗi ESLint; `0` lỗi TypeScript (`strict: true`). |
| **3** | `stage3_unit_and_db_integration` | Khởi tạo service `postgres:16-alpine` $\rightarrow$ `npx prisma migrate deploy` $\rightarrow$ `npm run test:unit` $\rightarrow$ `npm run test:integration` $\rightarrow$ `npm run test:concurrency` | Migration dry-run thành công trên DB sạch; 100% Unit Tests và kịch bản `TC-01`..`TC-18` (bao gồm `TC-03` 50-request last-seat race) đạt `PASS` (exit code `0`). |
| **4** | `stage4_security_and_dependency_audit` | `npm audit --audit-level=high` $\rightarrow$ `npm run test:security` | `0` lỗ hổng thư viện mức `High`/`Critical` chưa vá; 100% bài test âm tính RBAC & Cross-Tenant IDOR (`TC-11`, `TC-12`) đạt `PASS`. |
| **5** | `stage5_build_and_playwright_e2e` | `npm run build` $\rightarrow$ `npx playwright test` | Build production thành công; E2E critical path, `axe-core` WCAG 2.2 AA và kiểm tra không tràn ngang ở 5 breakpoints (`360px`..`1440px`) đạt `PASS`. |

---

### 5.2. Hệ Thống Quan Sát (Observability: Structured Logs, RED Metrics & SLO Alerts)

#### 5.2.1. Structured JSON Logging & PII Redaction Denylist
- Mọi HTTP request và background worker job đều mang một mã định danh **`correlation_id`** (`X-Correlation-ID`, chuẩn UUIDv4) được truyền xuyên suốt từ Edge Middleware $\rightarrow$ Route Handler $\rightarrow$ Use Case $\rightarrow$ Django ORM Query $\rightarrow$ Outbox Event $\rightarrow$ Audit Log.
- **Quy tắc Lọc bỏ Dữ liệu Nhạy cảm (PII & Secret Redaction)**: Logger tự động thay thế giá trị của các trường sau bằng `"[REDACTED]"` ở mọi độ sâu của object JSON trước khi xuất ra stdout:
  - `password`, `passwordHash`, `newPassword`, `currentPassword`
  - `token`, `accessToken`, `refreshToken`, `sessionToken`, `mfaSecret`, `totpCode`, `authorization`, `cookie`, `set-cookie`
  - `webhookSignature`, `apiKey`, `secret`
  - `idNumber`, `cccd`, `passportNumber`, `phone`, `guardianPhone`, `email` (chỉ cho phép log dạng che một phần `u***@domain.com` hoặc SHA-256 hash ngắn khi cần điều tra sự cố).

#### 5.2.2. RED Metrics, Saturation Metrics & Ma trận Cảnh báo SLO
- **Mục tiêu SLO (Service Level Objectives)**:
  - **Độ sẵn sàng (Monthly Availability SLO)**: `99.9%` trong cửa sổ 30 ngày cho luồng Khám phá Tour và Đặt chỗ/Thanh toán (ngân sách lỗi `Error Budget` tối đa `43.2 phút/tháng`).
  - **Độ trễ (Latency SLO)**: `95%` request đọc catalog/search `<= 300ms`; `95%` request giữ chỗ nội bộ `<= 800ms`.
- **Health & Readiness Probes (Không lộ thông tin cấu hình nội bộ)**:
  - `GET /api/v1/health/live`: Kiểm tra tiến trình Node.js phản hồi (`HTTP 200 {"status": "UP"}`).
  - `GET /api/v1/health/ready`: Thực hiện `SELECT 1` với timeout `1000ms` vào PostgreSQL (`HTTP 200 {"status": "READY"}` hoặc `HTTP 503 {"status": "NOT_READY"}`).

| Mã Cảnh báo | Tên Cảnh báo (Alert Name) | Biểu thức Điều kiện Kích hoạt (Trigger Condition) | Mức độ | Hành động Ứng phó Tức thì (Runbook Action) |
| :---: | :--- | :--- | :---: | :--- |
| **ALT-P0-01** | **SLO Fast Burn / High 5xx Error Rate** | Tỷ lệ lỗi `5xx` trên toàn hệ thống hoặc trên `/api/v1/bookings/*` `> 1.0%` liên tục trong `5 phút`. | **Critical (`P0`)** | Kích hoạt **Runbook RB-01**: Kiểm tra commit vừa deploy, kiểm tra trạng thái DB; nếu do bản phát hành mới thì rollback image ngay trong `< 3 phút`. |
| **ALT-P0-02** | **Oversell Anomaly Detected (`INV-03`)** | Metric `healing_oversell_anomalies > 0` hoặc truy vấn đối soát phát hiện `confirmed_seats + active_hold_seats > max_capacity`. | **Critical (`P0`)** | Kích hoạt **Runbook RB-04**: Khóa tạm thời (`Circuit Breaker`) việc tạo hold mới trên lịch khởi hành bị ảnh hưởng, bảo toàn log và thông báo Tech Lead/QA kiểm tra giao dịch ngay. |
| **ALT-P0-03** | **Payment Exception Reconcile Queue** | Xuất hiện đơn hàng mới chuyển sang `status = 'EXCEPTION_RECONCILE'` (do thanh toán muộn `TC-08` hoặc lệch số tiền `TC-07`). | **Critical (`P0`)** | Kích hoạt **Runbook RB-02**: Cảnh báo tới Dashboard Vận hành để `STAFF`/`ADMIN` liên hệ khách hàng đổi lịch khởi hành hoặc phê duyệt hoàn tiền trong vòng `< 30 phút`. |
| **ALT-P0-04** | **PostgreSQL Connection Pool Saturation** | Tỷ lệ sử dụng PgBouncer / Django ORM connection pool `> 85%` hoặc số lượng `lock_timeout` `> 5/phút`. | **Critical (`P0`)** | Kích hoạt **Runbook RB-03**: Bật chế độ Load Shedding cho các bot tìm kiếm, kiểm tra truy vấn chậm (`pg_stat_activity`) và thu hồi kết nối treo. |
| **ALT-P1-05** | **Hold Expiry & Outbox Worker Lag** | Có bản ghi `inventory_holds` quá hạn `expires_at < NOW() - INTERVAL '3 minutes'` chưa được thu hồi, hoặc `outbox_events` ở trạng thái `PENDING` quá `5 phút`. | **High (`P1`)** | Kiểm tra tiến trình worker cron/dispatcher, khởi động lại worker và chạy job thu hồi hold idempotent thủ công. |
| **ALT-P1-06** | **Read / Booking Latency SLO Breach** | `Read API P95 > 300ms` hoặc `Booking Hold API P95 > 800ms` kéo dài liên tục `10 phút`. | **High (`P1`)** | Kiểm tra cache hit ratio của catalog và chạy `EXPLAIN (ANALYZE, BUFFERS)` trên các truy vấn có độ trễ cao. |

---

### 5.3. Kế Hoạch Sao Lưu, Diễn Tập Khôi Phục Thảm Họa (`RPO <= 15m`, `RTO <= 60m`) & Incident Runbooks

#### 5.3.1. Kiến trúc Sao lưu Mã hóa (Encrypted Backup Architecture)
- **Mục tiêu Khôi phục (`NFR-07`, Rule 08)**:
  - **`RPO <= 15 phút` (Recovery Point Objective)**: Sử dụng PostgreSQL 16 **Continuous WAL Archiving (Point-in-Time Recovery — PITR)** đẩy WAL segments mã hóa AES-256 sang Object Storage cô lập mỗi `60–300 giây`, kết hợp snapshot toàn phần (Full Base Backup) tự động mỗi `24 giờ` và snapshot trước mỗi lần chạy migration (`Pre-Migration Snapshot`).
  - **`RTO <= 60 phút` (Recovery Time Objective)**: Khôi phục cụm PostgreSQL từ Base Backup + replay WAL logs tới thời điểm mục tiêu (`<= 35 phút`), chạy bộ truy vấn kiểm chứng toàn vẹn dữ liệu (`<= 10 phút`), khởi chạy lại stateless application containers và kiểm tra `/api/v1/health/ready` (`<= 15 phút`).
- **Chính sách Lưu trữ (Retention Policy)**: Giữ PITR WAL logs trong `14 ngày`, Daily Snapshots trong `30 ngày` và Monthly Financial Snapshots trong `365 ngày` ở vùng lưu trữ khóa quyền xóa (`Object Lock / Immutable Backup Bucket`).

#### 5.3.2. Quy trình 6 Bước Diễn tập Khôi phục Thực nghiệm (Backup & Restore Drill Procedure — Gate `PG-11` / `QG-F`)
> **Nguyên tắc bắt buộc**: Không bao giờ tuyên bố đạt `RPO <= 15m` / `RTO <= 60m` nếu chưa chạy diễn tập thực tế ở Phase 11 (`TASK-1101`), và **tuyệt đối không ghi đè lên database đang vận hành** trong quá trình diễn tập.

1. **Bước 1 — Ghi mốc Thời gian & Dữ liệu Chuẩn Trước Thảm họa ($T_0$)**:
   - Trên môi trường Staging, tạo một giao dịch đặt tour và thanh toán mẫu (`booking_code = 'HT-DR-DRILL-001'`), ghi lại timestamp UTC chính xác $T_0$, tổng số đơn `CONFIRMED`, tổng `paid_amount_vnd` và mã băm SHA-256 của bảng `audit_logs`.
2. **Bước 2 — Kích hoạt Khôi phục sang Instance Cô lập ($T_{\text{start}}$)**:
   - Bấm giờ bắt đầu diễn tập ($T_{\text{start}}$). Khởi tạo một instance PostgreSQL 16 mới hoàn toàn tách biệt (`staging-dr-restore-verify`) và nạp bản Base Backup gần nhất cùng WAL segments tới thời điểm mục tiêu $T_{\text{target}} = T_0$.
3. **Bước 3 — Kiểm chứng Toàn vẹn Dữ liệu & Đối soát Sổ cái ($T_{\text{verify}}$)**:
   - Chạy bộ 3 câu lệnh SQL đối soát tồn chỗ và tài chính (Mục 4.4) cùng kiểm tra sự tồn tại của đơn `'HT-DR-DRILL-001'` trên instance `staging-dr-restore-verify`:
     - Xác nhận `0` bản ghi vi phạm `confirmed_seats + active_hold_seats <= max_capacity`.
     - Xác nhận tổng `payments (SUCCEEDED)` trừ tổng `refunds (PROCESSED)` khớp 100% với `SUM(bookings.paid_amount_vnd - bookings.refunded_amount_vnd)`.
     - Xác nhận bảng `audit_logs` nguyên vẹn, không mất bản ghi.
4. **Bước 4 — Kết nối Stateless App & Smoke Test ($T_{\text{ready}}$)**:
   - Trỏ một instance ứng dụng staging cô lập vào `staging-dr-restore-verify`, xác minh `GET /api/v1/health/ready` trả về `200 OK` và chạy bài test Smoke E2E đọc danh mục + tra cứu đơn `'HT-DR-DRILL-001'`.
5. **Bước 5 — Tính toán `Achieved RPO` & `Achieved RTO`**:
   - $\text{Achieved RPO} = T_0 - T_{\text{last\_recovered\_transaction\_utc}}$ (Yêu cầu: **$\le 15\text{ phút}$**).
   - $\text{Achieved RTO} = T_{\text{ready}} - T_{\text{start}}$ (Yêu cầu: **$\le 60\text{ phút}$**).
6. **Bước 6 — Dọn dẹp & Lưu Biên bản Bằng chứng**:
   - Hủy instance tạm `staging-dr-restore-verify` sau khi đã xuất log kết quả, thời gian đo thực tế và exit code `0` vào báo cáo nghiệm thu `PG-11`.

#### 5.3.3. Tóm tắt 5 Runbook Ứng Phó Sự Cố Trọng Yếu (Operational Incident Runbooks)
1. **`RB-01` — Sự cố Tăng vọt Lỗi `5xx` hoặc Lỗi Sau Phát hành**: Đóng băng mọi thay đổi mới (Change Freeze), chuyển lưu lượng về container image của commit ổn định liền trước (Stateless Rollback `< 3 phút`), kiểm tra tương thích schema (nhờ Expand/Contract migration nên code cũ vẫn chạy an toàn trên DB đã chạy bước Expand).
2. **`RB-02` — Cổng Thanh toán Chập chờn hoặc Webhook Tới Trễ**: Giữ nguyên trạng thái đơn hoặc đưa các webhook thanh toán thành công sau khi hết hạn hold vào hàng đợi `EXCEPTION_RECONCILE`; hiển thị thông báo trung thực cho khách tại `/payment` và `/my-bookings/[id]`, tuyệt đối không tạo giao dịch giả lập hay ép `CONFIRMED` vượt sức chứa.
3. **`RB-03` — Quá tải Kết nối Cơ sở dữ liệu (DB Pool Saturation / Lock Contention)**: Kích hoạt Rate Limiter bậc cao trên Edge cho lưu lượng đọc/tìm kiếm không xác thực, giữ ưu tiên tài nguyên pool cho `/api/v1/bookings/holds` và `/api/v1/webhooks/payment/*`, ngắt các truy vấn đọc chạy quá `statement_timeout = 5000ms`.
4. **`RB-04` — Phát hiện Bất thường Tồn chỗ (Oversell Anomaly Freeze)**: Tự động chuyển lịch khởi hành bị ảnh hưởng sang trạng thái khóa đặt mới tạm thời (`HOLD_FROZEN_FOR_AUDIT`), xuất snapshot `tour_departures`, `inventory_holds`, `bookings` kèm `correlation_id` để đội ngũ kỹ thuật và vận hành đối soát.
5. **`RB-05` — Quy tắc Cấm Rollback Phá hủy Dữ liệu Tài chính**: Trong mọi tình huống rollback ứng dụng hoặc migration, **tuyệt đối cấm** chạy lệnh `DROP TABLE`, `TRUNCATE`, hoặc xóa bản ghi trên các bảng `bookings`, `booking_guests`, `inventory_holds`, `payments`, `refunds`, `outbox_events`, `audit_logs`. Mọi điều chỉnh sai sót tài chính phải thực hiện qua bút toán bù trừ (Compensating Transaction / Refund Record) có lưu vết kiểm toán.

---

### 5.4. Khung Kiểm Định Các Cổng Chất Lượng Giai Đoạn Thiết Kế (`PG-01` .. `PG-05` Readiness Verification)

Với việc hoàn tất tài liệu **`docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` (`TASK-0502`)**, `qa-security-devops` đã thiết lập đầy đủ bộ tiêu chí nghiệm thu độc lập để rà soát toàn bộ hồ sơ thiết kế của Phase 01 đến Phase 05:

| Gate ID | Tài liệu Mục tiêu Cần Rà soát | Tiêu chí Kiểm định Độc lập của `qa-security-devops` | Trạng thái Bộ Tiêu chí Kiểm định |
| :---: | :--- | :--- | :---: |
| **`PG-01`** | `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md` (`TASK-0101`) | Đối chiếu đủ 42 `FR`, 8 `NFR`, 23 Business Modules, ma trận RBAC 6 vai trò, quy tắc độ tuổi/giám hộ/an toàn Mục 13, kiểm kê PII và `Given/When/Then` cho `TC-01`..`TC-16`. | **READY_TO_VERIFY** |
| **`PG-02`** | `docs/architecture/SYSTEM_ARCHITECTURE.md` (`TASK-0201`) | Kiểm chứng ranh giới 8 modules Modular Monolith, máy trạng thái độc lập, luồng Atomic Hold + HMAC Webhook + Late Payment Reconcile, mô hình `1.000 CCU` / `2.000 Spike` và ranh giới bảo mật ASVS L2. | **READY_TO_VERIFY** |
| **`PG-03`** | `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md` (`TASK-0301`) | Kiểm chứng 28+ bảng PostgreSQL: `0` cột tiền dùng float (100% `BIGINT` VND), `TIMESTAMPTZ` UTC, `DATE` khởi hành, `CHECK` constraint tồn chỗ, `UNIQUE` idempotency/webhook và kế hoạch Expand/Contract migration. | **READY_TO_VERIFY** |
| **`PG-04`** | `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md` (`TASK-0401`) | Kiểm chứng Design Tokens đạt tương phản WCAG 2.2 AA, 20+ UI components, wireframes đủ 26 trang (`PAGE-01`..`PAGE-26`), 10 trạng thái UI, 5 breakpoints (`360px`..`1440px`), `noindex` cho private routes và bảo toàn 100% Golden Prototype (`INV-09`). | **READY_TO_VERIFY** |
| **`PG-05`** | `docs/api/API_CONTRACT_SPECIFICATION.md` (`TASK-0501`) | Kiểm chứng toàn bộ endpoints `/api/v1/*` cho 8 modules, chuẩn lỗi RFC 7807, phân trang có giới hạn, rate-limit tiers, `Idempotency-Key` fingerprint và giao thức xác minh chữ ký webhook HMAC-SHA256 trên raw body. | **READY_TO_VERIFY** |
