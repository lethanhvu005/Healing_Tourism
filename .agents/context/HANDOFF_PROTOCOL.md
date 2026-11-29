# Multi-Agent Handoff Protocol & Git Isolation Workflow

## 1. Mô hình điều phối (Hub-and-Spoke Orchestration)

`master-orchestrator` đóng vai trò **Main Agent (Coordinator)** và điều phối 7 **Specialist Subagents** thông qua công cụ `invoke_subagent` và `send_message`:

```
                       ┌─────────────────────────┐
                       │   master-orchestrator   │
                       │  (Main Agent / Hub)     │
                       └────────────┬────────────┘
                                    │ invoke_subagent / send_message
       ┌───────────┬───────────┬────┴──────┬───────────┬───────────┬───────────┐
       ▼           ▼           ▼           ▼           ▼           ▼           ▼
  [business-   [system-   [product-   [senior-    [senior-    [qa-        [devops-
   system-      database-  ui-ux-      backend-    frontend-   security-   performance-
   analyst]     architect] designer]   engineer]   engineer]   reviewer]   engineer]
```

## 2. Cấu trúc gói bàn giao chuẩn (Standard Handoff Payload)

Mỗi khi `master-orchestrator` gọi `invoke_subagent`, phần `Prompt` truyền vào phải tuân thủ cấu trúc 6 mục sau:

```markdown
### [HANDOFF PACKET]
1. **Slice / Task ID**: <Mã task từ .agents/context/TASK_BOARD.md>
2. **Mục tiêu (Objective)**: <Mô tả ngắn gọn, rõ ràng kết quả cần đạt>
3. **Tài liệu đầu vào (Input Context)**:
   - `.agents/context/SHARED_CONTEXT.md`
   - <Danh sách file đặc tả / schema / code cần đọc>
4. **Skills bắt buộc kích hoạt**:
   - `.agents/skills/<skill-name>/SKILL.md`
5. **Phạm vi file được phép ghi/sửa (Allowed Write Scope)**:
   - <Danh sách đường dẫn hoặc glob cụ thể>
   - **Cấm sửa**: `index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**` (và các thư mục ngoài phạm vi).
6. **Điều kiện hoàn thành & Bằng chứng bàn giao (DoD & Evidence)**:
   - <Tiêu chí Given/When/Then, lệnh kiểm tra và output cần trả về>
```

Khi Subagent hoàn thành nhiệm vụ, phản hồi trả về cho `master-orchestrator` bắt buộc gồm:
1. **Danh sách file đã tạo/sửa** (kèm đường dẫn đầy đủ).
2. **Lệnh đã thực thi & Exit Code thực tế** (nếu có chạy kiểm tra).
3. **Bằng chứng đáp ứng Acceptance Criteria**.
4. **Rủi ro tồn đọng / Câu hỏi mở / Đề xuất cho Agent tiếp theo**.

## 3. Phân quyền vùng file (File Ownership Matrix) chống xung đột

| Custom Agent | Vùng file sở hữu (Write Scope) | Chế độ Workspace khi gọi `invoke_subagent` |
| :--- | :--- | :--- |
| `master-orchestrator` | `.agents/context/**`, `docs/orchestration/**` | Primary Workspace |
| `business-system-analyst` | `docs/specs/**`, `docs/prd/**`, `docs/use-cases/**` | `inherit` (hoặc `share`) |
| `system-database-architect` | `docs/architecture/**`, `docs/adr/**`, `docs/api/**`, `prisma/**`, `db/**` | `share` |
| `product-ui-ux-designer` | `docs/design-system/**`, `docs/wireframes/**`, `src/styles/tokens.css` | `inherit` (hoặc `share`) |
| `senior-backend-engineer` | `src/modules/**`, `src/server/**`, `src/app/api/**`, `tests/unit/**`, `tests/integration/**` | `share` hoặc `branch` |
| `senior-frontend-engineer` | `src/app/(public\|customer\|partner\|admin)/**`, `src/components/**`, `src/hooks/**`, `public/**` | `share` hoặc `branch` |
| `qa-security-reviewer` | `tests/**`, `docs/qa/**`, `docs/security/**`, `.agents/context/QUALITY_GATES.md` | `inherit` (Read-only trên `src/**`) |
| `devops-performance-engineer` | `.github/workflows/**`, `docker/**`, `infra/**`, `scripts/**`, `.env.example`, `docs/devops/**` | `share` hoặc `branch` |

## 4. Quy trình tránh xung đột mã nguồn bằng Git Branch & Worktree

1. **Chạy tuần tự cho các pha phụ thuộc (Sequential Pipeline)**:
   - `business-system-analyst` (Đặc tả) $\rightarrow$ `system-database-architect` & `product-ui-ux-designer` (Hợp đồng API, DB Schema & Design System) $\rightarrow$ `senior-backend-engineer` & `senior-frontend-engineer` (Triển khai) $\rightarrow$ `qa-security-reviewer` & `devops-performance-engineer` (Kiểm định & Vận hành).
2. **Chạy song song cô lập bằng Worktree / Share (`Workspace: "share"` hoặc `"branch"`)**:
   - Khi `senior-backend-engineer` và `senior-frontend-engineer` làm việc đồng thời trên cùng một Vertical Slice:
     - Gọi `invoke_subagent` với tham số `Workspace: "share"` (tạo working copy độc lập dùng chung kho lưu trữ Git, tương đương `git worktree`) hoặc `Workspace: "branch"`.
     - Quy ước đặt tên nhánh cho từng Slice và Agent:
       - `slice/<slice-number>-<slice-slug>/backend` (do `senior-backend-engineer` phụ trách)
       - `slice/<slice-number>-<slice-slug>/frontend` (do `senior-frontend-engineer` phụ trách)
       - `slice/<slice-number>-<slice-slug>/qa` (do `qa-security-reviewer` phụ trách)
3. **Hợp nhất có kiểm soát (Gated Merge)**:
   - Không Subagent nào được phép `git push --force`, `git reset --hard` hoặc tự đẩy thẳng lên `main`.
   - `master-orchestrator` kiểm tra `git diff` giữa các nhánh con, xác nhận không có xung đột file, chạy kiểm định qua `qa-security-reviewer` đạt Quality Gate rồi mới báo cáo người dùng phê duyệt trước khi commit/push.
