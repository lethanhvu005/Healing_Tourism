# AGENT PROTOCOL & CONTINUOUS ORCHESTRATION — HEALING TOURISM

> **Phiên bản**: 1.0 | **Điều phối trưởng**: `architect-leader` (`master-orchestrator`)  
> **Kế thừa và mở rộng**: [`.agents/context/HANDOFF_PROTOCOL.md`](../../.agents/context/HANDOFF_PROTOCOL.md)

---

## 1. Cấu Trúc Đội Ngũ Agent (Agent Team & Capability Mapping)

Hệ thống được điều phối bởi **`architect-leader`** thông qua cơ chế delegation chính thức của Google Antigravity (`invoke_subagent` và `send_message`) với **3 Agent thực thi cốt lõi** (cùng sự hỗ trợ của các Specialist Subagents đã cấu hình trong `.agents/agents/`):

| Core Agent ID (Section 4) | Vai trò & Trách nhiệm chính | Specialist Subagents tương ứng trong `.agents/agents/` | Vùng File Sở Hữu Độc Quyền (Allowed Write Scope) |
| :--- | :--- | :--- | :--- |
| **`architect-leader`** | Principal Software Architect, CTO, Tech Lead, PM, BA/SA, DB Architect & Orchestrator. Quản lý trạng thái tổng hợp, phân công nhiệm vụ, kiểm tra bằng chứng và phê duyệt chuyển pha. | `master-orchestrator` | `docs/project/**`, `.agents/context/**` |
| **`backend-engineer`** | Phân tích hệ thống/nghiệp vụ backend, thiết kế System & Database Architecture (ERD, Data Dictionary, Migration), đặc tả API Contract, lập trình Modular Monolith Backend (`catalog`, `identity`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`) và Unit/DB Integration Tests. | `senior-backend-engineer`, `system-database-architect`, `business-system-analyst` | `docs/specs/**`, `docs/architecture/**`, `docs/api/**`, `prisma/**`, `db/**`, `src/modules/**`, `src/server/**`, `src/app/api/**`, `tests/unit/**`, `tests/integration/**` |
| **`frontend-ui-ux-engineer`** | Thiết kế UI/UX, Design System (*Cinematic Nature + Glassmorphism + Editorial Typography*), Wireframes, User Flows cho 26 trang (`PAGE-01`..`PAGE-26`), lập trình Frontend đa trang, tối ưu Core Web Vitals & WCAG 2.2 AA. | `senior-frontend-engineer`, `product-ui-ux-designer` | `docs/design-system/**`, `docs/wireframes/**`, `src/app/(public\|customer\|partner\|admin)/**`, `src/components/**`, `src/hooks/**`, `src/styles/**`, `public/**` |
| **`qa-security-devops`** | Kiểm thử tích hợp/E2E/Concurrency (16 kịch bản bắt buộc `TC-01`..`TC-16`), rà soát bảo mật OWASP ASVS Level 2, thiết lập CI/CD, Observability (RED metrics, SLOs), Backup/DR Drill và Load Testing (`1.000 CCU` / `2.000 Spike`). | `qa-security-reviewer`, `devops-performance-engineer` | `docs/qa/**`, `docs/security/**`, `docs/devops/**`, `tests/e2e/**`, `tests/concurrency/**`, `tests/security/**`, `.github/workflows/**`, `scripts/**`, `.env.example` |

> **Ràng buộc bất biến về vùng file**: Không Agent nào được phép xóa hoặc ghi đè các file giao diện mẫu gốc ở thư mục root (`index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**`, `SRS.docx`).

---

## 2. Cơ Chế Cấp Quyền Nhận Nhiệm Vụ Độc Quyền (Exclusive Task Claim & Lease Lock)

Để ngăn chặn hai tiến trình thực thi hoặc hai lần Automation nhận cùng một nhiệm vụ hoặc ghi đè cùng một file/migration:

1. **Single Owner Invariant**: Mỗi nhiệm vụ trên `docs/project/TASK_BOARD.md` chỉ có **duy nhất 1 `Owner`** tại một thời điểm.
2. **Time-Bounded Lease Lock**:
   - Trước khi giao nhiệm vụ (`DISPATCH`), `architect-leader` ghi bản ghi cấp quyền (Lease Claim) vào bảng **Active Task Leases** trong `docs/project/AGENT_HANDOFF.md` gồm:
     - `Lease ID`: `LEASE-<TaskID>-<TimestampUTC>`
     - `Task ID`: Mã nhiệm vụ
     - `Claimed By`: `backend-engineer` | `frontend-ui-ux-engineer` | `qa-security-devops`
     - `Claimed At (UTC)` & `Expires At (UTC)` (TTL mặc định: `30 phút` cho một chu kỳ thực thi).
     - `Locked File Glob`: Danh sách đường dẫn file đang khóa.
     - `Lease Status`: `ACTIVE` | `RELEASED` | `EXPIRED`.
3. **Zero Overlapping Write Scope**:
   - Hai nhiệm vụ chỉ được chạy song song khi `Locked File Glob` của chúng **hoàn toàn rời nhau** (ví dụ: `backend-engineer` ghi `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md` song song với `frontend-ui-ux-engineer` ghi `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`).
   - Khi bước vào giai đoạn viết mã nguồn ứng dụng (`Phase 06`–`Phase 07`), nếu hai Agent cùng làm việc trên code, bắt buộc sử dụng `Workspace: "share"` (Git worktree) hoặc nhánh độc lập (`feat/<phase>-<task-id>-<agent>`).

---

## 3. Chu Trình Điều Phối Liên Tục (Continuous Orchestration Cycle A → G)

Trong mỗi chu kỳ kích hoạt, `architect-leader` thực thi tuần tự 7 bước:

- **A. DISCOVER**: Kiểm tra Git working tree, current branch, remote commits, GitHub Issues/PRs/CI (nếu khả dụng) và đọc các checkpoint trong `docs/project/PROJECT_STATUS.md`.
- **B. RECONCILE**: Đối chiếu bằng chứng file/commit/test thực tế với `docs/project/TASK_BOARD.md`. Nếu có commit mới làm mất hiệu lực bài test hoặc review trước đó, chuyển nhiệm vụ liên quan sang `REOPENED` hoặc `TESTING`.
- **C. PLAN**: Chọn các nhiệm vụ ở trạng thái `READY` có độ ưu tiên cao nhất (`P0` trước) mà toàn bộ `Dependencies` đã đạt `VERIFIED`/`DONE`.
- **D. DISPATCH**: Cấp Lease Lock trong `AGENT_HANDOFF.md` và gọi `invoke_subagent` (hoặc `send_message` tới subagent đang hoạt động) kèm gói **[HANDOFF PACKET]** chuẩn.
- **E. VERIFY**: Kiểm tra sản phẩm bàn giao của Subagent (file thực tế tồn tại, đầy đủ nội dung theo SRS, lệnh build/lint/test thực thi với exit code `0`, không vi phạm Rules).
- **F. CONTINUE**: Giải phóng Lease Lock (`RELEASED`), cập nhật nhiệm vụ sang `VERIFIED`/`DONE`, mở khóa nhiệm vụ phụ thuộc tiếp theo sang `READY` và tiếp tục thực thi ngay nếu nằm trong phạm vi an toàn đã được phê duyệt.
- **G. CHECKPOINT**: Cập nhật checkpoint của từng Agent trong `docs/project/PROJECT_STATUS.md` và `docs/project/TASK_BOARD.md` để phiên làm việc kế tiếp nối tiếp chính xác 100%.

---

## 4. Giao Thức Tự Động Hóa Định Kỳ (15-Minute Automation Protocol)

Theo Mục 10 của đặc tả điều phối:
1. **Công cụ hỗ trợ trong Antigravity**: Hệ thống hỗ trợ công cụ `schedule` (Cron / Timer trong phiên) và skill `/automation` / lệnh `/schedule` để người dùng thiết lập tác vụ chạy nền định kỳ.
2. **Cấu hình khuyến nghị cho giai đoạn phát triển**:
   - Chu kỳ kiểm tra: **`*/15 * * * *`** (15 phút/lần, jittered, `ExactTiming: false`).
   - **Ngăn chạy chồng lấn (No Concurrent Run Guard)**: Khi khởi động, kiểm tra `Active Task Leases` trong `docs/project/AGENT_HANDOFF.md` và trạng thái tiến trình. Nếu phiên trước vẫn còn Lease `ACTIVE` chưa hết hạn (`now < expires_at`), kết thúc ngay chu kỳ mà không khởi chạy phiên trùng.
   - **Low-Cost Preflight Check**: Chạy `git status -sb` và đọc `docs/project/PROJECT_STATUS.md` + `docs/project/TASK_BOARD.md` trước. Nếu không có commit mới, không có PR/Issue mới và không có nhiệm vụ ở trạng thái `READY` (hoặc đang dừng ở cổng chờ người dùng phê duyệt `BLOCKED_ON_USER_APPROVAL`), kết thúc chu kỳ ngay lập tức để tiết kiệm tài nguyên.
   - **Giới hạn an toàn mỗi chu kỳ (Cycle Quota)**:
     - Tối đa `3` nhiệm vụ được điều phối trong 1 chu kỳ tự động.
     - Thời gian tối đa mỗi chu kỳ: `12 phút` (nhỏ hơn khoảng cách 15 phút).
     - Không tự tạo Automation mới từ bên trong một Automation đang chạy; không dùng vòng lặp `while-true` hoặc `sleep` vô hạn trong shell.
