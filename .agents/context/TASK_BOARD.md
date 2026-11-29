# Multi-Agent Task Board — Healing Tourism

> **Quy ước trạng thái**: `DONE` (Đã hoàn thành & có bằng chứng) | `IN_PROGRESS` (Đang thực hiện) | `READY` (Đã có đặc tả, chờ phê duyệt triển khai) | `PENDING` (Chờ giai đoạn trước) | `BLOCKED` (Đang bị chặn).

## Giai đoạn 0: Thiết lập Multi-Agent, Rà soát Repository & Kiến trúc (Hiện tại)

| Task ID | Nhiệm vụ | Agent phụ trách | Skills sử dụng | Trạng thái | Bằng chứng / Đầu ra |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T0-01` | Đọc & kiểm tra tương thích 10 Rules và 23 Skills với Google Antigravity | `master-orchestrator` | `repository-audit` | `DONE` | 10 Rules (`15.1 KB`) & 23 Skills tương thích 100% |
| `T0-02` | Tạo 8 Custom Agents chuẩn YAML frontmatter trong `.agents/agents/` | `master-orchestrator` | `repository-audit` | `DONE` | `.agents/agents/*.md` (8 agents) |
| `T0-03` | Thiết lập Shared Context, Handoff Protocol, Task Board, Decision Log, Quality Gates | `master-orchestrator` | `product-delivery` | `DONE` | `.agents/context/*.md` (5 files) |
| `T0-04` | Kiểm tra cú pháp YAML, đường dẫn và chạy thử delegation không phá hủy dữ liệu | `master-orchestrator` + `qa-security-reviewer` | `code-review`, `repository-audit`, `accessibility-seo` | `DONE` | YAML Validator Exit Code `0`; Subagent `4800e7bd-af37-43bf-95a6-cc4c4d9365a2` PASS |
| `T0-05` | Rà soát `SRS.docx`, `index.html`, `index_bottom.html`, `styles.css` & lập báo cáo Audit | `master-orchestrator` + `business-system-analyst` | `repository-audit`, `product-delivery` | `DONE` | `docs/architecture/REPOSITORY_AUDIT_AND_ROADMAP.md` (Phần I) |
| `T0-06` | Đề xuất kiến trúc Full-stack Modular Monolith & Kế hoạch phát triển theo Vertical Slice | `master-orchestrator` + `system-database-architect` | `system-architecture`, `database-migration` | `DONE` | `docs/architecture/REPOSITORY_AUDIT_AND_ROADMAP.md` (Phần II & III) |
| `T0-07` | Kiểm toán QA/Security/DevOps cơ sở trên commit `9c3cf16`, lập Test Strategy 18 kịch bản SRS, báo cáo ASVS L2, k6 staging script & thiết lập Automation 15 phút | `qa-security-reviewer` + `devops-performance-engineer` (`qa-security-devops`) | `test-strategy`, `security-review`, `code-review`, `privacy-compliance`, `load-testing`, `ci-cd-release`, `observability-recovery` | `DONE` | `tests/qa_baseline_runner.py`, `docs/qa/*`, `docs/security/*`, `docs/devops/*`, `scripts/load-test/*`, `.agents/context/QA_SECURITY_DEVOPS_CHECKPOINT.md` |

---

## Giai đoạn 1: MVP — Nền tảng Khám phá & Đặt Tour Cốt lõi (Chờ phê duyệt)

| Task ID | Vertical Slice | Agent chủ trì | Agent phối hợp | Skills trọng tâm | Trạng thái | Gate kiểm định |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `T1-01` | **Slice 1 — Foundation & Design System**: Khởi tạo Next.js + TypeScript + PostgreSQL + Prisma, bảo toàn prototype gốc, chuẩn hóa Design System tokens & layout đa trang | `system-database-architect` | `product-ui-ux-designer`, `senior-frontend-engineer`, `devops-performance-engineer` | `system-architecture`, `database-migration`, `ui-ux`, `ci-cd-release` | `IN_PROGRESS` | `QG-01` (Build, Lint, Typecheck, Migration Dry-Run) |
| `T1-01-FE` | **Slice 1 (Frontend UI/UX Spec & Tokens)**: Rà soát & ghép nối cấu trúc Trang chủ (`index.html` Phần trên + `index_bottom.html` Phần dưới), trích xuất `src/styles/tokens.css`, đặc tả 22 components, 26 routes + Admin/Partner views & 11 system states truy vết SRS | `senior-frontend-engineer` + `product-ui-ux-designer` | `system-database-architect`, `qa-security-reviewer` | `ui-ux`, `frontend-implementation`, `accessibility-seo` | `IN_REVIEW` | `QG-E` (`docs/design-system/01..03.md`, `src/styles/tokens.css`) |
| `T1-02` | **Slice 2 — Public Discovery & Tour Catalog**: Trang chủ (`/`), Khám phá (`/explore`), Danh sách & Chi tiết Tour (`/tours`, `/tours/[slug]`), Điểm đến (`/destinations`), Trải nghiệm (`/activities`), Tìm kiếm & Bộ lọc URL (`/search`) | `senior-backend-engineer` | `senior-frontend-engineer`, `product-ui-ux-designer`, `qa-security-reviewer` | `tour-catalog`, `backend-api`, `frontend-implementation`, `accessibility-seo` | `PENDING` | `QG-02` (API Contract, SEO, WCAG 2.2 AA, p95 Read <= 300ms) |
| `T1-03` | **Slice 3 — Identity, Auth & RBAC**: Đăng ký, Đăng nhập, Quên mật khẩu, Hồ sơ (`/login`, `/register`, `/profile`), Yêu thích (`/favorites`), Phân quyền 6 vai trò & MFA cho Admin | `senior-backend-engineer` | `senior-frontend-engineer`, `qa-security-reviewer` | `identity-access`, `security-review`, `privacy-compliance` | `PENDING` | `QG-03` (Authz Matrix, Cross-Role Negative Tests, Session Security) |
| `T1-04` | **Slice 4 — Departures, Packages & Atomic Booking Engine**: Lịch khởi hành, Gói dịch vụ, Kiểm tra điều kiện tham gia/độ tuổi, Giữ chỗ nguyên tử TTL (`inventory_holds`), Đặt tour (`/checkout`) & Snapshot giá VND | `senior-backend-engineer` | `system-database-architect`, `senior-frontend-engineer`, `qa-security-reviewer` | `booking-inventory`, `database-migration`, `test-strategy` | `PENDING` | `QG-04` (Last-Seat Concurrency Test, Snapshot Invariant, Hold Expiry) |
| `T1-05` | **Slice 5 — Customer Bookings, Admin Dashboard & Basic CMS**: Quản lý đơn khách hàng (`/my-bookings`, `/my-bookings/[id]`), Admin Dashboard (`/admin`), Quản lý Tour/Lịch/Đơn & CMS tĩnh (`/blog`, `/about`, `/contact`, `/faq`, `/policies`) | `senior-backend-engineer` | `senior-frontend-engineer`, `content-customer-ops`, `qa-security-reviewer` | `admin-marketplace`, `content-customer-ops`, `security-review` | `PENDING` | `QG-05` (RBAC Isolation, Audit Logging, XSS Sanitization) |

---

## Giai đoạn 2: Production Readiness — Thanh toán, Hoàn tiền, Vận hành & Chịu tải

| Task ID | Vertical Slice | Agent chủ trì | Agent phối hợp | Skills trọng tâm | Trạng thái | Gate kiểm định |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `T2-01` | **Slice 6 — Sandbox Payment, Webhooks & Reconciliation**: Tích hợp cổng thanh toán QR/Online Sandbox (`/payment`, `/booking-confirmation`), xác minh chữ ký webhook, chống trùng lặp, đối soát và xử lý thanh toán muộn (`EXCEPTION_RECONCILE`) | `senior-backend-engineer` | `system-database-architect`, `qa-security-reviewer` | `payment-reconciliation`, `external-integrations`, `security-review` | `PENDING` | `QG-06` (Webhook Replay/Tamper Test, Late Payment Exception) |
| `T2-02` | **Slice 7 — Cancellation, Refunds, Vouchers & Durable Notifications**: Luồng yêu cầu hủy tour, tính hoàn tiền theo snapshot chính sách, phê duyệt hoàn tiền, mã giảm giá (`coupons`) và thông báo email qua Outbox | `senior-backend-engineer` | `senior-frontend-engineer`, `qa-security-reviewer` | `booking-inventory`, `payment-reconciliation`, `content-customer-ops` | `PENDING` | `QG-07` (Refund Cap Invariant, Voucher Race Condition, Outbox Retry) |
| `T2-03` | **Slice 8 — Reviews, Interactive Map & Customer Support**: Đánh giá xác thực sau chuyến đi (`reviews`), bản đồ điểm đến đã xác minh (Leaflet/OpenStreetMap), hệ thống ticket hỗ trợ (`support_tickets`) | `senior-frontend-engineer` | `senior-backend-engineer`, `qa-security-reviewer` | `content-customer-ops`, `external-integrations`, `accessibility-seo` | `PENDING` | `QG-08` (Verified-Order Review Gate, Map Safety Policy) |
| `T2-04` | **Slice 9 — Observability, Backup/DR Drill & Staging Load Test (1.000/2.000 CCU)**: Thiết lập RED metrics, cảnh báo SLO, diễn tập backup/restore và chạy k6 load test trên staging được cấp phép | `devops-performance-engineer` | `system-database-architect`, `qa-security-reviewer` | `observability-recovery`, `performance-optimization`, `load-testing`, `ci-cd-release` | `PENDING` | `QG-09` (Restore Drill RPO/RTO, Staging Benchmark Report) |

---

## Giai đoạn 3 & 4: Partner Marketplace & Travel Ecosystem (Mở rộng sau khi Core ổn định)

| Task ID | Vertical Slice | Agent chủ trì | Skills trọng tâm | Trạng thái |
| :--- | :--- | :--- | :--- | :--- |
| `T3-01` | **Slice 10 — Partner Portal & Multi-Tenant Onboarding (`/partner`)**: Đăng ký đối tác, xác minh pháp lý/an toàn, đăng tour chờ duyệt, quản lý sức chứa & đơn thuộc tenant | `senior-backend-engineer` + `senior-frontend-engineer` | `admin-marketplace`, `identity-access`, `security-review` | `PENDING` |
| `T3-02` | **Slice 11 — Commission & Partner Settlement Ledger**: Tính hoa hồng, đối soát kỳ thanh toán (`partner_settlements`) và báo cáo doanh thu đối tác | `senior-backend-engineer` + `qa-security-reviewer` | `admin-marketplace`, `payment-reconciliation` | `PENDING` |
| `T4-01` | **Slice 12 — Ecosystem Adapters (Feature-Flagged)**: Adapter tích hợp phương tiện, lưu trú, combo, gợi ý cá nhân hóa (chỉ mở khi có yêu cầu và nguồn cung) | `system-database-architect` + `senior-backend-engineer` | `external-integrations`, `system-architecture` | `PENDING` |
