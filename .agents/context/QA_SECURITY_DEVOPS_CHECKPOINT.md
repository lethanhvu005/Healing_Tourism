# QA, Security & DevOps Checkpoint — Healing Tourism

> **Agent ID**: `qa-security-devops`
> **Last Updated (UTC+7)**: `2026-11-29T21:24:00+07:00`
> **Monitored Repository**: `https://github.com/lethanhvu005/Healing_Tourism`

---

## 1. Last Verified Repository State (Baseline Snapshot)

| Thông số | Giá trị đã ghi nhận |
| :--- | :--- |
| **Branch** | `main` (`origin/main`) |
| **Last Tested Commit SHA** | `9c3cf16cadaae77e864b1505640acd766a0448a7` |
| **Last Commit Title** | `feat(agents): add 8 custom Antigravity agents, governance context, and architecture audit report` |
| **Open Pull Requests** | `0` (`[]`) |
| **Open Issues** | `0` (`[]`) |
| **Active CI Workflows** | `0` (`[]`) |
| **Tasks in `IN_REVIEW` / `TESTING`** | `T1-01-FE` / `TASK-0401` (`IN_REVIEW` $\rightarrow$ Đã kiểm định độc lập và đề xuất **`VERIFIED`** cho Gate `PG-04` ở cấp độ Đặc tả Design System & CSS Tokens `src/styles/tokens.css`) |
| **Baseline Test Suite Command** | `python tests/qa_baseline_runner.py` |
| **Baseline Test Suite Summary** | `10` tests run: `4 PASS` (`QA-GOV-01`, `QA-GOV-02`, `QA-SEC-01`, `QA-FE-SPEC-01`), `6 FAIL` (phát hiện 9 lỗi/khoảng cách `BUG-SEC-001`..`BUG-DEVOPS-009` trên prototype HTML tĩnh cần đóng khi lên code ReactJS (Vite + React Router) & Django 5.2 LTS/Backend) |
| **Overall Release Readiness** | **`NOT_READY` / `BLOCKED_FOR_PRODUCTION`** (Chờ `backend-engineer` hoàn tất `TASK-0101`..`TASK-0601`) |

---

## 2. Open Defects & Quality Gate Blockers Tracking

| Bug ID | Severity | File / Phạm vi | Tóm tắt lỗi | Owner | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BUG-SEC-001` | **High (`P1`)** | `index_bottom.html:1829, 2856-2880` | DOM-based XSS trong `showToast(message)` qua `toast.innerHTML` khi hiển thị tên người dùng từ `#planner-user-name`. | `senior-frontend-engineer` | `OPEN` |
| `BUG-BIZ-002` | **Critical (`P0`)** | `index_bottom.html:1748-1843, 2762-2860` | Tính giá bằng USD phía client và giả lập xác nhận đặt tour thành công khi chưa có Backend, kiểm tra tuổi/điều kiện và `inventory_holds`. | `senior-backend-engineer` + `senior-frontend-engineer` | `OPEN` |
| `BUG-ARCH-003` | **Critical (`P0`)** | `index.html`, `index_bottom.html`, repo root | Chưa khởi tạo ứng dụng 26 routes độc lập, Backend 8 modules và PostgreSQL 24 bảng. | `system-database-architect` + `senior-backend-engineer` + `senior-frontend-engineer` | `OPEN` (Chờ thực thi `T1-01`) |
| `BUG-SEC-004` | **High (`P1`)** | `index_bottom.html:14` & 24 URLs | Phụ thuộc `https://cdn.tailwindcss.com` lúc runtime (không SRI/CSP) và 24 URL ảnh ngoài từ `images.unsplash.com`. | `senior-frontend-engineer` | `OPEN` |
| `BUG-BIZ-005` | **High (`P1`)** | `index.html:154-183`, `index_bottom.html:1447-1458, 2103-2158` | Số liệu `300+`, `50K+`, `4.8` và 6 bài đánh giá `"Verified Trail"` cố định chưa kết nối DB hoặc gắn nhãn `[Dữ liệu Demo]`. | `senior-backend-engineer` + `senior-frontend-engineer` | `OPEN` |
| `BUG-UI-006` | **Medium (`P2`)** | `index.html:21, 38-60, 128-220`, `index_bottom.html:1632-1633` | Liên kết `href="#"`, nút `.card-expand-btn` và `.hotspot` chưa có sự kiện; nút `Privacy Policy` & `Terms` chỉ hiện toast 1 dòng. | `senior-frontend-engineer` | `OPEN` |
| `BUG-A11Y-007` | **Medium (`P2`)** | `index_bottom.html:1829-1830, 2691-2718`, `styles.css:17-34, 106` | Thiếu `<label>` cho 2 input form, thiếu Focus Trap trong modal, thiếu `prefers-reduced-motion`, navbar Hero tràn ngang trên màn hình `360px`/`390px`. | `product-ui-ux-designer` + `senior-frontend-engineer` | `OPEN` |
| `BUG-PERF-008` | **Medium (`P2`)** | `background.jpg`, `assets/*.jpg`, `styles.css:56` | Ảnh nền và tài nguyên JPEG nặng `2.02 MB`–`3.35 MB` chưa có bản AVIF/WebP và `srcset`/`sizes` tối ưu LCP. | `senior-frontend-engineer` | `OPEN` |
| `BUG-DEVOPS-009` | **High (`P1`)** | Repo root | Thiếu `.gitignore`, `.env.example` và `.github/workflows/ci.yml`. | `devops-performance-engineer` | `OPEN` |

---

## 3. Quy Tắc Cho Các Chu Kỳ Tự Động Tiếp Theo (15-Minute Automation Idempotency Rule)

Khi chu kỳ tự động 15 phút (`qa-security-devops`) được kích hoạt:
1. Đọc file `.agents/context/QA_SECURITY_DEVOPS_CHECKPOINT.md` này và lấy `Last Tested Commit SHA`.
2. Chạy `git fetch origin --prune`, `git rev-parse HEAD`, `git status -sb`, `gh pr list --state open`, và đọc `.agents/context/TASK_BOARD.md`.
3. **Nếu tất cả các điều kiện sau đều đúng**:
   - `HEAD` commit SHA vẫn trùng với `Last Tested Commit SHA` (`9c3cf16cadaae77e864b1505640acd766a0448a7`),
   - Không có thay đổi mã nguồn mới trong `src/**`, `backend/apps/*/migrations/**`, `index.html`, `index_bottom.html`, `styles.css`,
   - Không có Pull Request mới hoặc vừa cập nhật,
   - Không có nhiệm vụ nào trên `TASK_BOARD.md` vừa chuyển sang trạng thái `IN_REVIEW` hoặc `TESTING`,
   $\rightarrow$ **Dừng ngay lập tức và trả về `NO_WORK`** (theo đúng Mục 14: không chạy lại toàn bộ test suite vô ích, không tự tạo commit, không tạo báo cáo trùng lặp).
4. **Chỉ khi có commit mới, PR mới hoặc task chuyển sang `IN_REVIEW` / `TESTING`**:
   - Chạy các bài kiểm thử phù hợp với phạm vi thay đổi,
   - Kiểm tra lại các bug `BUG-SEC-001`..`BUG-DEVOPS-009` liên quan,
   - Cập nhật `Last Tested Commit SHA` và bằng chứng mới vào file checkpoint này.
