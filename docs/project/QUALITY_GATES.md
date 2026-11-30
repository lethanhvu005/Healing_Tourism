# QUALITY GATES & DEFINITION OF DONE — HEALING TOURISM

> **Chốt chặn chất lượng bắt buộc cho toàn bộ các Giai đoạn (`Phase 00`..`Phase 12`)**  
> **Official Technology Stack (`ADR-007`)**: **Django 5.2 LTS + Django REST Framework + Psycopg 3 + PostgreSQL 16** (`backend/`) & **ReactJS + TypeScript Strict + Vite + React Router + Tailwind CSS Build-time** (`frontend/`).

---

## 1. Quy Tắc Cổng Chất Lượng Theo Giai Đoạn (Lifecycle Phase Gates `PG-00` → `PG-12`)

| Gate ID | Giai đoạn (Lifecycle Phase) | Điều kiện Đạt (Pass Criteria & Required Evidence) | Trạng thái hiện tại |
| :--- | :--- | :--- | :---: |
| **PG-00** | **Phase 00: Repository Audit & Agent Setup** | 10 Rules, 24 Skills, 4 Official Custom Agents (`architect-leader`, `backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`) hợp lệ; báo cáo Audit P0–P3; bộ 8 tài liệu `docs/project/*` đồng bộ; xác minh delegation thực tế. | `PASSED` |
| **PG-01** | **Phase 01: Business Analysis & System Analysis** | Đặc tả đầy đủ 42 `FR`, 8 `NFR`, 23 Business Modules, ma trận RBAC 6 vai trò, quy tắc an toàn/độ tuổi/giám hộ, kiểm kê dữ liệu cá nhân (PII) và tiêu chí `Given/When/Then` cho 16 kịch bản kiểm thử bắt buộc trong `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md`. | `PASSED` |
| **PG-02** | **Phase 02: System Architecture & Technology Stack** | Kiến trúc Modular Monolith 8 Django domain apps + ReactJS/Vite Frontend, sơ đồ luồng giao dịch giữ chỗ/webhook, mô hình công suất `1.000 CCU` / `2.000 Spike`, connection pool budget, security boundary (Same-Origin + Django Session Auth + CSRF + OWASP ASVS L2) trong `docs/architecture/SYSTEM_ARCHITECTURE.md`. | `PASSED` |
| **PG-03** | **Phase 03: Database Architecture, ERD & Data Dictionary** | Sơ đồ ERD hoàn chỉnh và từ điển dữ liệu cho 36 bảng PostgreSQL 16 (kiểu `BIGINT` cho VND, `TIMESTAMPTZ` UTC, `DATE` khởi hành, `CHECK` constraint tồn chỗ, `UNIQUE` idempotency, indexes, Django Migrations Expand/Contract plan) trong `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md`. | `PASSED` |
| **PG-04** | **Phase 04: UI/UX, Design System & User Flow** | Hệ thống Design Tokens (kiểm chứng độ tương phản WCAG 2.2 AA), đặc tả 22 UI components, kiến trúc thông tin & wireframe 26 trang (`PAGE-01`..`PAGE-26`), ma trận 10 trạng thái UI, responsive `360px`–`1440px` và User Flows trong `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`. | `PASSED` |
| **PG-05** | **Phase 05: API Contract** | Đặc tả REST API `/api/v1/*` cho toàn bộ 8 modules + machine-readable OpenAPI 3.1 schema, payload schemas, chuẩn lỗi RFC 7807, phân trang/lọc/sắp xếp, rate limits, `Idempotency-Key` fingerprint và webhook HMAC verification trong `docs/api/API_CONTRACT_SPECIFICATION.md`. | `PASSED` |
| **PG-06** | **Phase 06A & 06B: Project Foundation & CI/CD** | Django 5.2 LTS Backend khởi động thành công; ReactJS + Vite Frontend khởi động thành công; PostgreSQL 16 kết nối thành công; Django migrations chạy thành công trên DB test/dev; OpenAPI schema hợp lệ; React kết nối API Django thực tế; Health & Readiness `/api/v1/ready/` hoạt động; Backend `pytest-django` (8/8 PASS); Frontend `tsc --noEmit`, `vitest` (4/4 PASS) & `vite build` PASS; Docker Compose, `.dockerignore` & GitHub Actions CI YAML hợp lệ; Prototype gốc được bảo toàn 100%. | `PASSED` |
| **PG-07** | **Phase 07: Vertical Slice Development** | Hoàn thành 7 Vertical Slices (1. Catalog/Home/Destination/Search, 2. Auth/RBAC/Profile, 3. Departures/Inventory/Booking, 4. Sandbox Payment/Refund, 5. Customer & Admin Portal, 6. CMS/Reviews/Support, 7. Partner Marketplace) theo chu trình `Database → Django API → React UI → Integration → QA → Security Review → Quality Gate`. | `IN_PROGRESS` |
| **PG-08** | **Phase 08: Integration Testing** | Toàn bộ 16 kịch bản kiểm thử bắt buộc (`TC-01`..`TC-16`) trong Mục 18 `SRS.docx` đều đạt `PASS` trên PostgreSQL thực tế với log lệnh và exit code `0` (bao gồm `last-seat race` và `duplicate/late webhook`). | `IN_PROGRESS` |
| **PG-09** | **Phase 09: Security Review** | Đạt checklist OWASP ASVS Level 2 & Privacy Compliance: khắc phục và kiểm chứng 9 lỗi Security Audit (`BUG-SEC-001`..`BUG-DEVOPS-009`), `0` lỗi bảo mật `Critical (P0)` hoặc `High (P1)`, kiểm thử âm tính RBAC, CSRF, CORS & cross-tenant isolation (`TC-11`, `TC-12`) PASS. | `IN_PROGRESS` |
| **PG-10** | **Phase 10: Performance Optimization & Load Testing** | Tối ưu Django ORM (`select_related`, `prefetch_related`, indexes, pagination), đo đạc CWV (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), và kịch bản benchmark k6 `1.000 CCU` / `2.000 Spike` sẵn sàng cho staging được cấp phép (không tự tuyên bố đạt 1.000 CCU khi chưa có benchmark staging thực tế). | `PENDING` |
| **PG-11** | **Phase 11: Production Readiness** | Kiểm tra tách biệt cấu hình `dev/test/prod`, health/readiness probes, RED metrics & cảnh báo SLO, kịch bản Backup & Restore Drill (`RPO <= 15m` / `RTO <= 60m`), Runbook xử lý sự cố và kế hoạch Rollback. | `PENDING` |
| **PG-12** | **Phase 12: Final Acceptance** | Nghiệm thu toàn bộ 15 tiêu chí Mục 19 và 19 hạng mục bàn giao Mục 21 `SRS.docx`. Không có nút rỗng, không dữ liệu giả không gắn nhãn, toàn bộ test suites xanh. | `PENDING` |

---

## 2. Ma Trận 16 Kịch Bản Kiểm Thử Bắt Buộc (SRS Section 18 Verification Matrix)

| Mã TC | Kịch bản kiểm thử bắt buộc (SRS Mục 18) | Yêu cầu liên quan | Trạng thái Spec/Test Plan | Trạng thái Thực thi Code | Bằng chứng (Command / File) |
| :---: | :--- | :--- | :---: | :---: | :--- |
| `TC-01` | Khách tìm kiếm tour không tồn tại (Empty State + Reset filter) | `FR-03`, `FR-09`, `NFR-07` | `SPECIFIED` | `PASS` | `pytest backend/tests/test_catalog_database_driven.py`, `vitest`, `playwright` |
| `TC-02` | Lịch khởi hành hết chỗ (Chặn đặt, hiển thị `Sold Out`) | `FR-14`, `FR-17` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-03` | Hai khách đặt cùng một chỗ cuối cùng tại cùng thời điểm (`1` thành công, `1` nhận `409 Conflict`, `0` oversell trên PostgreSQL) | `FR-14`, `FR-17` | `SPECIFIED` | `PASS` | `pytest backend/tests/test_auth_and_booking_holds.py::TestSlice3AtomicBookingHoldAndConcurrency::test_tc03_last_seat_race_concurrency_zero_overbooking_on_postgres` |
| `TC-04` | Mã giảm giá không hợp lệ / hết hạn / hết lượt dùng | `FR-19`, `FR-38` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-05` | Thanh toán thất bại (Giữ trạng thái chờ trong TTL hoặc cho phép thử lại an toàn) | `FR-20`, `FR-22` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-06` | Webhook thanh toán bị gửi lặp nhiều lần (Idempotent theo `provider_event_id`) | `FR-22`, `NFR-02` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-07` | Số tiền thanh toán trong webhook không khớp với đơn hàng (`EXCEPTION_RECONCILE`) | `FR-19`, `FR-22` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-08` | Đơn hết hạn giữ chỗ (Tự động thu hồi chỗ; nếu webhook tới muộn thì đưa vào đối soát ngoại lệ) | `FR-17`, `FR-20`, `FR-22` | `SPECIFIED` | `PASS` | `pytest backend/tests/test_auth_and_booking_holds.py::TestSlice3AtomicBookingHoldAndConcurrency::test_tc08_tc13_tc15_tc16_idempotency_guardian_expiry_and_price_snapshot` (phần thu hồi hold hết hạn; phần webhook muộn ở Slice 4) |
| `TC-09` | Khách hủy tour (Kiểm tra snapshot chính sách hủy, tính tiền hoàn dự kiến) | `FR-20`, `FR-23` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-10` | Hoàn tiền một phần hoặc nhiều lần (Tổng tiền hoàn lũy kế `<=` số tiền thực thu) | `FR-23`, `FR-35` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-11` | Đối tác truy cập dữ liệu của đối tác khác (Chặn cross-tenant IDOR tại server `403`/`404`) | `FR-37`, `FR-41`, `FR-42` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-12` | Người dùng truy cập trái phép trang quản trị `/admin` (Chặn `401`/`403` + ghi `audit_logs`) | `FR-41`, `NFR-02` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-13` | Mất kết nối mạng hoặc bấm đúp khi đặt tour (Bảo toàn dữ liệu form + `Idempotency-Key` chống tạo đơn trùng) | `FR-17`, `NFR-07` | `SPECIFIED` | `PASS` | `pytest backend/tests/test_auth_and_booking_holds.py` |
| `TC-14` | Tour bị hủy do điều kiện tổ chức / thời tiết không bảo đảm (Chặn bán mới + kích hoạt thông báo & hoàn tiền) | Section 13, `FR-23`, `FR-30` | `SPECIFIED` | `TESTING` | `pytest backend/tests/test_srs_16_scenarios.py` |
| `TC-15` | Khách không đáp ứng điều kiện tham gia / độ tuổi / thiếu xác nhận giám hộ (Chặn đặt tại server) | `FR-11`, `FR-16`, `FR-18`, Sec 13 | `SPECIFIED` | `PASS` | `pytest backend/tests/test_auth_and_booking_holds.py` |
| `TC-16` | Quản trị viên chỉnh sửa giá sau khi khách đã đặt (Đơn cũ giữ nguyên 100% snapshot giá & chính sách) | `FR-19`, Section 15 | `SPECIFIED` | `PASS` | `pytest backend/tests/test_auth_and_booking_holds.py` |
