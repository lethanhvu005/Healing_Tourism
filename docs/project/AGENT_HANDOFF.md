# AGENT HANDOFF & EXCLUSIVE LEASE REGISTRY — HEALING TOURISM

> **Checkpoint hiện hành (2026-12-03):** xem [PROJECT_STATUS](PROJECT_STATUS.md), [TASK_BOARD](TASK_BOARD.md) và [RTM](TRACEABILITY_MATRIX.md). Issue #10 đã đóng; #13 đang triển khai quality gates. #7/#11/#12/#14 còn thiếu phần ghi trong RTM. Các lease và handoff bên dưới là **lịch sử**, không phải trạng thái active hiện tại; không có lease hoặc sub-agent mới được tạo trong phiên này. Không dùng bằng chứng SHA cũ để chứng nhận HEAD.

> **Quản lý bởi**: `architect-leader`  
> **Mục đích**: Cấp quyền nhận nhiệm vụ độc quyền có thời hạn (Time-Bounded Exclusive Lease) để ngăn hai phiên Automation hoặc hai Agent chỉnh sửa cùng một vùng file, đồng thời lưu trữ nhật ký bàn giao (**Handoff Packets**) giữa các Agent.

---

## 1. Bảng Cấp Quyền Nhận Nhiệm Vụ Độc Quyền (Active Task Leases)

> **Quy tắc kiểm tra chống chạy trùng phiên (No Concurrent Run Guard)**:  
> Khi một phiên điều phối hoặc `/automation` định kỳ (15 phút) bắt đầu, hệ thống kiểm tra bảng dưới đây. Nếu có Lease đang ở trạng thái `ACTIVE` và thời gian hiện tại nhỏ hơn `Expires At (UTC)`, phiên mới tuyệt đối không nhận đè nhiệm vụ đó.

| Lease ID | Task ID | Claimed By (Agent ID) | Claimed At (UTC) | Expires At (UTC) | Locked File Scope (Exclusive Write Glob) | Lease Status |
| :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| `LEASE-TASK-0001-20261129T1400Z` | `TASK-0001` | `architect-leader` | `2026-11-29T14:00:00Z` | `2026-11-29T14:30:00Z` | `.agents/**`, `docs/architecture/REPOSITORY_AUDIT_AND_ROADMAP.md` | `RELEASED` |
| `LEASE-TASK-0002-20261129T1416Z` | `TASK-0002` | `architect-leader` | `2026-11-29T14:16:00Z` | `2026-11-29T14:46:00Z` | `docs/project/**`, `.agents/context/**` | `RELEASED` |
| `LEASE-TASK-0101-0201-20261129T1442Z` | `TASK-0101`, `TASK-0201` | `backend-engineer` | `2026-11-29T14:42:30Z` | `2026-11-29T15:12:30Z` | `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md`, `docs/architecture/SYSTEM_ARCHITECTURE.md` | `RELEASED` |
| `LEASE-TASK-0401-20261129T1442Z` | `TASK-0401` | `frontend-ui-ux-engineer` | `2026-11-29T14:42:30Z` | `2026-11-29T15:12:30Z` | `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md` | `RELEASED` |
| `LEASE-TASK-0502-20261129T1442Z` | `TASK-0502` | `qa-security-devops` | `2026-11-29T14:42:30Z` | `2026-11-29T15:12:30Z` | `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` | `RELEASED` |
| `LEASE-TASK-0301-0501-20261129T1452Z` | `TASK-0301`, `TASK-0501` | `backend-engineer` | `2026-11-29T14:52:00Z` | `2026-11-29T15:22:00Z` | `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md`, `docs/api/API_CONTRACT_SPECIFICATION.md` | `RELEASED` |
| `LEASE-TASK-0601-0704-20261129T1600Z` | `TASK-0601` | `backend-engineer` | `2026-11-29T16:00:00Z` | `2026-11-29T17:00:00Z` | `backend/**`, `docs/api/openapi.yaml` | `RELEASED` |
| `LEASE-TASK-0602-0706-20261129T1600Z` | `TASK-0602`, `TASK-0701` | `frontend-ui-ux-engineer` | `2026-11-29T16:00:00Z` | `2026-11-29T17:00:00Z` | `frontend/**` | `RELEASED` |
| `LEASE-TASK-0603-20261129T1600Z` | `TASK-0603` | `qa-security-devops` | `2026-11-29T16:00:00Z` | `2026-11-29T17:00:00Z` | `infrastructure/**`, `docker-compose.yml`, `.github/workflows/**`, `.gitignore`, `.env.example`, `tests/qa_baseline_runner.py` | `RELEASED` |
| `LEASE-TASK-0702-0703-20261130T0320Z` | `TASK-0702`, `TASK-0703` | `architect-leader` | `2026-11-30T03:20:00Z` | `2026-11-30T04:20:00Z` | `backend/apps/identity/**`, `backend/apps/content/**`, `backend/apps/inventory/**`, `backend/apps/booking/**`, `frontend/src/**` | `RELEASED` |

---

## 2. Nhật Ký Bàn Giao Giữa Các Agent (Handoff Log)

### Handoff `#HO-0001` — Hoàn tất Phase 00 & Mở khóa Phase 01, 02, 04, 05
- **Thời gian**: `2026-11-29T21:21:00+07:00`
- **Từ Agent**: `architect-leader`
- **Tới Agent**: `backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`
- **Base Commit SHA**: `9c3cf16`
- **Tóm tắt trạng thái bàn giao**:
  1. Đã hoàn tất **Phase 00 (`PG-00`)**: Xác minh nhánh mặc định `main` (`9c3cf16`), 10 Rules, 23 Skills, 8 Custom Agents, trích xuất 1.125 dòng yêu cầu từ `SRS.docx` và khởi tạo đủ 8 tài liệu trạng thái dự án trong `docs/project/`.
  2. Các nhiệm vụ được mở khóa sang trạng thái `READY` với vùng file hoàn toàn tách biệt (cho phép điều phối song song an toàn):
     - **`backend-engineer`**:
       - `TASK-0101` $\rightarrow$ `docs/specs/BUSINESS_AND_SYSTEM_ANALYSIS.md`
       - `TASK-0201` $\rightarrow$ `docs/architecture/SYSTEM_ARCHITECTURE.md`
       - (Sau đó mở khóa nối tiếp `TASK-0301` $\rightarrow$ `docs/architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md` và `TASK-0501` $\rightarrow$ `docs/api/API_CONTRACT_SPECIFICATION.md`).
     - **`frontend-ui-ux-engineer`**:
       - `TASK-0401` $\rightarrow$ `docs/design-system/DESIGN_SYSTEM_AND_USER_FLOWS.md`
     - **`qa-security-devops`**:
       - `TASK-0502` $\rightarrow$ `docs/qa/MASTER_TEST_AND_SECURITY_PLAN.md` & kiểm định độc lập các Gate `PG-01`..`PG-05`.
