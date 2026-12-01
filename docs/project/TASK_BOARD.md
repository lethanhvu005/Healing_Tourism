# MASTER TASK BOARD — HEALING TOURISM (SINGLE SOURCE OF TRUTH)

> **Trạng thái hợp lệ**: `BACKLOG` | `READY` | `IN_PROGRESS` | `IN_REVIEW` | `TESTING` | `VERIFIED` | `DONE` | `BLOCKED` | `REOPENED`  
> **Quy tắc**: Đây là nguồn trạng thái nhiệm vụ tổng hợp duy nhất (`docs/project/TASK_BOARD.md`). Chỉ `architect-leader` mới được cập nhật trạng thái tổng hợp. Mỗi nhiệm vụ chỉ có duy nhất 1 `Owner` tại một thời điểm. Không giao 2 Agent sửa cùng một file đồng thời.  
> **Official Technology Stack (`ADR-007`)**: **Django 5.2 LTS + Django REST Framework + Psycopg 3 + PostgreSQL 16** (`backend/`) & **ReactJS + TypeScript Strict + Vite + React Router + Tailwind CSS Build-time + TanStack Query + React Hook Form + Zod** (`frontend/`).

---

## 1. Bảng Tổng Hợp Tất Cả Nhiệm Vụ (Phase 00 → Phase 12)

| Task ID | Phase | SRS Ref | Title | Owner | Priority | Dependencies | Status |
| :---: | :---: | :--- | :--- | :--- | :---: | :--- | :---: |
| `TASK-0001` | Phase 00 | All SRS | Rà soát Repository, `.agents/` Rules/Skills/Agents & lập báo cáo Gap Analysis P0–P3 | `architect-leader` | P0 | None | `DONE` |
| `TASK-0002` | Phase 00 | Sec 14–22 | Khởi tạo & đồng bộ bộ 8 tài liệu Shared Project State trong `docs/project/` | `architect-leader` | P0 | `TASK-0001` | `DONE` |
| `TASK-0101` | Phase 01 | Sec 1–13, `FR-01`..`42`, `NFR-08` | Phân tích Nghiệp vụ & Hệ thống: Invariants, RBAC 6 vai trò, An toàn tour, PII Inventory & Given/When/Then | `backend-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0201` | Phase 02 | Sec 14, 16, `NFR-01`..`07` | Thiết kế Kiến trúc Modular Monolith 8 Modules (Django 5.2 LTS + ReactJS/Vite), Luồng Giữ chỗ/Webhook & Chịu tải 1.000/2.000 CCU | `backend-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0301` | Phase 03 | Sec 15, `FR-14`..`42` | Thiết kế Cơ sở dữ liệu PostgreSQL 16, Sơ đồ ERD & Từ điển dữ liệu 36 bảng + Kế hoạch Django Migrations Expand/Contract | `backend-engineer` | P0 | `TASK-0101`, `TASK-0201` | `DONE` |
| `TASK-0401` | Phase 04 | Sec 3–6, `PAGE-01`..`26`, `NFR-03`..`04` | Thiết kế Design System, 22 Components, Wireframes 26 Trang, Ma trận Trạng thái UI & WCAG 2.2 AA | `frontend-ui-ux-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0501` | Phase 05 | Sec 14.3, `FR-01`..`42` | Đặc tả Hợp đồng API RESTful (`/api/v1/*`) + OpenAPI 3.1 Schema, Error Model RFC 7807, Idempotency & Webhook HMAC | `backend-engineer` | P0 | `TASK-0201`, `TASK-0301` | `DONE` |
| `TASK-0502` | Phase 05 | Sec 16, 18, 19 | Thiết kế Kế hoạch Kiểm thử Tổng thể (16 Kịch bản bắt buộc, OWASP ASVS L2, Load Test) & Kiểm định Gate Phase 01–05 | `qa-security-devops` | P0 | `TASK-0101`, `TASK-0401` | `DONE` |
| `TASK-0600` | Phase 06A | Sec 14, `ADR-007`, `ADR-008` | Đồng bộ 4 Custom Agents chính thức, cập nhật Technology Stack sang Django 5.2 LTS + ReactJS + PostgreSQL 16, cập nhật ADR & tài liệu bị ảnh hưởng | `architect-leader` | P0 | `TASK-0501`, `TASK-0502` | `DONE` |
| `TASK-0601` | Phase 06B | Sec 14, 15, `ADR-007` | Khởi tạo Django 5.2 LTS Backend (`backend/`: 8 domain apps, Custom User Model, PostgreSQL 16 connection, DRF, OpenAPI, Health/Ready, Seed Demo, Pytest) | `backend-engineer` | P0 | `TASK-0600` | `DONE` |
| `TASK-0602` | Phase 06B | Sec 3, 4, 14, `ADR-007` | Khởi tạo ReactJS + TypeScript Strict + Vite Frontend (`frontend/`: React Router, `VITE_PROXY_TARGET`, TanStack Query, Vitest, Build) | `frontend-ui-ux-engineer` | P0 | `TASK-0600` | `DONE` |
| `TASK-0603` | Phase 06B | Sec 17, `NFR-06` | Thiết lập Docker Compose (`infrastructure/`: `postgres`, `backend`, `frontend`, `nginx`), `.dockerignore`, `.gitignore`, `.env.example` & GitHub Actions CI/CD | `qa-security-devops` | P0 | `TASK-0600` | `DONE` |
| `TASK-0701` | Phase 07 | `FR-01`..`13`, `PAGE-01`..`09` | Vertical Slice 1: Database-Driven Tour Catalog, Homepage, Tours (`/tours`), Tour Details (`/tours/:slug`), Destinations (`/destinations`, `/destinations/:slug`), Filtering/Sorting/Pagination, Playwright E2E | `frontend-ui-ux-engineer` | P0 | `TASK-0601`, `TASK-0602` | `IN_REVIEW` |
| `TASK-0702` | Phase 07 | `FR-25`, `26`, `28`, `41`, `PAGE-15`..`18` | Vertical Slice 2: Authentication (Session + HttpOnly + CSRF), 6-Role RBAC, MFA cho Admin, User Profile, Favorites & Audit Logging | `backend-engineer` | P0 | `TASK-0601`, `TASK-0602` | `DONE` |
| `TASK-0703` | Phase 07 | `FR-14`..`20`, `PAGE-10` | Vertical Slice 3: Departure Scheduling, Packages, Eligibility Verification & Atomic Booking Hold Engine (`inventory_holds` trên PostgreSQL) | `backend-engineer` | P0 | `TASK-0701`, `TASK-0702` | `DONE` |
| `TASK-0704` | Phase 07 | `FR-21`..`24`, `PAGE-11`..`12` | Vertical Slice 4: Sandbox Payment Gateway, HMAC Webhook Verification, Late Payment Reconciliation (`EXCEPTION_RECONCILE`) & Refunds | `backend-engineer` | P0 | `TASK-0703` | `READY` |
| `TASK-0705` | Phase 07 | `FR-27`, `32`..`36`, `38`, `40`, `PAGE-13`..`14`, `26` | Vertical Slice 5: Customer Bookings Portal (`/my-bookings`) & Admin Portal (`/admin`: Dashboard, Tours, Orders, Vouchers, Reports) | `frontend-ui-ux-engineer` | P0 | `TASK-0703`, `TASK-0704` | `READY` |
| `TASK-0706` | Phase 07 | `FR-12`, `29`..`31`, `39`, `PAGE-19`..`24` | Vertical Slice 6: CMS (Blog/About/Contact/FAQ/Policies), Verified Reviews, Interactive Map & Support Tickets + Transactional Outbox | `frontend-ui-ux-engineer` | P1 | `TASK-0705` | `READY` |
| `TASK-0707` | Phase 07 | `FR-37`, `42`, `PAGE-25` | Vertical Slice 7: Partner Marketplace Portal (`/partner`), Multi-Tenant Isolation, Tour Approval & Partner Settlement Ledger | `backend-engineer` | P2 | `TASK-0705` | `READY` |
| `TASK-0801` | Phase 08 | Sec 18 (`TC-01`..`TC-16`) | Thực thi & Kiểm chứng Độc lập Bộ Kiểm thử Tích hợp, E2E và Concurrency trên PostgreSQL cho 16 Kịch bản Bắt buộc | `qa-security-devops` | P0 | `TASK-0701`..`TASK-0707` | `READY` |
| `TASK-0901` | Phase 09 | `NFR-02`, `NFR-08`, Rule 03 | Kiểm định Bảo mật OWASP ASVS Level 2, Xác minh Khắc phục 9 lỗi Security Audit (`BUG-SEC-001`..`009`) & Cross-Tenant Negative Tests | `qa-security-devops` | P0 | `TASK-0801` | `READY` |
| `TASK-1001` | Phase 10 | `NFR-01`, Rule 06 | Tối ưu Hiệu năng (Django `select_related`/`prefetch_related`, Indexes, CWV) & Kịch bản Load Test `1.000 CCU` / `2.000 Spike` | `qa-security-devops` | P0 | `TASK-0801`, `TASK-0901` | `BACKLOG` |
| `TASK-1101` | Phase 11 | Sec 17, 21, Rule 08 | Kiểm định Production Readiness: Observability (RED/SLO), Backup/Restore Drill (`RPO <= 15m`, `RTO <= 60m`) & Runbooks | `qa-security-devops` | P0 | `TASK-1001` | `BACKLOG` |
| `TASK-1201` | Phase 12 | Sec 19, 21, 22 | Nghiệm thu Cuối cùng (Final Acceptance) & Kiểm kê 19 Hạng mục Bàn giao | `architect-leader` | P0 | `TASK-1101` | `BACKLOG` |

---

## 2. Hồ Sơ Chi Tiết Các Nhiệm Vụ Trọng Tâm Phase 06 & Phase 07

### `TASK-0600` — Phase 06A: 4-Agent Consolidation & Architecture Change to Django + ReactJS + PostgreSQL
- **Owner**: `architect-leader` | **Priority**: `P0`
- **Allowed file scope**: `.agents/agents/**`, `.agents/context/**`, `docs/**`
- **Acceptance criteria**:
  1. Thống nhất đúng 4 Custom Agents chính thức (`architect-leader`, `backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`) trong `.agents/agents/` và loại bỏ 8 Agent cũ.
  2. Ghi nhận `ADR-007` (Django 5.2 LTS + DRF + ReactJS/Vite/TS + PostgreSQL 16) và `ADR-008` (Same-Origin + Django Session Auth + HttpOnly/SameSite Cookie + CSRF), đánh dấu `ADR-002` là `SUPERSEDED`.
  3. Cập nhật toàn bộ tài liệu kiến trúc, ERD, API Contract, Task Board, Quality Gates và Test Plans sang stack chính thức mà không thay đổi nghiệp vụ SRS.

### `TASK-0601` — Phase 06B: Django 5.2 LTS + DRF + PostgreSQL 16 Backend Foundation & Domain Implementation
- **Owner**: `backend-engineer` | **Priority**: `P0`
- **Allowed file scope**: `backend/**`
- **Acceptance criteria**:
  1. Khởi tạo Django project `backend/config/` với `settings/base.py`, `dev.py`, `test.py`, `prod.py` và kiểm tra biến môi trường chặt chẽ.
  2. Khai báo Custom User Model (`identity.User`) trước initial migration; kết nối PostgreSQL 16 qua `psycopg` v3.
  3. Triển khai đủ 8 Django domain apps (`identity`, `catalog`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`) với models, migrations, `CheckConstraint` chống overbooking, service layer (`transaction.atomic`, `select_for_update`), DRF permissions (6-Role RBAC + Tenant isolation), OpenAPI schema (`/api/v1/schema/`, `/api/v1/docs/`), health check (`/api/v1/health/`), lệnh seed dữ liệu phát triển (`python manage.py seed_demo_data`) và bộ `pytest-django` tests PASS trên PostgreSQL.

### `TASK-0602` — Phase 06B: ReactJS + TypeScript Strict + Vite + React Router Multi-Page Frontend
- **Owner**: `frontend-ui-ux-engineer` | **Priority**: `P0`
- **Allowed file scope**: `frontend/**`
- **Acceptance criteria**:
  1. Khởi tạo ứng dụng React + TypeScript (`strict: true`) + Vite + Tailwind CSS Build-time tại `frontend/`, tái sử dụng `src/styles/tokens.css` và phong cách *Cinematic Nature + Glassmorphism + Editorial Typography*.
  2. Triển khai React Router với 4 layouts (`PublicLayout`, `CustomerLayout`, `PartnerLayout`, `AdminLayout`), Protected Routes và toàn bộ 26 trang độc lập (`PAGE-01` `/` đến `PAGE-26` `/admin`).
  3. Kết nối trực tiếp tới Django REST API `/api/v1/` (kèm CSRF token, Session credentials, Idempotency-Key); đầy đủ trạng thái `loading`, `empty`, `error`, `sold-out`, `hold-expired`, `403`, `404`, `500`; khắc phục hoàn toàn `BUG-SEC-001` (không dùng `innerHTML`), `BUG-BIZ-002` (giá VND từ server), `BUG-SEC-004` (không dùng Tailwind CDN), `BUG-A11Y-007` (có `<label>`, focus trap, `prefers-reduced-motion`, responsive `360px`–`1440px`).
  4. `npm run lint`, `npm run typecheck` (`tsc --noEmit`), `npm run test` (`vitest run`) và `npm run build` đều PASS (exit code `0`).

### `TASK-0603` — Phase 06B: Docker Compose Infrastructure & GitHub Actions CI/CD Foundation
- **Owner**: `qa-security-devops` | **Priority**: `P0`
- **Allowed file scope**: `infrastructure/**`, `docker-compose.yml`, `.github/workflows/**`, `.gitignore`, `.env.example`
- **Acceptance criteria**:
  1. Thiết lập `docker-compose.yml` và `infrastructure/` gồm `postgres` (PostgreSQL 16 với healthcheck, persistent volume, không expose ra Internet), `backend` (Django 5.2 LTS), `frontend` (React/Vite) và cấu hình `nginx` reverse proxy.
  2. Thiết lập `.gitignore`, `.env.example` và `.github/workflows/ci.yml` (Backend CI, Frontend CI, Integration CI, Security & Secret Scanning).
