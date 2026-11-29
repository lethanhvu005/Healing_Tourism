# AGENT PROTOCOL & CONTINUOUS ORCHESTRATION — HEALING TOURISM

> **Phiên bản**: 2.0 (Django 5.2 LTS + ReactJS/Vite/TS + PostgreSQL 16) | **Điều phối trưởng**: `architect-leader`  
> **Single Source of Truth cho Task Board**: [`docs/project/TASK_BOARD.md`](./TASK_BOARD.md)

---

## 1. Cấu Trúc Đội Ngũ 4 Custom Agents Chính Thức (4-Agent Official Architecture)

Hệ thống thống nhất đúng **4 Custom Agents** trong `.agents/agents/` (đã loại bỏ hoàn toàn 8 Agent cũ để tránh xung đột):

| Official Agent ID | Vai trò & Trách nhiệm chính | Cấu hình `.agents/agents/` | Vùng File Sở Hữu Độc Quyền (Exclusive Write Scope) |
| :--- | :--- | :--- | :--- |
| **`architect-leader`** | Principal Software Architect, CTO & Master Orchestrator. Quản lý `docs/project/TASK_BOARD.md`, cập nhật ADR, chuẩn hóa OpenAPI 3.1 schema, phân công 3 Specialist Subagents, kiểm soát Exclusive Leases và Quality Gates. | `mainAgent: true`<br/>`subagent: false` | `docs/project/**`, `.agents/**`, `docs/architecture/**`, `docs/api/**`, `docs/specs/**` |
| **`backend-engineer`** | Xây dựng Backend Modular Monolith bằng **Python 3.13+ / Django 5.2 LTS / Django REST Framework / Psycopg 3 / PostgreSQL 16** gồm 8 domain apps (`identity`, `catalog`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`), Custom User Model, migrations, atomic booking holds, webhook HMAC, seed data và `pytest-django` tests. | `mainAgent: false`<br/>`subagent: true` | `backend/**`, `docs/specs/**`, `docs/architecture/**`, `docs/api/**`, `.agents/context/BACKEND_CHECKPOINT.md` |
| **`frontend-ui-ux-engineer`** | Xây dựng Frontend đa trang bằng **ReactJS + TypeScript Strict + Vite + React Router + Tailwind CSS Build-time + TanStack Query + React Hook Form + Zod** gồm 26 routes độc lập (`PAGE-01`..`PAGE-26`), 4 layouts (Public, Customer, Partner, Admin), Design System components, WCAG 2.2 AA và Vitest/RTL tests. | `mainAgent: false`<br/>`subagent: true` | `frontend/**`, `src/styles/tokens.css`, `docs/design-system/**`, `.agents/context/FRONTEND_CHECKPOINT.md` |
| **`qa-security-devops`** | Xây dựng `infrastructure/` (Docker Compose: `postgres`, `backend`, `frontend`, `nginx`), GitHub Actions CI/CD (`.github/workflows/ci.yml`), thực thi kiểm thử độc lập (`pytest-django`, `Vitest`, `Playwright`, PostgreSQL concurrency tests cho 16 kịch bản `TC-01`..`TC-16`), rà soát 9 lỗi Security Audit và OWASP ASVS Level 2. | `mainAgent: false`<br/>`subagent: true` | `infrastructure/**`, `.github/workflows/**`, `scripts/**`, `tests/**`, `docs/qa/**`, `docs/security/**`, `docs/devops/**`, `.gitignore`, `.env.example`, `.agents/context/QA_SECURITY_DEVOPS_CHECKPOINT.md` |

> **Ràng buộc bất biến về vùng file**: Không Agent nào được phép xóa hoặc ghi đè các file giao diện mẫu gốc ở thư mục root (`index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**`, `SRS.docx`).

---

## 2. Cơ Chế Cấp Quyền Nhận Nhiệm Vụ Độc Quyền (Exclusive Task Claim & Lease Lock)

1. **Single Owner Invariant**: Mỗi nhiệm vụ trên `docs/project/TASK_BOARD.md` chỉ có **duy nhất 1 `Owner`** tại một thời điểm.
2. **Time-Bounded Lease Lock**: Trước khi giao nhiệm vụ (`DISPATCH`), `architect-leader` ghi bản ghi cấp quyền vào bảng **Active Task Leases** trong `docs/project/AGENT_HANDOFF.md`.
3. **Zero Overlapping Write Scope**:
   - `backend-engineer` chỉ ghi trong `backend/**`.
   - `frontend-ui-ux-engineer` chỉ ghi trong `frontend/**`.
   - `qa-security-devops` chỉ ghi trong `infrastructure/**`, `.github/workflows/**`, `tests/**`, `docs/qa/**`, `docs/security/**`, `docs/devops/**`.
   - Sử dụng branch hoặc Git worktree (`Workspace: "share"` hoặc `"branch"`) khi cần cô lập thay đổi song song.

---

## 3. Chu Trình Điều Phối Tự Động (Autonomous Cycle)

Trong mỗi chu kỳ kích hoạt (bao gồm cơ chế Automation 15 phút hiện có):
`SYNC → DISCOVER → RECONCILE → CLAIM → IMPLEMENT → TEST → HANDOFF → CHECKPOINT → CONTINUE`

1. **SYNC & DISCOVER**: Kiểm tra `git status -sb`, `git log`, working tree, kết quả test/CI và đọc `docs/project/TASK_BOARD.md` + `PROJECT_STATUS.md`.
2. **RECONCILE**: Đối chiếu file và test thực tế trên đĩa với trạng thái trên `TASK_BOARD.md`. Không làm lại nhiệm vụ đã được kiểm chứng (`VERIFIED`/`DONE`).
3. **CLAIM & IMPLEMENT**: Chọn nhiệm vụ `READY` theo thứ tự ưu tiên, cấp Lease trong `AGENT_HANDOFF.md` và thực thi (hoặc ủy quyền qua `invoke_subagent`).
4. **TEST & HANDOFF**: Chạy lệnh lint, typecheck, migration check, unit/integration tests trên PostgreSQL thực tế; bàn giao bằng chứng lệnh và exit code `0` cho `qa-security-devops` kiểm định độc lập.
5. **CHECKPOINT & CONTINUE**: Cập nhật `docs/project/TASK_BOARD.md`, `PROJECT_STATUS.md`, `QUALITY_GATES.md` và tự động chuyển sang nhiệm vụ `READY` tiếp theo trong phạm vi đã được phê duyệt.
