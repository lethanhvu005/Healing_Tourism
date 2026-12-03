# Shared Context — Healing Tourism Platform

## 1. Tầm nhìn sản phẩm & Phạm vi cốt lõi
- **Tên dự án**: Healing Tourism (Nền tảng khám phá, đặt tour du lịch chữa lành, khám phá thiên nhiên và trải nghiệm ngoài trời tại Việt Nam).
- **Định vị**: Kết hợp *Travel Discovery Platform*, *Online Tour Booking Platform*, *Travel Experience Marketplace* (giai đoạn mở rộng) và *Travel Content Platform*. Nghiệp vụ cốt lõi là **Đặt tour trực tuyến (Online Tour Booking)**.
- **Loại hình trải nghiệm (13 nhóm)**: Healing Tourism, Hiking, Trekking, Camping, Glamping, Swimming (khu vực được quản lý), Eco Tourism, Wellness Retreat, Slow Travel, Nature Photography, Cultural Experiences, Farm Experience, Săn mây / ngắm bình minh & hoàng hôn.
- **6 Vai trò hệ thống (RBAC & Multi-Tenant)**:
  1. `Guest`: Tìm kiếm, xem danh mục tour, điểm đến, bài viết, lịch khởi hành.
  2. `Customer`: Đăng ký/đăng nhập, đặt tour, giữ chỗ, thanh toán, lưu yêu thích, quản lý đơn hàng, yêu cầu hủy/hoàn tiền, đánh giá tour đã hoàn thành, gửi yêu cầu hỗ trợ.
  3. `Partner` (Tenant-isolated): Quản lý hồ sơ pháp lý doanh nghiệp, tour, lịch khởi hành, sức chứa, đơn hàng thuộc phạm vi tenant của mình, theo dõi hoa hồng/đối soát, phản hồi đánh giá.
  4. `Staff`: Tư vấn, hỗ trợ khách hàng, xác nhận đơn hàng, xử lý yêu cầu hoàn hủy theo quyền được cấp.
  5. `Admin`: Quản lý toàn bộ danh mục tour, lịch khởi hành, điểm đến, đơn hàng, khách hàng, đối tác, khuyến mãi, CMS, báo cáo doanh thu.
  6. `Super Admin`: Cấu hình hệ thống, quản lý tài khoản quản trị, phân quyền Role/Permission, nhật ký kiểm toán (`audit_logs`) và các thao tác nhạy cảm.

## 2. Hiện trạng Repository (Baseline Snapshot)

> Snapshot prototype bên dưới là lịch sử thiết kế. Trạng thái triển khai cập nhật 2026-12-03 tại [PROJECT_STATUS](../../docs/project/PROJECT_STATUS.md), [TASK_BOARD](../../docs/project/TASK_BOARD.md) và [RTM](../../docs/project/TRACEABILITY_MATRIX.md). Root prototypes được giữ nguyên hash; ứng dụng React lấy dữ liệu PostgreSQL và có điều chỉnh UI theo yêu cầu người dùng. Không coi snapshot này là trạng thái home runtime hiện hành.
- **Giao diện mẫu hiện có (Bắt buộc bảo toàn, không xóa — Hợp thành Trang chủ `PAGE-01: /`)**:
  - **Phần trên Trang chủ (`index.html` + `styles.css`)**: Bản mẫu Hero Banner toàn màn hình (`100vw x 100vh`, Above-the-Fold) theo phong cách *Cinematic Nature + Glassmorphism*, gồm thanh điều hướng kính mờ S-Curve Notch, khối tiêu đề & CTA viên thuốc xanh lime, 3 điểm hotspot nổi trên ảnh nền 4K `background.jpg` (`3840 x 2160`), thanh thống kê kính mờ góc trái dưới và thẻ điểm đến nổi góc phải dưới (`assets/card-thumb.jpg`).
  - **Phần dưới Trang chủ (`index_bottom.html`)**: Bản mẫu phần thân và chân trang chủ (`2.894` dòng, Below-the-Fold) nối tiếp trực tiếp phía dưới `index.html` thông qua khối chuyển tiếp `HERO-TO-LIGHT SEAMLESS TRANSITION BRIDGE` (sóng núi/đồi chè nhiều lớp chuyển từ `#13291A` sang nền sáng `#FAFBF8`), bao gồm: thanh điều hướng dính nổi (`.glass-nav`), dải băng chữ chạy (`.marquee-ribbon`), điểm đến nổi bật kèm bộ lọc trượt & thẻ nghiêng 3D (`#destinations`), bản đồ hành trình tương tác 2 cột & bộ đếm thống kê (`#explore`), danh mục trải nghiệm Bento Grid bất đối xứng (`#experiences`), giới thiệu thương hiệu parallax (`#about`), carousel câu chuyện khách hàng (`#stories`), banner CTA (`#plan`), footer (`#contact`) cùng 2 modal (`#destination-modal`, `#planner-modal`) và hệ thống toast (`#toast-root`).
  - `assets/`: Chứa các tài nguyên hình ảnh gốc của dự án (`alpine-bg.jpg`, `alpine-inner.jpg`, `card-thumb.jpg`, `hero-bg.jpg`, `reference-ui.jpg`, `tea-hills-bg.jpg`).
- **Tài liệu yêu cầu**: `SRS.docx` (22 chương, 42 nhóm yêu cầu chức năng `FR-01`..`FR-42`, 8 nhóm yêu cầu phi chức năng `NFR-01`..`NFR-08`, 26 trang độc lập `PAGE-01`..`PAGE-26`).
- **Hệ thống AI Agent**:
  - 10 Workspace Rules trong `.agents/rules/00-agent-contract.md` .. `09-skill-routing.md`.
  - 23 Workspace Skills trong `.agents/skills/*/SKILL.md`.
  - 8 Custom Agents trong `.agents/agents/*.md` (`master-orchestrator` là Main Agent + 7 Specialist Subagents).

## 3. Các bất biến kỹ thuật & Nghiệp vụ (System Invariants)
1. **Tiền tệ & Thời gian**:
   - Tiền tệ lưu trữ và tính toán bằng **VND số nguyên (`BIGINT`)** (hoặc `DECIMAL(15,0)`), tuyệt đối không dùng số thực (`float`/`double`).
   - Thời gian hệ thống lưu ở chuẩn **UTC (`TIMESTAMPTZ`)**, hiển thị theo múi giờ **`Asia/Ho_Chi_Minh` (`UTC+7`)**; ngày khởi hành (`departure_date`) lưu kiểu `DATE` địa phương.
2. **Tồn chỗ & Giữ chỗ nguyên tử (Atomic Inventory Hold)**:
   - Tại mọi thời điểm trên mỗi `tour_departure` (và pool gói dịch vụ): `confirmed_seats + active_hold_seats <= max_capacity`.
   - Giữ chỗ (`inventory_holds`) có TTL rõ ràng tại PostgreSQL, khóa dòng bằng transaction ACID (`SELECT ... FOR UPDATE` hoặc atomic conditional update), không bao giờ dùng cache lock làm rào chắn duy nhất.
3. **Bất biến giá & Chính sách (Immutable Booking Snapshot)**:
   - Giá cuối cùng phải được tính tại máy chủ; khi tạo đơn hàng (`bookings`), hệ thống phải lưu snapshot giá cơ bản, giá gói, phụ phí, giảm giá, điều kiện tham gia và chính sách hoàn hủy tại thời điểm đặt. Việc Admin đổi giá tour sau đó không làm thay đổi các đơn đã tạo.
4. **Máy trạng thái tách biệt (Decoupled State Machines)**:
   - `Booking Status` (`PENDING_PAYMENT`, `PENDING_CONFIRMATION`, `CONFIRMED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`, `EXPIRED`, `EXCEPTION_RECONCILE`), `Payment Status` (`INITIATED`, `AUTHORIZED`, `SUCCEEDED`, `FAILED`, `EXPIRED`) và `Refund Status` (`REQUESTED`, `UNDER_REVIEW`, `APPROVED`, `PROCESSED`, `REJECTED`) được quản lý độc lập và ghi lịch sử chuyển trạng thái.
5. **An toàn dịch vụ & Trung thực dữ liệu**:
   - Chặn đặt tour nếu khách không đáp ứng điều kiện độ tuổi/người giám hộ/sức khỏe hoặc tour chưa được xác minh an toàn. Không quảng cáo chữa bệnh y tế. Không hiển thị giao dịch giả hoặc đánh giá giả trong môi trường vận hành thực tế.
