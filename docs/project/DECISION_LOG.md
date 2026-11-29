# ARCHITECTURAL DECISION LOG (ADR) — HEALING TOURISM

> **Single Source of Truth cho các Quyết định Kiến trúc** (Đồng bộ với [`.agents/context/DECISION_LOG.md`](../../.agents/context/DECISION_LOG.md))  
> **Quy tắc**: Mọi quyết định kiến trúc ảnh hưởng toàn hệ thống hoặc thay đổi phạm vi đều được ghi nhận tại đây. Các quyết định thay đổi stack vật lý của repository chỉ được thực thi code sau khi đạt cổng phê duyệt.

---

## ADR-001: Kiến trúc Modular Monolith với Ranh giới 8 Module Nghiệp vụ
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED` (Phù hợp 100% với SRS Mục 14.1, Rule `02-architecture-code.md` và Mục 12 Prompt)
- **Bối cảnh**: `SRS.docx` (Mục 14.1) yêu cầu chia hệ thống thành 5 lớp rõ ràng (*Presentation*, *Application*, *Business Logic*, *Data Access*, *Infrastructure*) và ưu tiên **Modular Monolith** trong giai đoạn đầu, không áp đặt Microservices hoặc Kubernetes khi chưa có nhu cầu thực tế.
- **Quyết định**:
  - Tổ chức tầng Business Logic thành **8 Domain Modules** cô lập (`catalog`, `identity`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`).
  - Giao tiếp liên module chỉ đi qua Application Use-Case / Public Service Facade, không truy vấn chéo bảng nội bộ để giữ khả năng tách service trong tương lai.
  - Ứng dụng hoàn toàn **Stateless**; mọi trạng thái bền vững đặt tại PostgreSQL.

---

## ADR-002: Đề xuất Stack Công nghệ Full-Stack (Next.js App Router + TypeScript Strict + PostgreSQL 16 + Prisma)
- **Ngày**: 2026-11-29
- **Trạng thái**: `PROPOSED` (Đã hoàn tất thiết kế kỹ thuật; chờ người dùng phê duyệt tại cổng Phase 06 trước khi chạy lệnh khởi tạo `package.json`)
- **Bối cảnh**: `SRS.docx` (Mục 14.2) đề xuất Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, PostgreSQL, Prisma, Leaflet/OpenStreetMap và cổng thanh toán PayOS/VNPay.
- **Quyết định**:
  - **Web & API Tier**: Next.js (App Router) + React + TypeScript (`strict: true`), Tailwind CSS biên dịch tại build-time, Zod validation tại mọi boundary API (`/api/v1/*`).
  - **Database Tier**: PostgreSQL 16 + Prisma ORM kết hợp Parameterized Raw SQL (`prisma.$queryRaw`) cho các giao dịch khóa dòng và cập nhật tồn chỗ nguyên tử.
  - **External Adapters**: Adapter pattern có Feature Flag & Sandbox mode cho Payment Gateway (PayOS/VNPay Sandbox), Transactional Email (Outbox + Dev Sink/Resend), Map (Leaflet + OpenStreetMap verified POIs), và Media Storage (AVIF/WebP).

---

## ADR-003: Cơ chế Giữ chỗ Nguyên tử (Atomic Inventory Hold) & Chống Overbooking tại PostgreSQL
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED` (Thiết kế cốt lõi theo SRS Mục 7 `FR-14`, `FR-17` và Rule `04-booking-payments.md`)
- **Bối cảnh**: Hệ thống phải chịu tải `1.000 CCU` (spike `2.000 CCU`) và đảm bảo tuyệt đối **không overbooking** ngay cả khi nhiều khách cùng đặt chỗ cuối cùng tại một thời điểm (`TC-03`).
- **Quyết định**:
  - Đặt ràng buộc toàn vẹn trực tiếp trên bảng `tour_departures`:
    `CHECK (confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity)`.
  - Sử dụng câu lệnh `UPDATE ... WHERE confirmed_seats + active_hold_seats + $qty <= max_capacity` nguyên tử trong ACID transaction ngắn (`< 15ms`), kết hợp bảng `inventory_holds` có `expires_at = NOW() + INTERVAL '15 minutes'`.
  - Tuyệt đối không dùng Redis/cache lock làm rào chắn tồn chỗ duy nhất.
  - Nếu webhook thanh toán thành công đến muộn sau khi hold đã `EXPIRED`, chuyển đơn sang trạng thái `EXCEPTION_RECONCILE` để nhân viên xử lý, không bao giờ tự ép tăng `confirmed_seats` vượt `max_capacity`.

---

## ADR-004: Bảo toàn Giao diện Prototype Gốc (`index.html`, `index_bottom.html`, `styles.css`)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Repository hiện có bản mẫu giao diện Hero (`index.html`, `styles.css`, `background.jpg`) và phần thân trang chủ (`index_bottom.html`) cùng bộ ảnh trong `assets/`.
- **Quyết định**:
  - Bảo toàn nguyên vẹn 100% các file prototype gốc làm chuẩn đối chiếu thị giác (*Visual Golden Reference*).
  - Toàn bộ màu sắc, typography, hiệu ứng kính mờ (Glassmorphism) và bố cục được chuẩn hóa vào tài liệu Design System (`docs/design-system/`) và tái cấu trúc thành 26 trang độc lập (`PAGE-01`..`PAGE-26`) trong giai đoạn triển khai code.

---

## ADR-005: Máy Trạng Thái Tách Biệt & Sổ Cái Tài Chính Bất Biến (Decoupled State Machines & Immutable Snapshots)
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: `SRS.docx` (`FR-19`, `FR-20`, `FR-22`, `FR-23`) và Rule `04-booking-payments.md` yêu cầu tách biệt trạng thái đơn hàng, thanh toán và hoàn tiền, đồng thời bảo vệ lịch sử giá của đơn đã đặt.
- **Quyết định**:
  - Duy trì 3 máy trạng thái độc lập: `booking_status`, `payment_status`, `refund_status` kèm bảng lịch sử `booking_status_history` và `audit_logs`.
  - Đóng băng giá VND (`BIGINT`), chi tiết gói, phụ phí, mã giảm giá, điều kiện tham gia và chính sách hoàn hủy vào `price_snapshot_jsonb` và `policy_snapshot_jsonb` ngay khi tạo đơn.
  - Ràng buộc hoàn tiền: tổng số tiền hoàn lũy kế (`SUM(refunds.amount_vnd)`) không bao giờ vượt quá số tiền thực thu (`payments.paid_amount_vnd`).

---

## ADR-006: Quản Trị Trạng Thái Dự Án Tập Trung tại `docs/project/` & Điều Phối 3-Track Agent
- **Ngày**: 2026-11-29
- **Trạng thái**: `ACCEPTED`
- **Bối cảnh**: Chuẩn hóa quản trị theo đặc tả `AUTONOMOUS ARCHITECT LEADER` (Mục 4, 5, 6, 7, 9, 10) đồng thời tái sử dụng ngữ cảnh đã xây dựng trong `.agents/context/`.
- **Quyết định**:
  - Đặt 8 tài liệu chuẩn tại `docs/project/` (`PROJECT_CONTEXT.md`, `PROJECT_STATUS.md`, `TASK_BOARD.md`, `AGENT_HANDOFF.md`, `AGENT_PROTOCOL.md`, `DECISION_LOG.md`, `QUALITY_GATES.md`, `TRACEABILITY_MATRIX.md`) làm nguồn trạng thái tổng hợp chính thức, đồng bộ 2 chiều với `.agents/context/`.
  - Điều phối 3 Agent thực thi (`backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`) có Lease Lock chống xung đột vùng file và lưu Checkpoint bền vững sau mỗi bước.
