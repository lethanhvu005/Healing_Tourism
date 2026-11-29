# QUALITY GATES & DEFINITION OF DONE — HEALING TOURISM

> **Chốt chặn chất lượng bắt buộc cho toàn bộ 13 Giai đoạn (`Phase 00`..`Phase 12`)**  
> **Đồng bộ với**: [`.agents/context/QUALITY_GATES.md`](../../.agents/context/QUALITY_GATES.md)

---

## 1. Quy Tắc Cổng Chất Lượng Theo Giai Đoạn (Lifecycle Phase Gates `PG-00` → `PG-12`)

Không giai đoạn phụ thuộc nào được phép bắt đầu khi Quality Gate của giai đoạn tiên quyết chưa đạt trạng thái `PASSED` có bằng chứng thực tế. (Lưu ý: **Phase 03 — Database Design** và **Phase 04 — UI/UX Design System** được phép thực hiện song song sau khi **Phase 01 — Business & System Analysis** và **Phase 02 — System Architecture** đã đạt Gate).

| Gate ID | Giai đoạn (Lifecycle Phase) | Điều kiện Đạt (Pass Criteria & Required Evidence) | Trạng thái hiện tại |
| :--- | :--- | :--- | :---: |
| **PG-00** | **Phase 00: Repository Audit & Agent Setup** | 10 Rules, 23 Skills, Custom Agents hợp lệ; báo cáo Audit P0–P3; bộ 8 tài liệu `docs/project/*` đồng bộ; xác minh khả năng gọi 3 Agent (`backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`). | `PASSED` |
| **PG-01** | **Phase 01: Business Analysis & System Analysis** | Đặc tả đầy đủ 42 `FR`, 8 `NFR`, 23 Business Modules, ma trận RBAC 6 vai trò, quy tắc an toàn/độ tuổi/giám hộ, kiểm kê dữ liệu cá nhân (PII) và tiêu chí `Given/When/Then` cho 16 kịch bản kiểm thử bắt buộc trong `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md`. | `PASSED` |
| **PG-02** | **Phase 02: System Architecture & Technology Stack** | Kiến trúc Modular Monolith 8 modules, sơ đồ luồng giao dịch giữ chỗ/webhook, mô hình công suất `1.000 CCU` / `2.000 Spike`, connection pool budget, security boundary (OWASP ASVS L2) trong `docs/architecture/SYSTEM_ARCHITECTURE.md`. | `PASSED` |
| **PG-03** | **Phase 03: Database Architecture, ERD & Data Dictionary** | Sơ đồ ERD hoàn chỉnh và từ điển dữ liệu cho 36 bảng PostgreSQL (kiểu `BIGINT` cho VND, `TIMESTAMPTZ` UTC, `DATE` khởi hành, `CHECK` constraint tồn chỗ, `UNIQUE` idempotency, indexes, Expand/Contract migration plan) trong `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md`. | `PASSED` |
| **PG-04** | **Phase 04: UI/UX, Design System & User Flow** | Hệ thống Design Tokens (kiểm chứng độ tương phản WCAG 2.2 AA), đặc tả 22 UI components, kiến trúc thông tin & wireframe 26 trang (`PAGE-01`..`PAGE-26`), ma trận 10 trạng thái UI, responsive `360px`–`1440px` và User Flows trong `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`. | `PASSED` |
| **PG-05** | **Phase 05: API Contract** | Đặc tả REST API `/api/v1/*` cho toàn bộ 8 modules, payload schemas, chuẩn lỗi RFC 7807, phân trang/lọc/sắp xếp, rate limits, `Idempotency-Key` fingerprint và webhook HMAC verification trong `docs/api/API_CONTRACT_SPECIFICATION.md`, được QA/Security rà soát đạt chuẩn. | `PASSED` |
| **PG-06** | **Phase 06: Project Foundation & CI/CD** | *(Yêu cầu phê duyệt thay đổi stack trước khi cài đặt)* Khởi tạo project từ lockfile, cấu hình linter, `tsc --noEmit` (`strict`), Prisma schema & migration dry-run, GitHub Actions CI workflow chạy xanh, bảo toàn 100% file prototype gốc. | `PENDING` |
| **PG-07** | **Phase 07: Vertical Slice Development** | Hoàn thành các Vertical Slices cốt lõi (Catalog/Search, Auth/RBAC, Departures/Atomic Booking Hold, Sandbox Payment/Webhook/Refund, Customer/Admin Portal, CMS/Reviews/Support, Partner Portal) với Unit + DB Integration Tests PASS trên từng slice. | `PENDING` |
| **PG-08** | **Phase 08: Integration Testing** | Toàn bộ 16 kịch bản kiểm thử bắt buộc (`TC-01`..`TC-16`) trong Mục 18 `SRS.docx` đều đạt `PASS` với log lệnh và exit code `0` thực tế (bao gồm `last-seat race` và `duplicate/late webhook`). | `PENDING` |
| **PG-09** | **Phase 09: Security Review** | Đạt checklist OWASP ASVS Level 2 & Privacy Compliance: `0` lỗi bảo mật `Critical (P0)` hoặc `High (P1)`, kiểm thử âm tính RBAC & cross-tenant isolation (`TC-11`, `TC-12`) PASS, không lộ secret/PII. | `PENDING` |
| **PG-10** | **Phase 10: Performance Optimization & Load Testing** | Đo đạc CWV (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), `EXPLAIN (ANALYZE, BUFFERS)` cho các truy vấn nóng, và kịch bản benchmark `1.000 CCU` / `2.000 Spike` trên môi trường staging được cấp phép đạt `p95 read <= 300ms`, `booking <= 800ms`, `5xx < 0.5%`, `0` overbooking. | `PENDING` |
| **PG-11** | **Phase 11: Production Readiness** | Kiểm tra tách biệt môi trường `dev/staging/prod`, health/readiness probes, RED metrics & cảnh báo SLO, diễn tập Backup & Restore Drill đạt `RPO <= 15m` / `RTO <= 60m`, Runbook xử lý sự cố và kế hoạch Rollback. | `PENDING` |
| **PG-12** | **Phase 12: Final Acceptance** | Nghiệm thu toàn bộ 15 tiêu chí Mục 19 và 19 hạng mục bàn giao Mục 21 `SRS.docx`. Không có nút rỗng, không dữ liệu giả không gắn nhãn, CI nhánh tích hợp xanh. | `PENDING` |

---

## 2. Ma Trận 16 Kịch Bản Kiểm Thử Bắt Buộc (SRS Section 18 Verification Matrix)

| Mã TC | Kịch bản kiểm thử bắt buộc (SRS Mục 18) | Yêu cầu liên quan | Trạng thái Spec/Test Plan | Trạng thái Thực thi Code | Bằng chứng (Command / File) |
| :---: | :--- | :--- | :---: | :---: | :--- |
| `TC-01` | Khách tìm kiếm tour không tồn tại (Empty State + Reset filter) | `FR-03`, `FR-09`, `NFR-07` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-02` | Lịch khởi hành hết chỗ (Chặn đặt, hiển thị `Sold Out`) | `FR-14`, `FR-17` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-03` | Hai khách đặt cùng một chỗ cuối cùng tại cùng thời điểm (`1` thành công, `1` nhận `409 Conflict`, `0` oversell) | `FR-14`, `FR-17` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-04` | Mã giảm giá không hợp lệ / hết hạn / hết lượt dùng | `FR-19`, `FR-38` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-05` | Thanh toán thất bại (Giữ trạng thái chờ trong TTL hoặc cho phép thử lại an toàn) | `FR-20`, `FR-22` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-06` | Webhook thanh toán bị gửi lặp nhiều lần (Idempotent theo `provider_event_id`) | `FR-22`, `NFR-02` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-07` | Số tiền thanh toán trong webhook không khớp với đơn hàng (`EXCEPTION_RECONCILE`) | `FR-19`, `FR-22` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-08` | Đơn hết hạn giữ chỗ (Tự động thu hồi chỗ; nếu webhook tới muộn thì đưa vào đối soát ngoại lệ) | `FR-17`, `FR-20`, `FR-22` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-09` | Khách hủy tour (Kiểm tra snapshot chính sách hủy, tính tiền hoàn dự kiến) | `FR-20`, `FR-23` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-10` | Hoàn tiền một phần hoặc nhiều lần (Tổng tiền hoàn lũy kế `<=` số tiền thực thu) | `FR-23`, `FR-35` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-11` | Đối tác truy cập dữ liệu của đối tác khác (Chặn cross-tenant IDOR tại server `403`/`404`) | `FR-37`, `FR-41`, `FR-42` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-12` | Người dùng truy cập trái phép trang quản trị `/admin` (Chặn `401`/`403` + ghi `audit_logs`) | `FR-41`, `NFR-02` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-13` | Mất kết nối mạng hoặc bấm đúp khi đặt tour (Bảo toàn dữ liệu form + `Idempotency-Key` chống tạo đơn trùng) | `FR-17`, `NFR-07` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-14` | Tour bị hủy do điều kiện tổ chức / thời tiết không bảo đảm (Chặn bán mới + kích hoạt thông báo & hoàn tiền) | Section 13, `FR-23`, `FR-30` | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-15` | Khách không đáp ứng điều kiện tham gia / độ tuổi / thiếu xác nhận giám hộ (Chặn đặt tại server) | `FR-11`, `FR-16`, `FR-18`, Sec 13 | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |
| `TC-16` | Quản trị viên chỉnh sửa giá sau khi khách đã đặt (Đơn cũ giữ nguyên 100% snapshot giá & chính sách) | `FR-19`, Section 15 | `SPECIFIED` | `NOT_TESTED` | Chờ Phase 07/08 |

---

## 3. Định Nghĩa Hoàn Thành (Definition of Done — Section 14)

Một nhiệm vụ triển khai chỉ được chuyển sang trạng thái `DONE` khi thỏa mãn **đầy đủ 9 điều kiện**:
1. Đáp ứng đúng yêu cầu trong `SRS.docx` và Acceptance Criteria (`Given/When/Then`).
2. File tài liệu hoặc mã nguồn thực tế tồn tại trong repository.
3. Build, lint và typecheck phù hợp đã chạy thành công (exit code `0`).
4. Các bài kiểm thử liên quan đã vượt qua.
5. `qa-security-devops` đã xác minh độc lập trên trạng thái file/commit cụ thể (`VERIFIED`).
6. Không có lỗi nghiêm trọng (`P0`/`P1`) còn tồn tại.
7. Tài liệu kỹ thuật, Traceability Matrix và API Contract được cập nhật đồng bộ.
8. Thay đổi đã được hợp nhất theo quy trình được phê duyệt.
9. Kiểm tra tích hợp/CI của phiên bản đã thành công.
