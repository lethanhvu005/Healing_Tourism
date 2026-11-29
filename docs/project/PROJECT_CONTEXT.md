# PROJECT CONTEXT — HEALING TOURISM PLATFORM

> **Single Source of Context** (Kế thừa và đồng bộ với [`.agents/context/SHARED_CONTEXT.md`](../../.agents/context/SHARED_CONTEXT.md))  
> **Repository**: `https://github.com/lethanhvu005/Healing_Tourism`  
> **Verified Default Branch**: `main` | **Baseline Commit**: `9c3cf16`

---

## 1. Tầm Nhìn Sản Phẩm & Định Vị Kinh Doanh (SRS Section 1)

- **Tên dự án**: **Healing Tourism** — Nền tảng khám phá, đặt tour du lịch chữa lành, khám phá thiên nhiên và trải nghiệm ngoài trời tại Việt Nam.
- **Định vị 4 trụ cột**:
  1. **Travel Discovery Platform** (Khám phá điểm đến & trải nghiệm thiên nhiên Việt Nam).
  2. **Online Tour Booking Platform** (Nghiệp vụ cốt lõi: Đặt tour, giữ chỗ nguyên tử, thanh toán và quản lý đơn hàng trực tuyến).
  3. **Travel Content Platform** (Cẩm nang du lịch, câu chuyện trải nghiệm, thông tin an toàn).
  4. **Travel Experience Marketplace** (Giai đoạn mở rộng P2: Kết nối các đối tác lữ hành đã được xác minh pháp lý & an toàn).
- **13 Loại hình trải nghiệm cốt lõi**:
  1. Healing Tourism (Du lịch chữa lành)
  2. Hiking (Đi bộ khám phá thiên nhiên)
  3. Trekking (Du lịch đường dài có hướng dẫn)
  4. Camping (Cắm trại)
  5. Glamping (Cắm trại tiện nghi)
  6. Swimming (Bơi lội tại khu vực được quản lý)
  7. Eco Tourism (Du lịch sinh thái)
  8. Wellness Retreat (Nghỉ dưỡng và thư giãn)
  9. Slow Travel (Du lịch chậm)
  10. Nature Photography (Nhiếp ảnh thiên nhiên)
  11. Cultural Experiences (Trải nghiệm văn hóa)
  12. Farm Experience (Trải nghiệm nông trại)
  13. Cloud Hunting / Sunrise & Sunset (Săn mây, ngắm bình minh và hoàng hôn)

---

## 2. Phân Quyền 6 Vai Trò Hệ Thống (SRS Section 2 & Rule 03)

| Vai trò | Mã Role | Phạm vi quyền hạn cốt lõi | Ràng buộc bảo mật & Cô lập dữ liệu |
| :--- | :--- | :--- | :--- |
| **Khách vãng lai** | `GUEST` | Xem trang chủ, tìm kiếm/lọc tour, xem chi tiết tour/điểm đến/danh mục/blog/chính sách, xem lịch khởi hành còn chỗ. | Không truy cập được trang đặt chỗ hoàn tất, hồ sơ cá nhân, đối tác hoặc quản trị. |
| **Khách hàng** | `CUSTOMER` | Đăng ký/đăng nhập, giữ chỗ & đặt tour, thanh toán, lưu yêu thích, xem/hủy đơn của chính mình, tải vé/QR xác nhận, gửi đánh giá sau khi `COMPLETED`, tạo ticket hỗ trợ. | Ownership check bắt buộc (`booking.user_id == actor.id`). |
| **Đối tác** | `PARTNER` | Quản lý hồ sơ pháp lý doanh nghiệp, tạo/cập nhật tour chờ duyệt, quản lý lịch khởi hành/sức chứa/đơn hàng thuộc phạm vi tenant của mình, xem doanh thu/hoa hồng/đối soát, phản hồi đánh giá. | **Multi-tenant isolation**: Chỉ đọc/sửa dữ liệu có `partner_id == actor.partner_id`. Tour mới/sửa điều kiện an toàn phải qua Admin duyệt. |
| **Nhân viên** | `STAFF` | Tư vấn, xử lý ticket hỗ trợ, xác nhận đơn hàng, thẩm định yêu cầu hủy/hoàn tiền và xử lý đơn ngoại lệ (`EXCEPTION_RECONCILE`) theo quyền được cấp. | Không có quyền sửa cấu hình hệ thống, phân quyền hoặc xóa nhật ký kiểm toán. |
| **Quản trị viên** | `ADMIN` | Quản lý toàn bộ nghiệp vụ: Tour, Lịch khởi hành, Điểm đến, Danh mục, Đơn hàng, Hoàn tiền, Khách hàng, Đối tác, Khuyến mãi (`coupons`), CMS, Báo cáo doanh thu. | Bắt buộc bật **MFA**; mọi thao tác nhạy cảm ghi vào `audit_logs`. |
| **Quản trị cấp cao** | `SUPER_ADMIN` | Quản lý cấu hình hệ thống, tài khoản Admin/Staff, ma trận Role/Permission, kiểm tra `audit_logs` toàn hệ thống và phê duyệt thao tác nhạy cảm. | Bắt buộc bật **MFA**; kiểm soát đặc quyền tối cao, audit log bất biến (append-only). |

---

## 3. Ánh Xạ 23 Phân Hệ Nghiệp Vụ (23 Business Modules Roadmap)

| STT | Business Module | Mô tả & Tham chiếu SRS | Module trong Modular Monolith | Độ ưu tiên (SRS Sec 20 & 22) |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **Authentication** | Đăng ký, đăng nhập, đăng xuất, xác minh email, quên/đặt lại mật khẩu, Google OAuth, quản lý phiên (`FR-25`) | `identity` | **P0 (MVP)** |
| 2 | **Authorization** | RBAC 6 vai trò, Permission matrix, ownership & tenant isolation, MFA cho Admin (`FR-41`, `NFR-02`) | `identity` | **P0 (MVP)** |
| 3 | **User Management** | Hồ sơ cá nhân, đổi mật khẩu/avatar, tùy chọn thông báo, yêu cầu xóa tài khoản & quyền riêng tư (`FR-26`, `FR-36`, `NFR-08`) | `identity` | **P0 (MVP)** |
| 4 | **Tour Catalog** | Danh sách tour, chi tiết tour, lịch trình, gói dịch vụ, hình ảnh, điều kiện tham gia & an toàn (`FR-05`, `FR-08`, `FR-11`, `FR-15`, `FR-33`) | `catalog` | **P0 (MVP)** |
| 5 | **Destination** | Danh sách điểm đến, chi tiết điểm đến, bản đồ tương tác đã xác minh, tỉnh/thành (`FR-06`, `FR-12`, `FR-34`) | `catalog` | **P0 (MVP)** (`FR-12` Map: **P1**) |
| 6 | **Activities** | 13 danh mục trải nghiệm chữa lành & khám phá thiên nhiên (`FR-04`, `FR-34`) | `catalog` | **P0 (MVP)** |
| 7 | **Search and Filter** | Tìm kiếm đa tiêu chí, bộ lọc nâng cao đồng bộ URL, 6 chế độ sắp xếp (`FR-03`, `FR-09`, `FR-10`) | `catalog` | **P0 (MVP)** |
| 8 | **Departure Scheduling** | Quản lý nhiều lịch khởi hành/tour, ngày đi/về, min/max khách, giá theo ngày, cutoff time (`FR-14`) | `inventory` | **P0 (MVP)** |
| 9 | **Inventory** | Kiểm soát sức chứa tại server, giữ chỗ nguyên tử có TTL (`inventory_holds`), tự động giải phóng chỗ hết hạn (`FR-17`) | `inventory` | **P0 (MVP / Prod)** |
| 10 | **Booking** | Quy trình đặt tour, kiểm tra điều kiện tuổi/giám hộ, tính giá VND server-side, lưu snapshot bất biến, máy trạng thái đơn (`FR-16`, `FR-18`, `FR-19`, `FR-20`, `FR-24`) | `booking` | **P0 (MVP)** |
| 11 | **Payment** | Thanh toán QR/Chuyển khoản/Cổng trực tuyến, đặt cọc/toàn bộ, xác minh chữ ký webhook, chống trùng lặp, đối soát (`FR-21`, `FR-22`) | `payment` | **P0 trước kinh doanh (Phase 2)** |
| 12 | **Refund** | Tính tiền hoàn theo snapshot chính sách, nhân viên duyệt hoàn toàn bộ/một phần, giới hạn tổng hoàn <= đã thu (`FR-23`) | `payment` | **P1 (Phase 2)** |
| 13 | **Cancellation** | Khách yêu cầu hủy tour, hủy tour do thời tiết/điều kiện an toàn, giải phóng tồn chỗ hợp lệ (`FR-23`, Section 13) | `booking` + `payment` | **P1 (Phase 2)** |
| 14 | **Promotion** | Quản lý voucher/coupon theo % hoặc số tiền VND, giới hạn thời gian/lượt dùng/điều kiện đơn (`FR-38`) | `booking` | **P1 (Phase 2)** |
| 15 | **Customer Portal** | Quản lý đơn đặt tour (`/my-bookings`), chi tiết đơn, tải xác nhận/QR, danh sách yêu thích (`/favorites`), hồ sơ (`/profile`) (`FR-26`, `FR-27`, `FR-28`) | `booking` + `identity` + `content` | **P0 (MVP)** |
| 16 | **Admin Portal** | Khu vực quản trị (`/admin`): quản lý tour, điểm đến, lịch khởi hành, đơn hàng, khách hàng, đối tác, voucher (`FR-32`..`FR-38`) | `catalog` + `booking` + `partner` | **P0 (MVP)** |
| 17 | **Partner Marketplace** | Khu vực đối tác (`/partner`): hồ sơ pháp lý, đăng tour chờ duyệt, quản lý lịch/sức chứa/đơn theo tenant, hoa hồng & đối soát (`FR-37`, `FR-42`) | `partner` | **P2 (Phase 3 - Marketplace)** |
| 18 | **CMS** | Quản lý Banner, Trang chủ, Blog (`/blog`), Giới thiệu (`/about`), Liên hệ (`/contact`), FAQ (`/faq`), Chính sách (`/policies`), SEO (`FR-39`) | `content` | **P0/P1 (MVP Basic -> Prod Full)** |
| 19 | **Notifications** | Thông báo in-app và email giao dịch qua Transactional Outbox: đặt tour, thanh toán, đổi lịch, hủy, hoàn tiền (`FR-30`) | `support` | **P1 (Phase 2)** |
| 20 | **Reviews** | Đánh giá 1–5 sao, nhận xét, ảnh thực tế từ khách đã hoàn thành tour, báo cáo vi phạm, đối tác phản hồi, kiểm duyệt (`FR-29`) | `content` | **P1 (Phase 2)** |
| 21 | **Support** | Form liên hệ, quản lý ticket hỗ trợ (`support_tickets`), hotline, FAQ, theo dõi trạng thái xử lý (`FR-31`) | `support` | **P1 (Phase 2)** |
| 22 | **Reporting** | Dashboard thống kê thực, biểu đồ doanh thu, báo cáo đơn hàng/đối tác/hoàn tiền/khách hàng, xuất CSV/Excel theo quyền (`FR-32`, `FR-40`) | `booking` + `payment` + `partner` | **P0/P1 (Dashboard P0, Export P1)** |
| 23 | **Audit Logging** | Nhật ký đăng nhập, chỉnh sửa dữ liệu, thao tác tài chính, thay đổi trạng thái đơn hàng bất biến (`FR-41`) | `identity` (Cross-cutting) | **P0 (MVP)** |

> **Ghi chú Phạm vi Mở rộng (Đề xuất P3 — Không tự ý mở rộng khi chưa có yêu cầu)**: Đặt vé phương tiện (xe khách, tàu hỏa, máy bay), đặt lưu trú, thuê xe, combo du lịch, AI Travel Assistant và Mobile App thuộc Giai đoạn 4 (Travel Ecosystem - P3), được thiết kế sẵn điểm nối (Feature Flag & Adapter) nhưng không nằm trong cam kết MVP.

---

## 4. Các Bất Biến Kỹ Thuật & Nghiệp Vụ Bắt Buộc (Core System Invariants)

1. **INV-01 — Tiền tệ VND chính xác**: Mọi số tiền lưu trữ và tính toán bằng số nguyên đồng Việt Nam (`BIGINT`), tuyệt đối không dùng `FLOAT`/`DOUBLE` và không lấy giá từ client gửi lên.
2. **INV-02 — Chuẩn thời gian**: Timestamps hệ thống lưu `TIMESTAMPTZ` (UTC), hiển thị `Asia/Ho_Chi_Minh` (`UTC+7`); ngày khởi hành lưu `DATE` địa phương.
3. **INV-03 — Không Overbooking (`No Overbooking`)**: Trên mọi `tour_departures` (và pool gói dịch vụ), ràng buộc DB cấp độ dòng đảm bảo `confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity`.
4. **INV-04 — Bất biến Snapshot Đơn hàng (`Immutable Booking Snapshot`)**: Khi tạo đơn, giá chi tiết, gói dịch vụ, điều kiện tham gia và chính sách hoàn hủy được đóng băng vào `price_snapshot_jsonb` và `policy_snapshot_jsonb`. Việc Admin cập nhật giá tour sau đó không làm thay đổi đơn đã tạo (`TC-16`).
5. **INV-05 — Không xử lý trùng giao dịch (`Zero Duplicate Financial Effect`)**: Mọi thao tác giữ chỗ/tạo thanh toán yêu cầu `Idempotency-Key` + `request_fingerprint`; mọi webhook kiểm tra chữ ký HMAC trên raw body và ràng buộc `UNIQUE(provider_event_id)` (`TC-06`, `TC-13`).
6. **INV-06 — Xử lý Thanh toán muộn an toàn (`Late Payment Reconciliation`)**: Nếu webhook thanh toán thành công đến sau khi `inventory_holds` đã `EXPIRED`, hệ thống chuyển đơn sang `EXCEPTION_RECONCILE` để nhân viên xử lý hoàn tiền hoặc đổi lịch, tuyệt đối không tự động cấp chỗ vượt `max_capacity` (`TC-08`).
7. **INV-07 — Giới hạn Hoàn tiền (`Refund Cap Invariant`)**: Tổng số tiền hoàn lũy kế của một đơn không bao giờ vượt quá tổng số tiền thực tế đã thu (`SUM(approved_refunds) <= paid_amount_vnd`) (`TC-10`).
8. **INV-08 — An toàn Dịch vụ & Trung thực Dữ liệu**: Chặn đặt tour tại server nếu khách không đủ điều kiện tuổi/sức khỏe hoặc thiếu xác nhận của người giám hộ (`TC-15`); không mở bán tour rủi ro cao khi đối tác/điều kiện an toàn chưa được xác minh; không quảng cáo chữa bệnh y khoa; không hiển thị giao dịch hoặc đánh giá giả.
9. **INV-09 — Bảo toàn Giao diện Prototype Gốc**: Giữ nguyên 100% `index.html`, `index_bottom.html`, `styles.css`, `background.jpg` và `assets/**` làm chuẩn tham chiếu thị giác (Visual Golden Reference).
