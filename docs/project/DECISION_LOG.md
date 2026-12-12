# ARCHITECTURAL DECISION LOG (ADR) — HEALING TOURISM

> **Single Source of Truth cho các Quyết định Kiến trúc** (Đồng bộ với [`.agents/context/DECISION_LOG.md`](../../.agents/context/DECISION_LOG.md))  
> **Quy tắc**: Mọi quyết định kiến trúc ảnh hưởng toàn hệ thống đều được ghi nhận tại đây. Các ADR cũ khi bị thay thế phải được đánh dấu `SUPERSEDED` kèm tham chiếu tới ADR mới.

---

## ADR-001: Kiến trúc Modular Monolith với Ranh giới 8 Module Nghiệp vụ
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: `SRS.docx` (Mục 14.1) và Rule `02-architecture-code.md` yêu cầu chia hệ thống thành 5 lớp rõ ràng (*Presentation*, *Application*, *Business Logic*, *Data Access*, *Infrastructure*) và ưu tiên **Modular Monolith** trong giai đoạn đầu, không áp đặt Microservices khi chưa có nhu cầu thực tế.
- **Quyết định**:
  - Tổ chức tầng Backend thành **8 Django Domain Apps** cô lập trong `backend/apps/`: `identity`, `catalog`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`.
  - Tách biệt hoàn toàn Service Layer (`services.py`), Selectors (`selectors.py`), Domain Models (`models.py`) và API Views/Serializers (`api/`).
  - Ứng dụng hoàn toàn **Stateless**; mọi trạng thái bền vững đặt tại **PostgreSQL 16**.

---

## ADR-002: Đề xuất Stack Ban đầu (Next.js App Router + Prisma)
- **Ngày**: 2026-11-29
- **Trạng thái**: `SUPERSEDED BY ADR-007` (Đã hủy quyết định sử dụng Next.js và Prisma trước khi khởi tạo mã nguồn theo chỉ thị chính thức của Chủ dự án)
- **Ghi chú**: Toàn bộ thiết kế nghiệp vụ, mô hình dữ liệu 36 bảng, 42 `FR`, 8 `NFR`, 26 `PAGE` và 16 `TC` được giữ nguyên và chuyển sang kiến trúc chính thức tại `ADR-007`.

---

## ADR-003: Cơ chế Giữ chỗ Nguyên tử (Atomic Inventory Hold) & Chống Overbooking tại PostgreSQL
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Hệ thống phải chịu tải mục tiêu `1.000 CCU` (spike `2.000 CCU`) và đảm bảo tuyệt đối **không overbooking** ngay cả khi nhiều khách cùng đặt chỗ cuối cùng tại một thời điểm (`TC-03`).
- **Quyết định**:
  - Đặt ràng buộc toàn vẹn trực tiếp trên bảng `tour_departures` qua Django `models.CheckConstraint`:
    `CHECK (confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity)`.
  - Trong Django Service Layer, sử dụng `transaction.atomic()` kết hợp khóa dòng `TourDeparture.objects.select_for_update()` và cập nhật nguyên tử với `F()` expressions, kèm bảng `inventory_holds` có `expires_at = timezone.now() + timedelta(minutes=15)`.
  - Tuyệt đối không dùng Redis/cache lock làm rào chắn tồn chỗ duy nhất.
  - Sử dụng **PostgreSQL thực tế** trong database integration và concurrency testing (`pytest-django`), không dùng SQLite để kết luận tính đúng đắn của locking.
  - Nếu webhook thanh toán thành công đến muộn sau khi hold đã `EXPIRED` và không còn chỗ trống, chuyển đơn sang trạng thái `EXCEPTION_RECONCILE` để nhân viên xử lý, không bao giờ tự ép tăng `confirmed_seats` vượt `max_capacity`.

---

## ADR-004: Bảo toàn Giao diện Prototype Gốc (`index.html`, `index_bottom.html`, `styles.css`)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Repository có bản mẫu giao diện Hero (`index.html`, `styles.css`, `background.jpg`) và phần thân trang chủ (`index_bottom.html`) cùng bộ ảnh trong `assets/` và `SRS.docx`.
- **Quyết định**:
  - Bảo toàn nguyên vẹn 100% các file prototype gốc ở thư mục root làm chuẩn đối chiếu thị giác (*Visual Golden Reference*).
  - Toàn bộ Design Tokens (`src/styles/tokens.css`), màu sắc, typography và hiệu ứng kính mờ (Glassmorphism) được tái sử dụng trong ứng dụng ReactJS đa trang tại `frontend/`.

---

## ADR-005: Máy Trạng Thái Tách Biệt & Sổ Cái Tài Chính Bất Biến (Decoupled State Machines & Immutable Snapshots)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: `SRS.docx` (`FR-19`, `FR-20`, `FR-22`, `FR-23`) và Rule `04-booking-payments.md` yêu cầu tách biệt trạng thái đơn hàng, thanh toán và hoàn tiền, đồng thời bảo vệ lịch sử giá của đơn đã đặt.
- **Quyết định**:
  - Duy trì 3 máy trạng thái độc lập: `booking_status`, `payment_status`, `refund_status` kèm bảng lịch sử `booking_status_history` và `audit_logs` (append-only).
  - Đóng băng giá VND (`BigIntegerField`), chi tiết gói, phụ phí, mã giảm giá, điều kiện tham gia và chính sách hoàn hủy vào `price_snapshot_jsonb` và `policy_snapshot_jsonb` ngay khi tạo đơn tại server.
  - Ràng buộc hoàn tiền: tổng số tiền hoàn lũy kế (`SUM(refunds.amount_vnd)`) không bao giờ vượt quá số tiền thực thu (`payments.paid_amount_vnd`).

---

## ADR-006: Thống Nhất Đội Ngũ 4 Custom Agents & Quản Trị Trạng Thái Tập Trung tại `docs/project/TASK_BOARD.md`
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Chuẩn hóa mô hình điều phối tự động tránh trùng lặp giữa 8 Agent cũ và 4 Agent chính thức.
- **Quyết định**:
  - Thống nhất đúng **4 Custom Agents chính thức** trong `.agents/agents/`:
    1. `architect-leader` (Main Agent / Orchestrator)
    2. `backend-engineer` (Specialist Subagent — Django 5.2 LTS + DRF + PostgreSQL 16)
    3. `frontend-ui-ux-engineer` (Specialist Subagent — ReactJS + TypeScript Strict + Vite + React Router)
    4. `qa-security-devops` (Specialist Subagent — Docker Compose, CI/CD, Pytest/Vitest/Playwright, OWASP ASVS L2, k6)
  - Đặt **`docs/project/TASK_BOARD.md`** làm nguồn trạng thái nhiệm vụ tổng hợp duy nhất (Single Source of Truth).

---

## ADR-007: Quyết Định Công Nghệ Chính Thức — Django 5.2 LTS + DRF + ReactJS (Vite + TypeScript Strict) + PostgreSQL 16
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED` (Thay thế hoàn toàn `ADR-002`)
- **Bối cảnh**: Chủ dự án phê duyệt chuyển đổi Technology Stack chính thức sang kiến trúc tách biệt Backend Python/Django và Frontend React/Vite trong Monorepo chuẩn công nghiệp.
- **Quyết định**:
  - **Cấu trúc Monorepo**: `backend/`, `frontend/`, `infrastructure/`, `docs/`, `scripts/`, `tests/`, `.agents/`, `.github/` (bảo toàn các file prototype gốc ở root).
  - **Backend (`backend/`)**: Python 3.13+, Django 5.2 LTS, Django REST Framework, Django ORM & Migrations (`AUTH_USER_MODEL = "identity.User"` khai báo trước initial migration), Django Authentication & Permissions (6-Role RBAC), Psycopg 3, `drf-spectacular` (OpenAPI 3.1 + Swagger UI), Pytest + `pytest-django` (Redis & Celery bổ sung khi có nhu cầu đo đạc).
  - **Frontend (`frontend/`)**: ReactJS 19, TypeScript (`strict: true`), Vite, React Router v7 (26 routes độc lập `PAGE-01`..`PAGE-26`, 4 layouts), Tailwind CSS Build-time, Motion, TanStack Query, Zustand, React Hook Form + Zod, Vitest + React Testing Library + Playwright.
  - **Database**: PostgreSQL 16 với ACID transactions, Foreign Keys, Unique/Check constraints, composite/partial indexes và connection pooling.
  - **Infrastructure**: Docker & Docker Compose (`postgres`, `backend`, `frontend`, `nginx`), GitHub Actions CI/CD, OpenTelemetry, k6.

---

## ADR-008: Kiến Trúc Xác Thực & Bảo Mật — Same-Origin Reverse Proxy & Django Session Authentication (HttpOnly, Secure, SameSite + CSRF)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Mục 10 yêu cầu ưu tiên triển khai Frontend và Backend dưới cùng origin qua reverse proxy, đánh giá Django Session Authentication và tuyệt đối không lưu token nhạy cảm trong `localStorage` hay tắt CSRF.
- **Quyết định**:
  - **Same-Origin Routing**: Nginx (trong Docker/Production) và Vite Dev Proxy (trong Development) định tuyến `/api/v1/*` về Django Backend và `/*` về React Frontend dưới cùng một origin.
  - **Session & Cookie Security**: Sử dụng **Django Session Authentication** với cookie `HttpOnly=True`, `SameSite='Lax'` (`Secure=True` trên HTTPS/Production), thời gian sống phiên rõ ràng và thu hồi phiên ngay khi đổi mật khẩu/đăng xuất/khóa tài khoản.
  - **CSRF Protection**: Bật đầy đủ `CsrfViewMiddleware` của Django; Frontend đọc CSRF token qua endpoint khởi tạo `/api/v1/auth/csrf/` (hoặc cookie `csrftoken` cùng origin) và gửi kèm header `X-CSRFToken` trên mọi request `POST`/`PUT`/`PATCH`/`DELETE`. Tuyệt đối không dùng `@csrf_exempt` cho các API của trình duyệt (ngoại trừ endpoint nhận Webhook từ cổng thanh toán nơi bắt buộc xác minh chữ ký `HMAC-SHA256` trên raw body).
  - **Defense-in-Depth**: CORS giới hạn chặt theo `CORS_ALLOWED_ORIGINS`; Production bắt buộc `DEBUG=False`, `ALLOWED_HOSTS` tường minh, `SECURE_SSL_REDIRECT`, `HSTS`, `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`. Route guard ở React Router chỉ phục vụ UX, mọi quyền hạn đều kiểm tra bắt buộc tại Django DRF Permission classes (`Role + Ownership + Tenant`).

---

## ADR-009: Real Database-Driven Development & Zero Production Mock Fallback
- **Ngày**: 2026-11-30
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Mọi dữ liệu nghiệp vụ (Tours, Destinations, Activities, Departures, Inventory, Bookings, Payments, Refunds, Reviews, CMS, Settings) phải được quản lý tập trung tại PostgreSQL 16 thông qua Django REST API.
- **Quyết định**:
  - **PostgreSQL Single Source of Truth**: Cấm hardcode dữ liệu nghiệp vụ trong Python hoặc React; cấm tự động fallback sang dữ liệu giả khi API lỗi.
  - **Production Demo Guard**: Biến cấu hình `ALLOW_DEMO_DATA` mặc định là `False` trên `base.py` và `prod.py`; mọi API công khai lọc `is_demo_data=False` khi `ALLOW_DEMO_DATA=False`, và lệnh `python manage.py seed_demo` bị chặn hoàn toàn khi `DEBUG=False` và `ALLOW_DEMO_DATA=False`.
  - **Real Rating Origin**: `Tour.rating_avg` mặc định là `0.00` (`review_count=0`) và chỉ được tính lại từ bảng `reviews` thực tế qua `Tour.recalculate_rating()`.
  - **Definition of Done**: Mọi chức năng nghiệp vụ chỉ đạt `DONE` sau khi vượt qua kiểm chứng End-to-End Database-Driven trên PostgreSQL thực tế.


---

## ADR-010: Chính Sách Kiểm Duyệt Cộng Đồng & Quan Hệ Hướng Dẫn Viên (`Tour → Departure → DepartureGuide → GuideProfile`)

- **Ngày**: 2026-12-03
- **Trạng thái**: `PROPOSED_IMPLEMENTED` (Chính sách pre-moderation mặc định `PENDING` được đề xuất và ghi rõ chờ người dùng xác nhận nếu muốn đổi sang post-moderation)
- **Bối cảnh**: Nâng cấp nền tảng với mục Trải nghiệm cộng đồng (`/experiences`), Hướng dẫn viên (`/guides`), bộ lọc đa tiêu chí `/tours` và tìm kiếm toàn hệ thống `/search`.
- **Quyết định**:
  1. **Quan hệ Hướng dẫn viên**: Gắn hướng dẫn viên theo lịch khởi hành (`Tour → TourDeparture → DepartureGuide → GuideProfile`) thay vì gắn cứng vào `Tour`, có ràng buộc `uq_active_departure_guide` và kiểm tra trùng khoảng ngày khởi hành trong transaction `select_for_update()`. Tách biệt hoàn toàn **Đơn vị tổ chức (`Partner`)** với **Người dẫn đoàn (`GuideProfile`)**, không bao giờ lộ số điện thoại/giấy tờ cá nhân hoặc chứng chỉ `is_public=False` qua API công khai.
  2. **Kiểm duyệt Cộng đồng**: Áp dụng vòng đời `DRAFT → PENDING → PUBLISHED` (cùng `REJECTED`, `HIDDEN`, `DELETED`). Bài viết mới từ người dùng thường mặc định vào `PENDING` (duyệt trước) để tránh nội dung vi phạm/spam xuất hiện công khai ngay lập tức; tách biệt hoàn toàn với `Review` tour đã xác minh (yêu cầu booking `COMPLETED`).
  3. **Tìm kiếm & Bộ lọc**: Thêm `/api/v1/tours/filter-options/` và `/api/v1/search/` trả 4 nhóm dữ liệu công khai (`tours`, `destinations`, `guides`, `communityPosts`) hoàn toàn từ PostgreSQL.
