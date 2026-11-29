# MASTER TASK BOARD — HEALING TOURISM

> **Trạng thái hợp lệ**: `BACKLOG` | `READY` | `IN_PROGRESS` | `IN_REVIEW` | `TESTING` | `VERIFIED` | `DONE` | `BLOCKED` | `REOPENED`  
> **Quy tắc**: Chỉ `architect-leader` mới được cập nhật trạng thái tổng hợp. Mỗi nhiệm vụ chỉ có duy nhất 1 `Owner` tại một thời điểm. Không giao 2 Agent sửa cùng một file đồng thời.

---

## 1. Bảng Tổng Hợp Tất Cả Nhiệm Vụ (Phase 00 → Phase 12)

| Task ID | Phase | SRS Ref | Title | Owner | Priority | Dependencies | Status |
| :---: | :---: | :--- | :--- | :--- | :---: | :--- | :---: |
| `TASK-0001` | Phase 00 | All SRS | Rà soát Repository, `.agents/` Rules/Skills/Agents & lập báo cáo Gap Analysis P0–P3 | `architect-leader` | P0 | None | `DONE` |
| `TASK-0002` | Phase 00 | Sec 14–22 | Khởi tạo & đồng bộ bộ 8 tài liệu Shared Project State trong `docs/project/` | `architect-leader` | P0 | `TASK-0001` | `DONE` |
| `TASK-0101` | Phase 01 | Sec 1–13, `FR-01`..`FR-42`, `NFR-08` | Phân tích Nghiệp vụ & Hệ thống: Invariants, RBAC 6 vai trò, An toàn tour, PII Inventory & Given/When/Then | `backend-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0201` | Phase 02 | Sec 14, 16, `NFR-01`..`07` | Thiết kế Kiến trúc Modular Monolith 8 Modules, Luồng Giữ chỗ/Webhook & Mô hình Chịu tải 1.000/2.000 CCU | `backend-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0301` | Phase 03 | Sec 15, `FR-14`..`FR-42` | Thiết kế Cơ sở dữ liệu PostgreSQL, Sơ đồ ERD & Từ điển dữ liệu 36 bảng + Kế hoạch Migration Expand/Contract | `backend-engineer` | P0 | `TASK-0101`, `TASK-0201` | `DONE` |
| `TASK-0401` | Phase 04 | Sec 3–6, `PAGE-01`..`26`, `NFR-03`..`04` | Thiết kế Design System, 22 Components, Wireframes 26 Trang, Ma trận Trạng thái UI & WCAG 2.2 AA | `frontend-ui-ux-engineer` | P0 | `TASK-0002` | `DONE` |
| `TASK-0501` | Phase 05 | Sec 14.3, `FR-01`..`FR-42` | Đặc tả Hợp đồng API RESTful (`/api/v1/*`), Error Model RFC 7807, Idempotency & Webhook HMAC | `backend-engineer` | P0 | `TASK-0201`, `TASK-0301` | `DONE` |
| `TASK-0502` | Phase 05 | Sec 16, 18, 19 | Thiết kế Kế hoạch Kiểm thử Tổng thể (16 Kịch bản bắt buộc, OWASP ASVS L2, Load Test) & Kiểm định Gate Phase 01–05 | `qa-security-devops` | P0 | `TASK-0101`, `TASK-0401` | `DONE` |
| `TASK-0601` | Phase 06 | Sec 14.2, 17 | Khởi tạo Project Foundation (Next.js + TS Strict + Tailwind Build-time + Prisma), bảo toàn 100% Prototype gốc | `backend-engineer` | P0 | `TASK-0301`, `TASK-0401`, `TASK-0501` | `READY` |
| `TASK-0602` | Phase 06 | Sec 17, `NFR-06` | Thiết lập GitHub Actions CI/CD Quality Gate Pipeline, `.env.example` & Cấu hình Kiểm tra Tự động | `qa-security-devops` | P0 | `TASK-0601` | `BACKLOG` |
| `TASK-0701` | Phase 07 | `FR-01`..`13`, `PAGE-01`..`09` | Vertical Slice 1: Design System Components, Public Discovery, Tour Catalog & URL-Synced Advanced Search | `frontend-ui-ux-engineer` | P0 | `TASK-0601`, `TASK-0602` | `BACKLOG` |
| `TASK-0702` | Phase 07 | `FR-25`, `26`, `28`, `41`, `PAGE-15`..`18` | Vertical Slice 2: Authentication, 6-Role RBAC, MFA cho Admin, Profile, Favorites & Audit Logging | `backend-engineer` | P0 | `TASK-0601`, `TASK-0602` | `BACKLOG` |
| `TASK-0703` | Phase 07 | `FR-14`..`20`, `PAGE-10` | Vertical Slice 3: Departure Scheduling, Packages, Eligibility Verification & Atomic Booking Hold Engine (`inventory_holds`) | `backend-engineer` | P0 | `TASK-0701`, `TASK-0702` | `BACKLOG` |
| `TASK-0704` | Phase 07 | `FR-21`..`24`, `PAGE-11`..`12` | Vertical Slice 4: Sandbox Payment Gateway, HMAC Webhook Verification, Late Payment Reconciliation & Refunds | `backend-engineer` | P0 | `TASK-0703` | `BACKLOG` |
| `TASK-0705` | Phase 07 | `FR-27`, `32`..`36`, `38`, `40`, `PAGE-13`..`14`, `26` | Vertical Slice 5: Customer Bookings Portal (`/my-bookings`) & Admin Dashboard (`/admin`: Tours, Orders, Vouchers, Reports) | `frontend-ui-ux-engineer` | P0 | `TASK-0703`, `TASK-0704` | `BACKLOG` |
| `TASK-0706` | Phase 07 | `FR-12`, `29`..`31`, `39`, `PAGE-19`..`24` | Vertical Slice 6: CMS (Blog/FAQ/Policies), Verified Reviews, Interactive Map (Leaflet) & Support Tickets + Outbox | `frontend-ui-ux-engineer` | P1 | `TASK-0705` | `BACKLOG` |
| `TASK-0707` | Phase 07 | `FR-37`, `42`, `PAGE-25` | Vertical Slice 7: Partner Marketplace Portal (`/partner`), Tenant Isolation, Tour Approval & Settlement Ledger | `backend-engineer` | P2 | `TASK-0705` | `BACKLOG` |
| `TASK-0801` | Phase 08 | Sec 18 (`TC-01`..`TC-16`) | Thực thi & Kiểm chứng Bộ Kiểm thử Tích hợp, E2E và Concurrency cho 16 Kịch bản Bắt buộc | `qa-security-devops` | P0 | `TASK-0701`..`TASK-0707` | `BACKLOG` |
| `TASK-0901` | Phase 09 | `NFR-02`, `NFR-08`, Rule 03 | Kiểm định Bảo mật OWASP ASVS Level 2, Cross-Tenant/RBAC Negative Tests & Quyền riêng tư Dữ liệu | `qa-security-devops` | P0 | `TASK-0801` | `BACKLOG` |
| `TASK-1001` | Phase 10 | `NFR-01`, Rule 06 | Tối ưu Hiệu năng (CWV, SQL EXPLAIN) & Chạy Kịch bản Load Test `1.000 CCU` / `2.000 Spike` trên Staging | `qa-security-devops` | P0 | `TASK-0801`, `TASK-0901` | `BACKLOG` |
| `TASK-1101` | Phase 11 | Sec 17, 21, Rule 08 | Kiểm định Production Readiness: Observability (RED/SLO), Backup/Restore Drill (`RPO <= 15m`, `RTO <= 60m`) & Runbooks | `qa-security-devops` | P0 | `TASK-1001` | `BACKLOG` |
| `TASK-1201` | Phase 12 | Sec 19, 21, 22 | Nghiệm thu Cuối cùng (Final Acceptance) & Kiểm kê 19 Hạng mục Bàn giao | `architect-leader` | P0 | `TASK-1101` | `BACKLOG` |

---

## 2. Hồ Sơ Chi Tiết 16 Trường Cho Từng Nhiệm Vụ (16-Field Task Specifications)

### `TASK-0001` — Repository Audit & Agent Governance Setup
- **Task ID**: `TASK-0001`
- **SRS reference**: Toàn bộ `SRS.docx` (Mục 1–22)
- **Title**: Rà soát Repository, `.agents/` Rules/Skills/Agents & lập báo cáo Gap Analysis P0–P3
- **Description**: Kiểm tra cấu trúc repo, trạng thái Git, 10 Rules, 23 Skills, 8 Custom Agents, phân tích `index.html`, `index_bottom.html`, `styles.css` và `SRS.docx` để lập báo cáo khoảng cách kỹ thuật (`GAP-01`..`GAP-07`).
- **Owner**: `architect-leader`
- **Priority**: `P0`
- **Dependencies**: `None`
- **Allowed file scope**: `.agents/**`, `docs/architecture/REPOSITORY_AUDIT_AND_ROADMAP.md`
- **Acceptance criteria**: Báo cáo phân loại rõ tính năng đang hoạt động, prototype, thiếu hoặc vi phạm bất biến; YAML của seluruh `.agents/` hợp lệ 100%.
- **Security requirements**: Không in hoặc commit secret; không thực thi mã không đáng tin cậy.
- **Test requirements**: Kiểm tra YAML frontmatter (exit code `0`) và chạy thử subagent delegation.
- **Base commit**: `c308167`
- **Implementation commit**: `9c3cf16`
- **Pull request**: `N/A (Direct initial setup on main)`
- **Evidence**: `docs/architecture/REPOSITORY_AUDIT_AND_ROADMAP.md`, commit `9c3cf16`
- **Status**: `DONE`

---

### `TASK-0002` — Shared Project State Initialization & Reconciliation
- **Task ID**: `TASK-0002`
- **SRS reference**: `SRS.docx` Mục 14–22 & Đặc tả Điều phối Mục 5, 6, 7, 8
- **Title**: Khởi tạo & đồng bộ bộ 8 tài liệu Shared Project State trong `docs/project/`
- **Description**: Xây dựng `PROJECT_CONTEXT.md`, `PROJECT_STATUS.md`, `TASK_BOARD.md`, `AGENT_HANDOFF.md`, `AGENT_PROTOCOL.md`, `DECISION_LOG.md`, `QUALITY_GATES.md`, `TRACEABILITY_MATRIX.md` và đồng bộ với `.agents/context/`.
- **Owner**: `architect-leader`
- **Priority**: `P0`
- **Dependencies**: `TASK-0001`
- **Allowed file scope**: `docs/project/**`, `.agents/context/**`
- **Acceptance criteria**: Cả 8 tài liệu tồn tại, bao phủ đủ 42 `FR`, 8 `NFR`, 26 `PAGE`, 23 Business Modules, 16 `TC`, 13 Lifecycle Phases và 4 Agent Checkpoints.
- **Security requirements**: Không lưu secret hoặc PII vào checkpoint hay tài liệu quản trị.
- **Test requirements**: Kiểm tra sự tồn tại và tính nhất quán liên kết giữa 8 file.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Working Tree (Pending commit approval)`
- **Pull request**: `Pending`
- **Evidence**: `docs/project/PROJECT_CONTEXT.md`, `PROJECT_STATUS.md`, `TASK_BOARD.md`, `AGENT_HANDOFF.md`, `AGENT_PROTOCOL.md`, `DECISION_LOG.md`, `QUALITY_GATES.md`, `TRACEABILITY_MATRIX.md`
- **Status**: `DONE`

---

### `TASK-0101` — Phase 01: Business Analysis & System Analysis Specification
- **Task ID**: `TASK-0101`
- **SRS reference**: `SRS.docx` Mục 1, 2, 5–13, 18–20 (`FR-01`..`FR-42`, `NFR-08`)
- **Title**: Phân tích Nghiệp vụ & Hệ thống: Domain Invariants, RBAC 6 vai trò, Quy tắc An toàn & Given/When/Then
- **Description**: Biên soạn tài liệu phân tích nghiệp vụ và hệ thống chi tiết tại `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md` gồm: ma trận phân quyền chi tiết cho 6 vai trò (`GUEST`, `CUSTOMER`, `PARTNER`, `STAFF`, `ADMIN`, `SUPER_ADMIN`), quy tắc kiểm tra điều kiện tham gia/độ tuổi/người giám hộ/xác minh pháp lý đối tác, quy tắc tính giá VND và snapshot bất biến, quy trình xử lý ngoại lệ giữ chỗ/thanh toán/hoàn tiền, kiểm kê dữ liệu cá nhân (PII) và tiêu chí nghiệm thu `Given/When/Then` cho toàn bộ 23 phân hệ nghiệp vụ.
- **Owner**: `backend-engineer`
- **Priority**: `P0`
- **Dependencies**: `TASK-0002`
- **Allowed file scope**: `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md`
- **Acceptance criteria**: Bao phủ 100% 42 `FR`, 23 Business Modules, 6 vai trò RBAC, quy tắc an toàn Mục 13 và tiêu chí `Given/When/Then` cho 16 kịch bản Mục 18 `SRS.docx`.
- **Security requirements**: Tuân thủ Deny-by-default RBAC, Multi-tenant isolation cho `PARTNER`, Data Minimization & Consent tách biệt theo Rule `03-security-privacy.md`.
- **Test requirements**: Được `qa-security-devops` đối chiếu độc lập với `SRS.docx` và `TRACEABILITY_MATRIX.md` đạt Gate `PG-01`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Pending`
- **Pull request**: `Pending`
- **Evidence**: `Pending (docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md)`
- **Status**: `READY`

---

### `TASK-0201` — Phase 02: System Architecture & Technology Stack Specification
- **Task ID**: `TASK-0201`
- **SRS reference**: `SRS.docx` Mục 14, 16, 17 (`NFR-01`..`NFR-07`)
- **Title**: Thiết kế Kiến trúc Modular Monolith 8 Modules, Luồng Giữ chỗ/Webhook & Mô hình Chịu tải 1.000/2.000 CCU
- **Description**: Biên soạn tài liệu kiến trúc hệ thống chi tiết tại `docs/architecture/SYSTEM_ARCHITECTURE.md` gồm: kiến trúc 5 lớp, ranh giới và giao diện của 8 module trong Modular Monolith (`catalog`, `identity`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`), máy trạng thái độc lập (`Booking`, `Payment`, `Refund`), sơ đồ Sequence cho Atomic Hold / Webhook / Late Payment Reconciliation / Outbox, chiến lược caching & connection pool budget cho `1.000 CCU` (`2.000 Spike`), và kiến trúc bảo mật OWASP ASVS Level 2.
- **Owner**: `backend-engineer`
- **Priority**: `P0`
- **Dependencies**: `TASK-0002`
- **Allowed file scope**: `docs/architecture/SYSTEM_ARCHITECTURE.md`
- **Acceptance criteria**: Mô tả đầy đủ 8 modules, không phụ thuộc cache lock làm rào chắn tồn chỗ duy nhất, tính toán rõ RPS và DB connection pool budget cho 1.000 CCU / 2.000 Spike.
- **Security requirements**: Thiết kế đầy đủ Trust Boundaries, CSP/HSTS/CORS, Rate Limiting tiers, CSRF/Auth guard, HMAC webhook verification và Outbound SSRF protection.
- **Test requirements**: Đạt kiểm định kiến trúc `PG-02` bởi `architect-leader` và `qa-security-devops`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Pending`
- **Pull request**: `Pending`
- **Evidence**: `Pending (docs/architecture/SYSTEM_ARCHITECTURE.md)`
- **Status**: `READY`

---

### `TASK-0301` — Phase 03: Database Architecture, ERD & Data Dictionary
- **Task ID**: `TASK-0301`
- **SRS reference**: `SRS.docx` Mục 15 (`users`..`audit_logs`) & Rule `02`, `04`
- **Title**: Thiết kế Cơ sở dữ liệu PostgreSQL, Sơ đồ ERD & Từ điển dữ liệu 28+ bảng + Kế hoạch Migration Expand/Contract
- **Description**: Biên soạn `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md` bao gồm sơ đồ Mermaid ERD và đặc tả chi tiết từng cột, kiểu dữ liệu PostgreSQL (`BIGINT` cho VND, `TIMESTAMPTZ` UTC, `DATE` khởi hành, `JSONB` snapshots), PK/FK, `UNIQUE` constraints, `CHECK` constraints (`confirmed_seats + active_hold_seats <= max_capacity`), composite/partial indexes cho truy vấn nóng, câu lệnh SQL mẫu cho Atomic Hold & Expiry Worker, cùng chiến lược Expand/Contract migration & rollback.
- **Owner**: `backend-engineer`
- **Priority**: `P0`
- **Dependencies**: `TASK-0101`, `TASK-0201`
- **Allowed file scope**: `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md`
- **Acceptance criteria**: Bao phủ đủ toàn bộ 21+ nhóm bảng trong Mục 15 `SRS.docx` (chi tiết thành 28 bảng chuẩn hóa), 0 cột tiền tệ dùng float, có đầy đủ constraints chống oversell và duplicate webhook.
- **Security requirements**: Bảng `audit_logs` chỉ cho phép append-only; không lưu PAN/CVV; tách biệt dữ liệu nhạy cảm và hỗ trợ soft-delete/anonymization cho quyền xóa tài khoản (`FR-26`, `NFR-08`).
- **Test requirements**: Đạt kiểm định `PG-03` bởi `qa-security-devops`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Pending`
- **Pull request**: `Pending`
- **Evidence**: `Pending (docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md)`
- **Status**: `BACKLOG`

---

### `TASK-0401` — Phase 04: UI/UX, Design System & 26-Page User Flows
- **Task ID**: `TASK-0401`
- **SRS reference**: `SRS.docx` Mục 3, 4, 5, 6 (`PAGE-01`..`PAGE-26`, `NFR-01`, `NFR-03`, `NFR-04`)
- **Title**: Thiết kế Design System, 20+ Components, Wireframes 26 Trang, Ma trận Trạng thái UI & WCAG 2.2 AA
- **Description**: Biên soạn `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md` kế thừa thẩm mỹ *Cinematic Adventure + Glassmorphism + Editorial Typography* từ `index.html`, `index_bottom.html`, `styles.css`: chuẩn hóa Design Tokens (màu sắc kèm bảng kiểm chứng độ tương phản WCAG 2.2 AA, typography, spacing, glass blur), đặc tả 20+ reusable components (Mục 3.3 SRS), kiến trúc thông tin & bố cục wireframe cho toàn bộ 26 trang độc lập (`PAGE-01`..`PAGE-26`), ma trận 10 trạng thái UI (`loading`, `empty`, `error`, `offline/retry`, `sold-out`, `hold-expired`, `403`, `404`, `500`, `success`), responsive breakpoints (`360px`, `390px`, `768px`, `1024px`, `1440px`) và sơ đồ User Flows.
- **Owner**: `frontend-ui-ux-engineer`
- **Priority**: `P0`
- **Dependencies**: `TASK-0002`
- **Allowed file scope**: `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`
- **Acceptance criteria**: Bao phủ đủ 26 trang (`PAGE-01`..`PAGE-26`) và 20+ components; không dùng dark pattern; trang `/checkout`, `/payment`, `/partner`, `/admin` ưu tiên độ rõ ràng; bảo toàn 100% file prototype gốc.
- **Security requirements**: Chặn lập chỉ mục SEO (`noindex, nofollow`) cho các trang cá nhân/thanh toán/đối tác/quản trị; không nhúng script CDN ngoài không kiểm soát.
- **Test requirements**: Đạt kiểm định `PG-04` (WCAG 2.2 AA, Responsive, SEO) bởi `qa-security-devops`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Working Tree (Pending commit approval)`
- **Pull request**: `Pending`
- **Evidence**: `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`, `docs/design-system/01-HOMEPAGE-COMPOSITION-AND-REUSABILITY-AUDIT.md`, `docs/design-system/02-DESIGN-SYSTEM-AND-COMPONENT-CONTRACTS.md`, `docs/design-system/03-INTERFACE-COVERAGE-AND-WIREFRAMES-SRS.md`, `src/styles/tokens.css` (`QA-FE-SPEC-01` PASS)
- **Status**: `IN_REVIEW`

---

### `TASK-0501` — Phase 05: API Contract Specification
- **Task ID**: `TASK-0501`
- **SRS reference**: `SRS.docx` Mục 14.3, `FR-01`..`FR-42`
- **Title**: Đặc tả Hợp đồng API RESTful (`/api/v1/*`), Error Model RFC 7807, Idempotency & Webhook HMAC
- **Description**: Biên soạn `docs/api/API_CONTRACT_SPECIFICATION.md` định nghĩa toàn bộ endpoints `/api/v1/*` cho 8 modules (`catalog`, `identity`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`), cấu trúc request/response JSON, quy tắc validation Zod, chuẩn phân trang/lọc/sắp xếp, bảng mã lỗi chuẩn RFC 7807 (`SOLD_OUT`, `HOLD_EXPIRED`, `IDEMPOTENCY_CONFLICT`, `INELIGIBLE_GUEST`, `TENANT_FORBIDDEN`...), cơ chế `Idempotency-Key` + `request_fingerprint`, rate-limit headers và giao thức xác minh chữ ký webhook HMAC.
- **Owner**: `backend-engineer`
- **Priority**: `P0`
- **Dependencies**: `TASK-0201`, `TASK-0301`
- **Allowed file scope**: `docs/api/API_CONTRACT_SPECIFICATION.md`
- **Acceptance criteria**: Mọi yêu cầu `FR-01`..`FR-42` và 26 trang đều có endpoint tương ứng với kiểu dữ liệu tiền tệ VND (`integer`) và phân quyền Role/Tenant rõ ràng.
- **Security requirements**: Không lộ stack trace; bắt buộc xác thực & kiểm tra ownership/tenant ở mọi endpoint ghi hoặc đọc dữ liệu nhạy cảm; rate limiting riêng cho `/auth`, `/bookings/holds`, `/webhooks`.
- **Test requirements**: Đạt kiểm định `PG-05` bởi `qa-security-devops`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Pending`
- **Pull request**: `Pending`
- **Evidence**: `Pending (docs/api/API_CONTRACT_SPECIFICATION.md)`
- **Status**: `BACKLOG`

---

### `TASK-0502` — Phase 01–05 QA, Security & Load Test Master Plan & Gate Verification
- **Task ID**: `TASK-0502`
- **SRS reference**: `SRS.docx` Mục 16, 17, 18, 19 (`TC-01`..`TC-16`, `NFR-01`..`NFR-08`)
- **Title**: Thiết kế Kế hoạch Kiểm thử Tổng thể (16 Kịch bản bắt buộc, OWASP ASVS L2, Load Test) & Kiểm định Gate Phase 01–05
- **Description**: Biên soạn `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` đặc tả kịch bản kiểm thử tự động (Unit, DB Integration, E2E, Concurrency) cho 16 trường hợp bắt buộc Mục 18 `SRS.docx`, danh mục kiểm tra bảo mật OWASP ASVS Level 2, kế hoạch k6 Load Testing (`1.000 CCU` tải chuẩn / `2.000 CCU` spike + Last-Seat Race), kế hoạch Backup/Restore Drill (`RPO <= 15m`, `RTO <= 60m`) và thực hiện rà soát nghiệm thu các tài liệu Phase 01–05.
- **Owner**: `qa-security-devops`
- **Priority**: `P0`
- **Dependencies**: `TASK-0101`, `TASK-0401`
- **Allowed file scope**: `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md`
- **Acceptance criteria**: Có đủ bước tái hiện, dữ liệu đầu vào, kỳ vọng kết quả DB/HTTP cho cả 16 kịch bản `TC-01`..`TC-16`, checklist ASVS L2 và thiết kế kịch bản k6 an toàn (chỉ chạy trên staging được cấp phép).
- **Security requirements**: Tuyệt đối không cấu hình bắn tải vào production hoặc bên thứ ba; không dùng dữ liệu PII/secret thật trong dữ liệu test.
- **Test requirements**: Kiểm chứng chéo với `TRACEABILITY_MATRIX.md` và `QUALITY_GATES.md`.
- **Base commit**: `9c3cf16`
- **Implementation commit**: `Pending`
- **Pull request**: `Pending`
- **Evidence**: `Pending (docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md)`
- **Status**: `READY`

---

### `TASK-0601`..`TASK-1201` — Implementation, Testing, Security, Load Test & Release Phases
*(Chi tiết 16 trường của các nhiệm vụ triển khai mã nguồn `TASK-0601`..`TASK-1201` đã được định nghĩa khung trên bảng tổng hợp Mục 1 và sẽ được mở khóa sang `READY` ngay khi hoàn tất `PG-01`..`PG-05` và nhận phê duyệt khởi tạo stack tại cổng Phase 06).*
