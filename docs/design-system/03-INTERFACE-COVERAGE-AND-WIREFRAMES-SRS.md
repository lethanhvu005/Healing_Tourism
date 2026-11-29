# Kiến Trúc Đa Trang (26 Routes + Admin/Partner Views), Trạng Thái Hệ Thống & Wireframes Truy Vết SRS — Healing Tourism

> **Tài liệu**: `03-INTERFACE-COVERAGE-AND-WIREFRAMES-SRS.md`  
> **Agent thực hiện**: `frontend-ui-ux-engineer` (`product-ui-ux-designer` + `senior-frontend-engineer`)  
> **Tham chiếu SRS**: Mục 4 (`PAGE-01`..`PAGE-26`), Mục 5–13 (`FR-01`..`FR-42`), Mục 16 (`NFR-01`..`NFR-08`), Mục 18 (`TC-01`..`TC-16`)

---

## 1. Bảng Truy Vết Toàn Bộ Giao Diện Về SRS (`Interface Coverage & SRS Traceability Matrix`)

### 1.1. Phân hệ Khách vãng lai & Khách hàng (Customer & Guest — 26 Trang Độc Lập `PAGE-01`..`PAGE-24` + Luồng Phụ Trợ)

| Mã SRS | Tên màn hình (Prompt & SRS) | Route độc lập (ReactJS + Vite + React Router) | Yêu cầu chức năng (FR) | Chính sách SEO / Indexing | Thành phần UI cốt lõi & Quy tắc nghiệp vụ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PAGE-01** | **Homepage** (Trang chủ) | `/` | `FR-01`..`FR-07` | `index, follow` + Canonical + `WebSite` / `Organization` JSON-LD | **Phần trên (`index.html`)**: Hero 4K + S-Curve Glass Notch Navbar + 3 Hotspots + Stats Bar + Featured Tour Card.<br>**Phần dưới (`index_bottom.html`)**: Cầu nối sóng núi SVG + Sticky Frosted Nav + Marquee + Công cụ tìm kiếm (`FR-03`) + Điểm đến nổi bật (`#destinations`) + Bản đồ tương tác (`#explore`) + Danh mục trải nghiệm Bento Grid (`#experiences`) + Giới thiệu (`#about`) + Đánh giá thực tế (`#stories`) + CTA (`#plan`) + Footer (`#contact`). |
| **PAGE-02** | **Explore** (Khám phá) | `/explore` | `FR-04`, `FR-06`, `FR-12`, `FR-13` | `index, follow` | Bản đồ khám phá các hành trình chữa lành theo vùng miền (Tây Bắc, Đông Bắc, Tây Nguyên, Duyên hải), bộ sưu tập theo mùa (Săn mây, Mùa lúa chín, Rừng thông) và chỉ hiển thị điểm đến đã xác minh an toàn (`FR-12`). |
| **PAGE-03** | **Tour Listing** (Danh sách tour) | `/tours` | `FR-08`, `FR-09`, `FR-10` | `index, follow` + Canonical theo bộ lọc chính | Chuyển đổi Grid View / List View; Bộ lọc nâng cao 11 tiêu chí đồng bộ URL (`?province=&departureCity=&activity=&minPrice=&maxPrice=&date=&duration=&age=&fitness=&rating=&availableOnly=true`); Sắp xếp 6 tiêu chí (`FR-10`); Nút đặt lại bộ lọc. |
| **PAGE-04** | **Tour Details** (Chi tiết tour) | `/tours/[slug]` | `FR-11`, `FR-12`, `FR-13`, `FR-14`, `FR-15`, `FR-29`, Mục 13 | `index, follow` + `TouristTrip` / `Product` JSON-LD (chỉ phản ánh dữ liệu thật) | Gallery ảnh/video; Tổng quan (Nhà cung cấp đã xác minh, thời lượng, điểm đón/trả, quy mô đoàn); Lịch trình theo ngày; Dịch vụ bao gồm/không bao gồm; **Hộp thông tin An toàn & Điều kiện bắt buộc** (Độ tuổi, mức độ vận động, người giám hộ, bảo hiểm, cảnh báo thời tiết, không quảng cáo chữa bệnh y tế); Bản đồ điểm tập trung (`FR-12`); Đánh giá từ khách đã hoàn thành tour (`FR-29`); **Khung đặt tour neo dính (Sticky Booking Panel)**: chọn ngày khởi hành (`tour_departures`), chọn gói (`tour_packages`), chọn số lượng khách, hiển thị số chỗ còn lại thực tế, tạm tính tổng tiền VND và nút `"Đặt ngay"` (tạo hold nguyên tử và chuyển sang `/checkout`). |
| **PAGE-05** | **Destinations** (Danh sách điểm đến) | `/destinations` | `FR-06`, `FR-09` | `index, follow` | Bộ sưu tập điểm đến theo vùng và chủ đề; mỗi `DestinationCard` hiển thị ảnh, tên, mô tả và số lượng tour đang mở bán thực tế. |
| **PAGE-06** | **Destination Details** (Chi tiết điểm đến) | `/destinations/[slug]` | `FR-06`, `FR-08`, `FR-12` | `index, follow` | Hero điểm đến, thông tin khí hậu/mùa đẹp nhất, bản đồ các điểm tham quan đã xác minh trong khu vực, danh sách các tour thuộc điểm đến và bài viết cẩm nang liên quan. |
| **PAGE-07** | **Activities** (Danh mục trải nghiệm) | `/activities` | `FR-04`, Mục 1.1 | `index, follow` | Hiển thị 13 nhóm loại hình trải nghiệm (Healing Tourism, Hiking, Trekking, Camping, Glamping, Swimming tại khu vực được quản lý, Eco Tourism, Wellness Retreat, Slow Travel, Nature Photography, Cultural Experiences, Farm Experience, Săn mây/bình minh) dưới dạng Bento Grid & thẻ chuyên đề. |
| **PAGE-08** | **Activity Details** (Chi tiết danh mục trải nghiệm) | `/activities/[slug]` | `FR-04`, `FR-08`, Mục 13 | `index, follow` | Mô tả đặc thù loại hình trải nghiệm, khuyến nghị thể lực/trang bị an toàn và danh sách các tour thuộc danh mục đó. |
| **PAGE-09** | **Search Results** (Tìm kiếm) | `/search` | `FR-03`, `FR-08`, `FR-09`, `FR-10` | `noindex, follow` (tránh trùng lặp nội dung với `/tours`) | Trang kết quả tìm kiếm tổng hợp từ thanh tìm kiếm trang chủ (`FR-03`), giữ toàn bộ tham số trên URL, hiển thị `EmptyState` chuẩn xác khi không có kết quả (`TC-01`). |
| **PAGE-10** | **Checkout** (Đặt tour) | `/checkout` | `FR-16`, `FR-17`, `FR-18`, `FR-19` | `noindex, nofollow` | **Giao diện tối giản, rõ ràng, không hiệu ứng gây nhiễu**: Đồng hồ đếm ngược thời gian giữ chỗ (`inventory_holds.expires_at` — 15 phút); Form thông tin người đặt & danh sách hành khách tham gia (`booking_guests`); Kiểm tra điều kiện độ tuổi & tích xác nhận người giám hộ hợp pháp nếu có khách dưới tuổi quy định (`FR-18`, `TC-15`); Ô nhập mã giảm giá (`TC-04`); Bảng bóc tách chi phí VND từ máy chủ (Giá cơ bản, gói dịch vụ, phụ phí, thuế/phí, giảm giá, tổng thanh toán / tiền cọc); Hộp kiểm đồng ý điều kiện tham gia & chính sách hoàn hủy; Nút gửi đơn có khóa chống nhấn đúp kèm `Idempotency-Key` (`TC-13`). |
| **PAGE-11** | **Payment** (Thanh toán) | `/payment` | `FR-21`, `FR-22` | `noindex, nofollow` | Hiển thị mã đơn hàng, đồng hồ giữ chỗ còn lại, lựa chọn phương thức thanh toán (QR PayOS/VNPay/MoMo Sandbox, Chuyển khoản, Thanh toán toàn bộ hoặc Đặt cọc); Màn hình chờ xác minh giao dịch từ máy chủ (`"Đang chờ hệ thống xác nhận thanh toán..."`), **tuyệt đối không tự báo thành công chỉ dựa trên redirect phía trình duyệt** (`FR-22`). |
| **PAGE-12** | **Booking Confirmation** (Kết quả đặt tour) | `/booking-confirmation` | `FR-20`, `FR-24` | `noindex, nofollow` | Hiển thị rõ trạng thái đơn thực tế từ server (`CONFIRMED`, `PENDING_PAYMENT`, `FAILED`, `EXPIRED`, hoặc `EXCEPTION_RECONCILE`); Khi `CONFIRMED`: hiển thị Mã đơn hàng, thông tin tour, lịch khởi hành, danh sách khách, trạng thái thanh toán, thông tin đơn vị tổ chức, mã QR tra cứu đơn và nút tải xác nhận điện tử (`FR-24`). |
| **PAGE-13** | **My Bookings** (Đơn đặt tour) | `/my-bookings` | `FR-20`, `FR-27` | `noindex, nofollow` (Protected) | Tabs phân loại: *Tour sắp tới*, *Chờ thanh toán*, *Đã hoàn thành*, *Đã hủy / Hoàn tiền*; Tìm kiếm theo mã đơn; Nút xem chi tiết, thanh toán tiếp (nếu còn hạn hold) hoặc viết đánh giá (nếu đã `COMPLETED`). |
| **PAGE-14** | **Booking Details** (Chi tiết đơn hàng) | `/my-bookings/[id]` | `FR-20`, `FR-23`, `FR-24`, `FR-27` | `noindex, nofollow` (Protected) | Hiển thị **Snapshot giá và chính sách hoàn hủy tại thời điểm đặt** (`TC-16`); Dòng thời gian lịch sử trạng thái đơn (`booking_status_history`), trạng thái thanh toán và trạng thái hoàn tiền tách biệt (`FR-20`); Nút tải phiếu xác nhận; Luồng gửi yêu cầu hủy tour kèm tính toán tiền hoàn dự kiến theo snapshot chính sách (`FR-23`, `TC-09`); Nút gửi yêu cầu hỗ trợ gắn với mã đơn. |
| **PAGE-15** | **Favorites** (Danh sách yêu thích) | `/favorites` | `FR-28` | `noindex, nofollow` (Protected) | Lưới `TourCard` các tour đã lưu theo tài khoản, nút xóa nhanh khỏi danh sách và `EmptyState` dẫn về `/tours`. |
| **PAGE-16** | **Profile** (Hồ sơ cá nhân & Quyền riêng tư) | `/profile` | `FR-26`, `FR-30`, `FR-31`, `NFR-08` | `noindex, nofollow` (Protected) | Cập nhật thông tin cá nhân, ảnh đại diện, đổi mật khẩu, quản lý tùy chọn nhận thông báo/consent marketing, xem danh sách thông báo (`Notifications` — `FR-30`), theo dõi ticket hỗ trợ (`Support` — `FR-31`), xuất dữ liệu cá nhân hoặc gửi yêu cầu xóa tài khoản (`FR-26`, `NFR-08`). |
| **PAGE-17** | **Login** (Đăng nhập) | `/login` | `FR-25` | `noindex, nofollow` | Form đăng nhập Email/Mật khẩu, tùy chọn Google OAuth (nếu bật), luồng nhập mã MFA bắt buộc đối với tài khoản `Admin`/`Super Admin`, thông báo lỗi chung không tiết lộ tài khoản tồn tại hay không. |
| **PAGE-18** | **Register & Password Recovery** (Đăng ký & Khôi phục mật khẩu) | `/register` (kèm `/forgot-password`, `/reset-password`) | `FR-25` | `noindex, nofollow` | Form đăng ký tài khoản khách hàng, xác minh email, và luồng yêu cầu đặt lại mật khẩu an toàn có rate-limit. |
| **PAGE-19** | **Blog** (Cẩm nang du lịch) | `/blog` | `FR-07`, `FR-39` | `index, follow` | Danh sách bài viết cẩm nang chữa lành, kinh nghiệm trekking/camping an toàn, lọc theo chuyên mục. |
| **PAGE-20** | **Blog Details** (Chi tiết bài viết) | `/blog/[slug]` | `FR-39` | `index, follow` + `Article` JSON-LD | Nội dung bài viết (rich text đã sanitize chống XSS), mục lục tự động, tác giả, ngày xuất bản và gợi ý các tour liên quan đến bài viết. |
| **PAGE-21** | **Contact & Support** (Liên hệ & Chăm sóc khách hàng) | `/contact` | `FR-31` | `index, follow` | Form gửi yêu cầu tư vấn/hỗ trợ tạo `support_tickets`, thông tin hotline, kênh liên hệ khẩn cấp và tra cứu trạng thái xử lý yêu cầu hỗ trợ (`FR-31`). |
| **PAGE-22** | **About** (Giới thiệu) | `/about` | `FR-07`, Mục 13 | `index, follow` | Câu chuyện thương hiệu Healing Tourism Việt Nam, tiêu chuẩn thẩm định an toàn, quy trình chọn lọc đối tác và cam kết du lịch bền vững. |
| **PAGE-23** | **FAQ** (Câu hỏi thường gặp) | `/faq` | `FR-31`, `FR-39` | `index, follow` + `FAQPage` JSON-LD | Accordion câu hỏi thường gặp chia theo nhóm (Đặt tour & Giữ chỗ, Điều kiện sức khỏe/Độ tuổi, Thanh toán, Hủy & Hoàn tiền, Thời tiết & An toàn). |
| **PAGE-24** | **Policies** (Chính sách & Điều khoản) | `/policies` | `FR-23`, Mục 13, `NFR-08` | `index, follow` | Các tab chính sách rõ ràng: Chính sách đặt tour & hoàn hủy, Quy định an toàn & điều kiện tham gia, Chính sách tạm dừng/đổi lịch do thời tiết, Chính sách bảo mật & quyền riêng tư (`NFR-08`). |

---

### 1.2. Phân hệ Quản trị Admin & Nhân viên vận hành (`PAGE-26: /admin` — 14 Màn hình Chuyên biệt)

Tất cả các màn hình dưới `/admin` đều gắn `noindex, nofollow`, yêu cầu xác thực server-side (`ADMIN`, `SUPER_ADMIN`, hoặc `STAFF` theo ma trận phân quyền `TC-12`), sử dụng bố cục **High-Clarity Workspace** (nền sáng `#FAFBF8`, bảng dữ liệu rõ nét, không dùng hiệu ứng parallax/3D tilt gây mỏi mắt):

| STT | Màn hình Admin (Theo Prompt Section 6) | Route đề xuất dưới `PAGE-26` | Yêu cầu SRS (FR) | Chức năng UI & Nghiệp vụ cốt lõi |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Dashboard** | `/admin` | `FR-32` | Thống kê dữ liệu thực theo bộ lọc thời gian: Tổng đơn hàng, Tổng doanh thu VND, Doanh thu đã thanh toán, Số tiền hoàn lại, Số khách hàng, Số tour, Số đối tác, Tour bán chạy, Tỷ lệ hủy tour, Biểu đồ doanh thu và Hàng đợi cảnh báo đối soát (`EXCEPTION_RECONCILE`). |
| **2** | **Tour Management** | `/admin/tours` | `FR-33`, Mục 13 | Danh sách & Form thêm/sửa/lưu nháp/sao chép/xuất bản/ẩn/kiểm duyệt tour; quản lý ảnh, lịch trình, giá VND, gói dịch vụ (`tour_packages`) và **bộ điều kiện tham gia/độ tuổi/bảo hiểm/an toàn** (`safety_requirements`). |
| **3** | **Departure Management** | `/admin/departures` | `FR-14`, `FR-33` | Quản lý lịch khởi hành (`tour_departures`): ngày đi/về, số khách tối thiểu/tối đa, giá theo ngày, thời hạn nhận đặt chỗ (`booking_cutoff_at`), trạng thái mở bán hoặc tạm dừng do thời tiết (`TC-14`). |
| **4** | **Inventory Management** | `/admin/inventory` | `FR-14`, `FR-17` | Giám sát tồn chỗ thời gian thực (`max_capacity`, `confirmed_seats`, `active_hold_seats`, `remaining_seats`), danh sách các lệnh giữ chỗ (`inventory_holds`) đang active/expired. |
| **5** | **Booking Management** | `/admin/bookings` | `FR-20`, `FR-35` | Tìm kiếm & lọc đơn hàng theo trạng thái; xem chi tiết đơn và snapshot giá/chính sách; xác nhận hoặc hủy đơn theo quyền hạn; xử lý đơn ngoại lệ `EXCEPTION_RECONCILE` (thanh toán muộn sau khi hết hạn hold — `TC-08`). |
| **6** | **Payment Management** | `/admin/payments` | `FR-22`, `FR-35` | Danh sách giao dịch thanh toán (`payments`, `transactions`), đối chiếu `provider_event_id`, kiểm tra các trường hợp lệch số tiền (`TC-07`) và lịch sử webhook. |
| **7** | **Refund Management** | `/admin/refunds` | `FR-23`, `FR-35` | Hàng đợi duyệt yêu cầu hoàn tiền (`REQUESTED` $\rightarrow$ `UNDER_REVIEW` $\rightarrow$ `APPROVED` / `REJECTED` $\rightarrow$ `PROCESSED`); hiển thị giới hạn hoàn tối đa (`paid_amount_vnd - cumulative_refunded_vnd`) chống hoàn vượt số tiền đã thu (`TC-10`). |
| **8** | **Customer Management** | `/admin/customers` | `FR-36` | Danh sách khách hàng, lịch sử đơn hàng/giao dịch, trạng thái tài khoản, yêu cầu hỗ trợ và xử lý yêu cầu quyền riêng tưตาม phân quyền. |
| **9** | **Partner Management** | `/admin/partners` | `FR-37` | Tiếp nhận đăng ký đối tác, thẩm định hồ sơ pháp lý & chứng nhận an toàn, phê duyệt/từ chối/tạm ngừng hợp tác, cấu hình tỷ lệ hoa hồng và kiểm duyệt tour của đối tác. |
| **10** | **Promotion Management** | `/admin/promotions` | `FR-38` | Tạo và quản lý voucher/coupon (giảm theo `%` hoặc số tiền VND cố định, thời gian hiệu lực, giới hạn tổng lượt dùng & lượt dùng/khách, điều kiện đơn tối thiểu, lịch sử sử dụng — `TC-04`). |
| **11** | **CMS** | `/admin/cms` | `FR-34`, `FR-39` | Quản lý Banner Hero trang chủ (`FR-02`), Điểm đến & Danh mục trải nghiệm (`FR-34`), Bài viết Blog, FAQ, Chính sách, Thông tin liên hệ/Footer và cấu hình SEO metadata. |
| **12** | **Reporting** | `/admin/reports` | `FR-40` | Báo cáo doanh thu, đơn hàng, đối tác, hoàn tiền, khách hàng; nút xuất file `CSV` / `Excel` kiểm tra quyền hạn tại server và ghi log kiểm toán. |
| **13** | **Roles and Permissions** | `/admin/roles` | `FR-41` | (Chỉ dành cho `SUPER_ADMIN`): Quản lý ma trận `roles`, `permissions`, cấp quyền nhân viên/quản trị viên và bắt buộc MFA. |
| **14** | **Audit Logs** | `/admin/audit-logs` | `FR-41` | (Read-only, append-only): Tra cứu nhật ký đăng nhập, chỉnh sửa giá/chính sách tour, thao tác duyệt hoàn tiền/đối soát và thay đổi trạng thái đơn hàng kèm `actor_id`, `target_id`, `correlation_id`, `timestamp`. |

---

### 1.3. Phân hệ Đối tác & Nhân viên (`PAGE-25: /partner` & Vận hành Staff — 10 Màn hình Chuyên biệt)

Mọi truy vấn dữ liệu trên `/partner` đều bị giới hạn nghiêm ngặt theo `partner_id` của phiên đăng nhập tại tầng server (`Tenant Isolation` — `TC-11`):

| STT | Màn hình Partner & Staff (Theo Prompt Section 6) | Route đề xuất | Yêu cầu SRS (FR) | Chức năng UI & Nghiệp vụ cốt lõi |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Partner Dashboard** | `/partner` | `FR-42` | Tổng quan hiệu quả kinh doanh thuộc phạm vi tenant của đối tác: số tour đang mở bán, lịch khởi hành sắp tới, đơn hàng mới, doanh thu thuần và kỳ đối soát. |
| **2** | **Business Profile** | `/partner/profile` | `FR-37`, `FR-42`, Mục 13 | Quản lý hồ sơ doanh nghiệp, giấy phép lữ hành, chứng nhận an toàn/bảo hiểm, thông tin tài khoản ngân hàng nhận đối soát và trạng thái xác minh (`PENDING \| VERIFIED \| SUSPENDED`). |
| **3** | **Partner Tour Management** | `/partner/tours` | `FR-42` | Đăng tour mới, cập nhật thông tin/giá và gửi chờ Admin kiểm duyệt (`PENDING_APPROVAL`); theo dõi phản hồi kiểm duyệt. |
| **4** | **Partner Departure Management** | `/partner/departures` | `FR-14`, `FR-42` | Thiết lập lịch khởi hành, cập nhật sức chứa và danh sách đoàn cho các tour thuộc quyền quản lý của đối tác. |
| **5** | **Partner Booking Management** | `/partner/bookings` | `FR-42` | Xem danh sách đơn đặt tour và thông tin hành khách thuộc các tour của đối tác; phản hồi đánh giá của khách hàng (`FR-29`). |
| **6** | **Revenue** | `/partner/revenue` | `FR-42` | Biểu đồ và bảng kê doanh thu gộp (`gross_revenue_vnd`) theo từng tour và lịch khởi hành của đối tác. |
| **7** | **Commission** | `/partner/commission` | `FR-37`, `FR-42` | Bảng kê chi tiết mức chiết khấu/hoa hồng nền tảng trên từng đơn hàng đã hoàn thành. |
| **8** | **Settlement** | `/partner/settlements` | `FR-37`, `FR-42` | Quản lý các kỳ đối soát (`partner_settlements`), gửi yêu cầu đối soát và theo dõi trạng thái thanh toán đối soát từ Admin. |
| **9** | **Staff Operations** | `/admin/staff-ops` | `2.4`, `FR-20`, `FR-23`, `FR-35` | Giao diện tác vụ hàng ngày cho nhân viên (`Staff`): danh sách đơn chờ xác nhận (`PENDING_CONFIRMATION`), danh sách khách cần kiểm tra điều kiện tham gia/người giám hộ, và cảnh báo thay đổi lịch do thời tiết. |
| **10** | **Customer Support** | `/admin/support` | `2.4`, `FR-31` | Bàn làm việc xử lý `support_tickets` cho Staff/Admin: phân loại mức độ ưu tiên, phản hồi khách hàng, gắn ticket với mã đơn hàng và cập nhật trạng thái xử lý (`OPEN`, `IN_PROGRESS`, `RESOLVED`). |

---

## 2. Đặc Tả 11 Trạng Thái Hệ Thống (`System States`) & Ánh Xạ Kiểm Thử (`TC-01`..`TC-16`)

| STT | Trạng thái hệ thống | Mã HTTP / Sự kiện kích hoạt | Kịch bản SRS liên quan | Hành vi Giao diện (UI Behavior) & Hành động phục hồi |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Loading** | Đang tải route hoặc gọi API | `NFR-01`, `NFR-07` | Hiển thị `Skeleton` đúng kích thước thật (`CLS = 0`) hoặc nút bấm `aria-busy="true"` kèm spinner; vô hiệu hóa nút gửi form để chặn bấm đúp (`TC-13`). |
| **2** | **Empty** | `200 OK` với mảng kết quả rỗng `[]` | `TC-01`, `NFR-07` | Hiển thị `EmptyState` lịch sự, nêu rõ lý do (ví dụ: *"Không tìm thấy hành trình phù hợp với bộ lọc hiện tại"*) kèm nút **"Đặt lại bộ lọc"** và gợi ý 3 tour nổi bật. |
| **3** | **Network Error** | Mất kết nối / Timeout khi tìm kiếm hoặc đặt tour | `TC-13`, `NFR-07` | Hiển thị banner cảnh báo mất kết nối mạng; **bảo toàn 100% dữ liệu khách vừa nhập trên form**; nút **"Thử lại"** gửi lại cùng `Idempotency-Key` để không tạo đơn trùng. |
| **4** | **Payment Failed** | Cổng thanh toán trả về thất bại / hủy giao dịch | `TC-05`, `FR-22` | Hiển thị rõ trạng thái *"Thanh toán chưa hoàn tất"*; nếu thời gian giữ chỗ (`inventory_hold`) vẫn còn hiệu lực thì hiển thị đồng hồ đếm ngược và nút **"Thử thanh toán lại"** hoặc **"Đổi phương thức thanh toán"**. |
| **5** | **Booking Expired** | Hết hạn giữ chỗ 15 phút (`TTL` expired) | `TC-08`, `FR-17` | Khi đồng hồ giữ chỗ về `00:00` hoặc server trả về `410 Gone / HOLD_EXPIRED`: khóa nút thanh toán, thông báo chỗ giữ tạm thời đã được giải phóng và cung cấp nút **"Kiểm tra lại chỗ trống & Đặt lại"** (nếu khách đã chuyển khoản muộn sau khi hết hạn, hiển thị thông báo đơn đang ở trạng thái `EXCEPTION_RECONCILE` để bộ phận đối soát hỗ trợ ngay). |
| **6** | **Sold Out** | `remaining_seats === 0` hoặc `409 Conflict` khi tranh chấp ghế cuối | `TC-02`, `TC-03` | Khóa nút đặt trên lịch khởi hành đó với badge **"Hết chỗ (Sold Out)"**; nếu xảy ra tranh chấp ghế cuối tại bước tạo hold (`TC-03`), hiển thị thông báo rõ ràng *"Rất tiếc, chỗ cuối cùng của ngày khởi hành này vừa được khách khác giữ chỗ"* và gợi ý các ngày khởi hành kế tiếp còn chỗ. |
| **7** | **Session Expired** | Phiên đăng nhập hết hạn (`401 SESSION_EXPIRED`) | `FR-25`, Rule `03` | Lưu tạm trạng thái dự định thao tác (`returnTo` URL an toàn, không chứa PII), hiển thị thông báo phiên đăng nhập đã hết hạn và chuyển hướng về `/login`. |
| **8** | **Unauthorized (401)** | Truy cập trang cần đăng nhập (`/my-bookings`, `/profile`, `/checkout`) khi là `Guest` | `TC-12`, `FR-25` | Chuyển hướng về `/login?returnTo=...` kèm thông báo yêu cầu đăng nhập để tiếp tục. |
| **9** | **Forbidden (403)** | Đã đăng nhập nhưng không đủ quyền (`Customer` vào `/admin`, hoặc `Partner A` truy cập dữ liệu `Partner B`) | `TC-11`, `TC-12` | Hiển thị trang `403 Forbidden` rõ ràng, không tiết lộ cấu trúc dữ liệu nội bộ của tenant khác, kèm nút quay về trang phù hợp với vai trò hiện tại. |
| **10** | **Not Found (404)** | Sai URL hoặc slug tour/điểm đến không tồn tại | `NFR-07` | Trang `404` mang thẩm mỹ thiên nhiên của Healing Tourism, có ô tìm kiếm nhanh và đường dẫn về Trang chủ (`/`), Danh sách Tour (`/tours`). |
| **11** | **Server Error (500)** | Lỗi hệ thống không mong muốn (`500`/`503`) | `NFR-07` | Error Boundary bắt lỗi an toàn, **tuyệt đối không in stack trace ra giao diện**, hiển thị mã `correlation_id` để khách cung cấp cho bộ phận hỗ trợ cùng nút **"Tải lại trang"**. |

---

## 3. Quy Chuẩn Responsive 5 Mốc Thiết Bị (`360px`, `390px`, `768px`, `1024px`, `1440px`)

Theo Mục 3.5 SRS và Rule `05-ui-ux-accessibility.md`, giao diện Mobile được thiết kế bố cục và thao tác riêng, kiểm tra nghiêm ngặt ở 5 kích thước màn hình:

1. **`360px` & `390px` (Mobile Compact & Standard)**:
   - Không có bất kỳ phần tử nào gây tràn ngang (`document.documentElement.scrollWidth <= window.innerWidth`).
   - **Phần trên Trang chủ (`index.html` Hero)**: Ẩn thanh S-Curve Notch ngang dành cho desktop, thay bằng thanh Header gọn gồm Logo + Nút `Đặt tour` + Nút mở `MobileNavDrawer`; 3 điểm `.hotspot` và `.feature-card` xếp chồng hợp lý hoặc chuyển thành dải thẻ vuốt ngang (`snap-x`) dưới khối tiêu đề Hero để không đè lên chữ `.hero-title`.
   - **Trang Chi tiết Tour (`/tours/[slug]`)**: Khung đặt tour chuyển thành thanh Bottom Action Bar cố định ở đáy màn hình (`Giá từ X ₫ / khách` + nút `"Chọn ngày & Đặt chỗ"` mở Bottom Sheet).
   - **Trang Danh sách Tour (`/tours`, `/search`)**: Cột bộ lọc chuyển thành nút `"Bộ lọc (N)"` cố định phía trên danh sách, mở Full-height Bottom Sheet có nút `"Áp dụng"` và `"Đặt lại"`.
2. **`768px` (Tablet Portrait)**:
   - Lưới `TourCard` và `DestinationCard` hiển thị 2 cột (`grid-cols-2`); Bản đồ tương tác `#explore` xếp cột Bản đồ phía trên và cột Chi tiết `#hotspot-detail-card` ngay bên dưới.
3. **`1024px` (Laptop / Tablet Landscape)**:
   - Hiển thị đầy đủ thanh điều hướng ngang, bố cục 2 cột của `#explore` (`1fr` + `340px`) và trang Chi tiết Tour (`8 cột` nội dung + `4 cột` Sticky Booking Panel).
4. **`1440px+` (Desktop Widescreen)**:
   - Container `1280px` căn giữa cân đối, Hero Banner toàn màn hình giữ nguyên tỷ lệ điện ảnh 4K của `index.html`, lưới `TourCard` 3 cột và Bento Grid 12 cột bất đối xứng.
