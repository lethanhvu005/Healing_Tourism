# Kế Hoạch DevOps, CI/CD, Observability, Sao Lưu Khôi Phục (DR) & Kỹ Thuật Hiệu Năng — Healing Tourism

> **Agent**: `qa-security-devops` | **Branch**: `main` | **Tested Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7` | **Ngày lập**: 2026-11-29

---

## 1. Kiến Trúc Môi Trường & Quản Lý Cấu Hình (Environments & Configuration)

Theo Mục 17 `SRS.docx` và `.agents/rules/08-devops-reliability.md`, hệ thống tách biệt hoàn toàn 3 môi trường:

| Môi trường | Mục đích | Cơ sở dữ liệu & Lưu trữ | Cổng thanh toán & Email | Quy tắc bảo mật & Kiểm thử |
| :--- | :--- | :--- | :--- | :--- |
| **Development (`dev`)** | Phát triển tính năng cục bộ theo từng Vertical Slice. | PostgreSQL 16 cục bộ (Docker) + Dữ liệu tổng hợp (Synthetic Seed). | Sandbox Mock / Local Email Sink (Mailpit/Inbucket). | Không dùng PII thật hoặc khóa API production. |
| **Staging (`staging`)** | Kiểm thử tích hợp, E2E, diễn tập Backup/Restore và bắn tải k6 (`1.000 CCU` / `2.000 Spike`). | Cụm PostgreSQL 16 cô lập + PgBouncer (`transaction` mode). | Cổng thanh toán **Sandbox** có xác minh chữ ký HMAC thật + Email Sink. | Chỉ chạy load test trong khung giờ được phê duyệt với `AUTHORIZED_STAGING_RUN=true`. |
| **Production (`prod`)** | Vận hành thương mại chính thức. | PostgreSQL 16 High-Availability + Point-in-Time Recovery (PITR) + Encrypted Backups. | Cổng thanh toán đã ký hợp đồng & đối soát tự động. | Bắt buộc có phê duyệt con người (Manual Approval Gate), MFA cho Admin, tuyệt đối cấm bắn tải vào `prod`. |

---

## 2. Thiết Kế Pipeline CI/CD Chuẩn Hóa (GitHub Actions Quality Gate)

Pipeline `.github/workflows/ci.yml` phải đảm bảo nguyên tắc **Least Privilege** (`permissions: contents: read`) và chặn merge nếu bất kỳ bước nào dưới đây thất bại:

1. **Stage 1 — Static & Hygiene Gate (`qa-baseline-and-secret-scan`)**:
   - Chạy `python tests/qa_baseline_runner.py` để kiểm tra tính toàn vẹn của Golden Prototype (`ADR-004`), quét secret (`QA-SEC-01`) và kiểm tra SAST/Accessibility cơ sở.
2. **Stage 2 — Reproducible Install, Lint & Typecheck (`code-quality-gate`)**:
   - Cài đặt dependencies từ lockfile (`npm ci` / `pnpm install --frozen-lockfile`).
   - Chạy `lint` (ESLint) và `typecheck` (`tsc --noEmit` với `strict: true`).
3. **Stage 3 — Unit, Contract & Integration Tests (`functional-and-db-gate`)**:
   - Khởi tạo dịch vụ PostgreSQL 16 tạm thời trong GitHub Actions service container.
   - Chạy `prisma migrate deploy` (migration dry-run) để xác minh schema 24 bảng và các ràng buộc `CHECK`.
   - Chạy toàn bộ Unit Tests, API Contract Tests và Integration/Concurrency Tests (`TC-01`..`TC-18`).
4. **Stage 4 — Dependency & Security Audit (`security-gate`)**:
   - Kiểm tra lỗ hổng thư viện và kiểm tra bộ test phân quyền âm tính (`Negative RBAC & Tenant Isolation`).
5. **Stage 5 — Production Build & E2E Smoke (`build-and-e2e-gate`)**:
   - Build ứng dụng và chạy Playwright E2E trên các luồng P0 (Tìm kiếm, Chi tiết tour, Giữ chỗ, Thanh toán Sandbox, Admin RBAC).

> **Lưu ý trung thực (Rule 07 & Section 10)**: Không tạo workflow giả luôn báo xanh (`exit 0` rỗng) khi ứng dụng chưa khởi tạo `package.json`. Ngay khi `T1-01` tạo `package.json` và `backend/apps/*/models.py`, `.github/workflows/ci.yml` sẽ kích hoạt đầy đủ 5 stages trên.

---

## 3. Hệ Thống Quan Sát (Observability: Logs, Metrics, Traces & Alerts)

### 3.1. Structured Logging & Bảo vệ Dữ liệu Nhạy cảm (PII Redaction)
- Mọi request đi qua `EdgeGuard` được gắn `X-Correlation-ID` (UUIDv4) xuyên suốt từ HTTP Request $\rightarrow$ Use Case $\rightarrow$ Django ORM Query $\rightarrow$ Outbox Worker.
- Định dạng log JSON chuẩn:
  ```json
  {
    "timestamp": "2026-11-29T14:20:00.000Z",
    "level": "INFO",
    "correlation_id": "req-9f8c7b6a-...",
    "module": "booking",
    "event": "INVENTORY_HOLD_CREATED",
    "departure_id": "dep_01J...",
    "booking_code": "HT-20261129-8841",
    "duration_ms": 14,
    "status_code": 201
  }
  ```
- **Danh sách trường bắt buộc lọc bỏ (Redact Denylist)**: `password`, `password_hash`, `token`, `access_token`, `refresh_token`, `authorization`, `cookie`, `secret`, `webhook_signature`, `cccd`, `passport_number`, `phone`, `email` (chỉ lưu hash hoặc mask khi cần debug sự cố được phép).

### 3.2. RED Metrics, Saturation & Cảnh Báo SLO (Alerting Matrix)
- **Mục tiêu SLO**: Độ sẵn sàng (Availability) `99.9%/tháng` cho luồng khám phá và đặt tour; `Read API P95 <= 300ms`; `Internal Booking API P95 <= 800ms`; `System 5xx Rate < 0.5%`.
- **Ngưỡng cảnh báo tự động (Actionable Alerts)**:
  1. **Critical (`P0` - Page On-Call ngay)**:
     - Tỷ lệ lỗi `5xx` trên `/api/v1/bookings/**` hoặc `/api/v1/webhooks/**` `> 1%` trong 5 phút liên tiếp.
     - Phát hiện bất kỳ bản ghi nào vi phạm `confirmed_seats + active_hold_seats > max_capacity` (`healing_oversell_anomalies > 0`).
     - Xuất hiện đơn hàng ở trạng thái `EXCEPTION_RECONCILE` (thanh toán muộn sau khi hết hạn hold hoặc lệch số tiền `TC-07`, `TC-17`).
     - DB Connection Pool saturation `> 85%` hoặc `lock_timeout` tăng đột biến.
  2. **Warning (`P1` - Kiểm tra trong 15 phút)**:
     - `Read API P95 > 300ms` hoặc `Booking Hold API P95 > 800ms` kéo dài 10 phút.
     - Độ trễ hàng đợi `outbox_events` (`PENDING` chưa gửi quá 5 phút) hoặc worker thu hồi `inventory_holds` bị trễ quá 2 chu kỳ.

---

## 4. Sao Lưu, Khôi Phục Thảm Họa & Rollback (Backup, DR & Incident Runbook)

### 4.1. Chiến lược Sao lưu & Mục tiêu RPO / RTO
- **Mục tiêu thiết kế**: `RPO <= 15 phút` ( thông qua Continuous WAL Archiving / Point-in-Time Recovery trên PostgreSQL 16), `RTO <= 60 phút` (khôi phục cụm DB + redeploy stateless app container).
- **Trạng thái kiểm chứng hiện tại**: **CHƯA ĐẠT / CHƯA DIỄN TẬP** (do hạ tầng DB staging chưa khởi tạo). Tuyệt đối không tuyên bố đạt RPO/RTO cho tới khi hoàn thành Restore Drill ở `T2-04` (`QG-F`).

### 4.2. Quy trình Diễn tập Khôi phục (Restore Drill Procedure cho `T2-04`)
1. Trích xuất bản備份 (encrypted snapshot + WAL logs) từ cụm Staging DB.
2. Khôi phục sang một instance PostgreSQL cô lập (`staging-dr-verify`) — **không bao giờ ghi đè trực tiếp lên DB đang chạy**.
3. Chạy script kiểm chứng toàn vẹn dữ liệu sau khôi phục:
   - Kiểm tra `confirmed_seats` trên `tour_departures` khớp 100% với tổng số khách của các đơn `CONFIRMED` trong `bookings`.
   - Kiểm tra tổng tiền `payments` (`SUCCEEDED`) trừ tổng tiền `refunds` (`PROCESSED`) khớp với sổ cái `transactions`.
   - Đo thời gian thực tế từ lúc bắt đầu khôi phục đến khi `/api/v1/health/ready` trả về `200 OK` để ghi nhận `Achieved RTO` và `Achieved RPO`.

### 4.3. Chiến lược Rollback An toàn (Safe Deployment & Migration Rollback)
- **Application Rollback**: Stateless container image được gắn tag theo Git Commit SHA; khi phát hiện lỗi `P0` sau phát hành, chuyển lưu lượng về image commit ổn định trước đó trong `< 3 phút`.
- **Database Migration Rollback (Expand / Contract Pattern)**:
  - Mọi migration phải tương thích ngược với phiên bản code liền trước (chỉ thêm cột nullable/bảng mới ở bước Expand; không `DROP COLUMN` hay đổi kiểu dữ liệu phá hủy trực tiếp).
  - Tuyệt đối không rollback bằng cách xóa dữ liệu bảng tài chính (`bookings`, `payments`, `transactions`, `refunds`, `audit_logs`).

---

## 5. Kỹ Thuật Hiệu Năng & Kiểm Thử Chịu Tải (Performance Engineering & Load Testing)

### 5.1. Kịch bản Kiểm thử Chịu tải k6 đã xây dựng (`scripts/load-test/healing-tourism-staging.k6.js`)
Đã thiết lập kịch bản k6 hỗ trợ 4 chế độ chạy theo từng giai đoạn với cơ chế tự động chặn domain ngoài/production:
1. **Baseline & Smoke Load (`LOAD_PROFILE=smoke`)**: `10 VUs` trong `1 phút` để xác minh ngưỡng độ trễ cơ sở và `0%` lỗi.
2. **Standard Load Test (`LOAD_PROFILE=load_1000`)**: Tăng bậc thang `10` $\rightarrow$ `100` $\rightarrow$ `250` $\rightarrow$ `500` $\rightarrow$ `1.000 CCU`, duy trì `1.000 CCU` trong `15 phút` với phân bổ `70%` Browsing/Search, `20%` Tour Detail/Availability, `8%` Booking Hold, `2%` Payment Sandbox.
3. **Spike Test (`LOAD_PROFILE=spike_2000`)**: Tăng đột ngột từ `1.000 CCU` lên `2.000 CCU` trong `1 phút`, giữ `3 phút` rồi hạ về `1.000 CCU` để kiểm tra khả năng tự phục hồi (Recovery) mà không làm treo DB pool hay sai lệch tồn chỗ.
4. **Last-Seat Concurrency Race (`LOAD_PROFILE=last_seat_race`)**: `50 VUs` bắn đồng thời vào lịch khởi hành chỉ còn `1` chỗ trống (`TC-03`), kiểm chứng đúng `1` response `201 Created` và `49` responses `409 Conflict`.
5. **Điều kiện dừng khẩn cấp (Safety Abort Threshold)**: Tự động hủy bài test (`abortOnFail: true`) nếu tỷ lệ lỗi hệ thống `5xx` vượt quá `2%` sau 30 giây.
