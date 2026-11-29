# Quality Gates & Verification Matrix — Healing Tourism

Mỗi Vertical Slice phải vượt qua đầy đủ các chốt kiểm định (**Quality Gates**) dưới đây trước khi được đánh dấu `DONE` trên `TASK_BOARD.md`.

---

## 1. Các Cổng Kiểm Định Bắt Buộc Theo Từng Slice (Slice Quality Gates)

| Gate ID | Tên Gate | Đơn vị kiểm định | Tiêu chí đạt (Pass Criteria) | Điều kiện chặn (Blocker / Fail) |
| :--- | :--- | :--- | :--- | :--- |
| **QG-A** | **Spec & Contract Gate** | `business-system-analyst` + `system-database-architect` | Có đầy đủ User Story, `Given/When/Then`, RBAC matrix, API schema, DB constraints & migration rollback plan. | Thiếu xử lý ngoại lệ, dùng float cho tiền VND, hoặc lấy giá từ client. |
| **QG-B** | **Code & Build Gate** | `senior-backend-engineer` + `senior-frontend-engineer` | Install từ lockfile, `lint`, `typecheck` (`strict`), `build` và `migration dry-run` đều đạt exit code `0`. | Tắt rule linter/typecheck (`@ts-ignore` vô lý), build lỗi hoặc migration phá hủy dữ liệu. |
| **QG-C** | **Functional & Concurrency Gate** | `qa-security-reviewer` | Unit tests, DB integration tests và E2E tests PASS; vượt qua 16 kịch bản bắt buộc trong Mục 18 `SRS.docx` (đặc biệt là `last-seat race` và `duplicate/late webhook`). | Oversell dù chỉ 1 chỗ, tạo 2 đơn trùng lặp khi bấm đúp, hoặc sửa đơn đã đặt khi Admin đổi giá tour. |
| **QG-D** | **Security & Privacy Gate (OWASP ASVS L2)** | `qa-security-reviewer` | Deny-by-default RBAC + Tenant isolation (`Partner A` không đọc/sửa được dữ liệu `Partner B`), xác minh chữ ký webhook trên raw body, parameterized queries, output escaping, CSP/HSTS, không lộ PII/secret trong log. | Có bất kỳ lỗi bảo mật mức `Critical` (`P0`) hoặc `High` (`P1`) chưa được xử lý. |
| **QG-E** | **UI/UX, Accessibility & SEO Gate (WCAG 2.2 AA)** | `product-ui-ux-designer` + `qa-security-reviewer` | Responsive không tràn ngang ở `360px`, `390px`, `768px`, `1024px`, `1440px`; đạt độ tương phản WCAG 2.2 AA; điều hướng bàn phím & focus trap hoạt động; có đủ state `loading/empty/error/sold-out`; không index private routes. | Có nút bấm rỗng không hoạt động trong phạm vi cam kết, hiển thị số liệu/review giả không gắn nhãn demo, hoặc lỗi bàn phím/contrast. |
| **QG-F** | **Performance, Observability & DR Gate** | `devops-performance-engineer` | CWV p75 mục tiêu: `LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`. Có structured logs (`correlation_id`), health check, backup/restore drill đã thực nghiệm. Trên staging được cấp phép: `1.000 CCU` đạt `p95 read <= 300ms`, `booking internal p95 <= 800ms`, `5xx < 0.5%`. | Chưa chạy benchmark thực tế mà tự tuyên bố đạt tải, hoặc restore drill thất bại / sai lệch dữ liệu đối soát. |

---

## 2. Danh sách 16 Kịch bản Kiểm thử Bắt buộc (SRS Section 18 Traceability)

Mọi đợt kiểm thử tích hợp của `qa-security-reviewer` phải ghi nhận trạng thái thực tế (`PASS` / `FAIL` / `NOT_TESTED` kèm lệnh và exit code) cho 16 kịch bản sau:

1. `TC-01`: Khách tìm kiếm tour không tồn tại (hiển thị Empty State rõ ràng, gợi ý đặt lại bộ lọc, HTTP 200).
2. `TC-02`: Lịch khởi hành hết chỗ (chặn đặt, hiển thị trạng thái `Sold Out`, không tạo hold).
3. `TC-03`: Hai khách đặt cùng một chỗ cuối cùng tại cùng thời điểm (`1` thành công giữ chỗ, `1` nhận phản hồi hết chỗ `409 Conflict`, tổng `confirmed + active_holds <= capacity`).
4. `TC-04`: Mã giảm giá không hợp lệ, hết hạn hoặc vượt số lượt sử dụng (từ chối áp dụng, trả về mã lỗi rõ ràng).
5. `TC-05`: Thanh toán thất bại (giữ trạng thái đơn `PENDING_PAYMENT` đến khi hết hạn hold hoặc cho phép thử lại idempotent).
6. `TC-06`: Webhook thanh toán bị gửi lặp nhiều lần (xử lý idempotent theo `provider_event_id`, chỉ xác nhận đơn và ghi sổ cái đúng 1 lần).
7. `TC-07`: Số tiền hoặc loại tiền tệ trong webhook không khớp với đơn hàng (từ chối xác nhận tự động, chuyển sang `EXCEPTION_RECONCILE` và phát cảnh báo).
8. `TC-08`: Đơn hết hạn giữ chỗ (`TTL` 15 phút) (tự động giải phóng chỗ idempotent; nếu thanh toán muộn tới sau khi hết hạn thì đưa vào hàng đợi đối soát ngoại lệ).
9. `TC-09`: Khách gửi yêu cầu hủy tour (kiểm tra snapshot chính sách hủy tại thời điểm đặt, tính tiền hoàn dự kiến và chuyển nhân viên duyệt).
10. `TC-10`: Hoàn tiền một phần hoặc nhiều lần (tổng tiền hoàn lũy kế không bao giờ vượt quá số tiền đã thu thực tế).
11. `TC-11`: Đối tác (`Partner A`) cố tình truy cập/chỉnh sửa tour, lịch khởi hành hoặc đơn hàng của `Partner B` (chặn tại server với `403 Forbidden` / `404 Not Found` theo phạm vi tenant).
12. `TC-12`: Người dùng chưa đăng nhập hoặc `Customer`/`Partner` truy cập trái phép trang và API `/admin` (chặn `401`/`403`, ghi `audit_logs`).
13. `TC-13`: Mất kết nối mạng hoặc bấm nút đặt tour liên tục nhiều lần (form không mất dữ liệu đã nhập, `idempotency_key` chặn tạo đơn trùng).
14. `TC-14`: Tour bị tạm dừng hoặc hủy do điều kiện an toàn / cảnh báo thời tiết không bảo đảm (chặn mở bán mới, kích hoạt luồng thông báo & hoàn tiền/đổi lịch cho khách đã đặt).
15. `TC-15`: Khách không đáp ứng điều kiện độ tuổi / sức khỏe hoặc thiếu xác nhận của người giám hộ hợp pháp (chặn tạo đơn tại server).
16. `TC-16`: Quản trị viên chỉnh sửa giá tour hoặc chính sách hoàn hủy sau khi khách đã đặt (đơn hàng cũ giữ nguyên 100% giá và chính sách trong snapshot).

---

## 3. Trạng Thái Đánh Giá Cơ Sở Của `qa-security-devops` (Baseline Audit — Commit `9c3cf16`)

- **Ngày kiểm định**: `2026-11-29`
- **Branch / Commit SHA**: `main` / `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Lệnh kiểm thử đã chạy**: `python tests/qa_baseline_runner.py` (Exit Code: `1` — `3 PASS`, `6 FAIL` phát hiện các lỗi trên prototype tĩnh)
- **Tài liệu bằng chứng**:
  - `docs/qa/TEST_STRATEGY_AND_SRS_TRACEABILITY.md`
  - `docs/security/SECURITY_CODE_REVIEW_AND_ASVS_AUDIT.md`
  - `docs/devops/DEVOPS_OBSERVABILITY_DR_AND_PERFORMANCE_PLAN.md`
  - `.agents/context/QA_SECURITY_DEVOPS_CHECKPOINT.md`
  - `scripts/load-test/healing-tourism-staging.k6.js`

| Gate ID | Trạng thái trên `9c3cf16` | Bằng chứng & Điều kiện chặn hiện tại |
| :--- | :--- | :--- |
| **QG-A (Spec & Contract)** | **`PASS` (Phase 0)** | Đặc tả kiến trúc (`REPOSITORY_AUDIT_AND_ROADMAP.md`), `ADR-001`..`ADR-004`, 10 Rules, 24 Skills, 8 Agents và 11/11 file Golden Prototype đều toàn vẹn (`QA-GOV-01`, `QA-GOV-02` PASS). |
| **QG-B (Code & Build)** | **`BLOCKED`** | Chưa khởi tạo `package.json`, `prisma/schema.prisma`, `.gitignore`, `.github/workflows/ci.yml` (`BUG-ARCH-003`, `BUG-DEVOPS-009`). Chờ thực thi `T1-01`. |
| **QG-C (Functional & Concurrency)** | **`FAIL / BLOCKED`** | Prototype `index_bottom.html` đang tính giá bằng USD ở client và giả lập xác nhận đặt tour (`BUG-BIZ-002`); 16 kịch bản `TC-01`..`TC-16` chưa có Backend/DB để vượt qua. |
| **QG-D (Security & Privacy — ASVS L2)** | **`FAIL`** | Không có secret rò rỉ trong Git (`QA-SEC-01` PASS), nhưng phát hiện lỗ hổng **DOM-based XSS** mức High trong `showToast()` tại `index_bottom.html:2856-2880` (`BUG-SEC-001`) và nạp script `cdn.tailwindcss.com` lúc runtime không có SRI (`BUG-SEC-004`). |
| **QG-E (UI/UX, Accessibility & SEO)** | **`FAIL`** | Thiếu `<label>` cho 2 input trong `#planner-form`, thiếu Focus Trap modal, thiếu `prefers-reduced-motion`, navbar Hero `min-width: 480px` tràn trên màn hình `360px`/`390px` (`BUG-A11Y-007`), còn nút rỗng & số liệu cứng chưa gắn nhãn Demo (`BUG-BIZ-005`, `BUG-UI-006`). |
| **QG-F (Performance, Observability & DR)** | **`NOT_TESTED / BLOCKED`** | Đã chuẩn bị kịch bản k6 (`scripts/load-test/healing-tourism-staging.k6.js`) và kế hoạch DR (`RPO <= 15m`, `RTO <= 60m`), nhưng chưa có môi trường staging để chạy benchmark thực tế; phát hiện ảnh JPEG `2.02 MB`–`3.35 MB` chưa nén AVIF/WebP (`BUG-PERF-008`). |
