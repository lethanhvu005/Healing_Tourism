# Đặc Tả Design System & Hợp Đồng 22 Component Tái Sử Dụng — Healing Tourism

> **Tài liệu**: `02-DESIGN-SYSTEM-AND-COMPONENT-CONTRACTS.md`  
> **Agent thực hiện**: `frontend-ui-ux-engineer` (`product-ui-ux-designer` + `senior-frontend-engineer`)  
> **File Token CSS**: [tokens.css](file:///c:/ProjectCV/Healing_Tourism/src/styles/tokens.css)  
> **Tham chiếu SRS**: Mục 3.1, 3.2, 3.3, 3.4, 3.5, 3.6 & Mục 16 (`NFR-01`, `NFR-03`, `NFR-04`)

---

## 1. Hệ Thống Bảng Màu Kép (Dual-Atmosphere Color Palette) & Kiểm Định Độ Tương Phản WCAG 2.2 AA

Giao diện Healing Tourism kết hợp hài hòa giữa **Khung cảnh Điện ảnh Ban đêm / Kính mờ (Cinematic Dark & Glass)** ở phần trên trang chủ (`index.html` + `styles.css`, Mục 3.2 SRS) và **Bề mặt Sáng Tự nhiên Editorial (Sunlit Editorial Nature)** ở phần dưới trang chủ (`index_bottom.html`) cùng các trang giao dịch/quản trị.

### 1.1. Bảng Màu Đề Xuất SRS (Mục 3.2) & Hiệu Chỉnh Tương Phản WCAG 2.2 AA

| Tên màu | Mã màu gốc | Biến CSS (`tokens.css`) | Ngữ cảnh sử dụng | Cặp màu văn bản / nền đối ứng | Tỷ lệ tương phản | Đánh giá WCAG 2.2 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Deep Night** | `#101C24` | `--ht-deep-night` | Nền chính khu vực Hero tối, Modal Backdrop, Auth Card tối | Chữ `--ht-cloud-white` (`#F5F7F2`) | **15.8 : 1** | **AAA Pass** |
| **Mountain Blue** | `#192C36` | `--ht-mountain-blue` | Nền phụ, thẻ kính mờ trên nền tối (`.feature-card`, `.stats-bar`) | Chữ `--ht-cloud-white` (`#F5F7F2`) | **12.6 : 1** | **AAA Pass** |
| **Adventure Green** | `#B9F77A` | `--ht-adventure-green` | Màu thương hiệu chính, nút CTA `.btn-pill`, chỉ báo active, chữ nhấn trên nền tối | Chữ trên nút dùng `--ht-pine-900` (`#0F2419`) hoặc `#101C24` | **12.1 : 1** | **AAA Pass** *(Cấm dùng chữ trắng trên nền `#B9F77A`)* |
| **Soft Lime** | `#D9F9AD` | `--ht-soft-lime` | Màu điểm nhấn phụ, hover state của CTA, highlight badge trên nền tối | Chữ trên nền dùng `#0F2419` / `#101C24` | **14.2 : 1** | **AAA Pass** |
| **Cloud White** | `#F5F7F2` | `--ht-cloud-white` | Văn bản chính trên nền tối (`Deep Night`, `Mountain Blue`, `Pine 950`) | Trên nền `#101C24` / `#0C1D14` | **15.8 : 1** | **AAA Pass** |
| **Muted Gray** | `#91A2AA` | `--ht-muted-gray` | Văn bản phụ trên nền tối (`#101C24`, `#0C1D14`) | Trên nền `#101C24` | **6.4 : 1** | **AA Pass** *(Chỉ dùng trên nền tối `<= #192C36`)* |

### 1.2. Bảng Màu Bề Mặt Sáng & Rừng Thông Sâu (Trích xuất từ `index_bottom.html`)

| Tên màu | Mã màu | Biến CSS (`tokens.css`) | Ngữ cảnh sử dụng | Cặp màu đối ứng & Tỷ lệ tương phản | Đánh giá WCAG 2.2 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Alabaster Canvas** | `#FAFBF8` | `--ht-canvas-alabaster` | Nền trang chính cho phần dưới Trang chủ, Danh sách/Chi tiết Tour, Checkout | Chữ `--ht-ink-primary` (`#0F2419`) $\rightarrow$ **15.4 : 1** | **AAA Pass** |
| **Meadow Surface** | `#F1F5EC` | `--ht-surface-meadow` | Dải phân tách có vân địa hình `.topo-meadow`, nền chip, header bảng | Chữ `--ht-ink-body` (`#465B4E`) $\rightarrow$ **6.3 : 1** | **AA Pass** |
| **Muted Ink (Adjusted)** | `#586E60` | `--ht-ink-muted` | Văn bản chú thích trên nền sáng (`#FAFBF8`, `#F1F5EC`) *(điều chỉnh từ `#6F8477`)* | Trên nền `#F1F5EC` $\rightarrow$ **4.75 : 1**; trên `#FAFBF8` $\rightarrow$ **5.15 : 1** | **AA Pass** |
| **Botanical Emerald** | `#1F6E43` | `--ht-botanical` | Màu nhấn thương hiệu trên nền sáng, link, active border, badge thiên nhiên | Trên nền `#FFFFFF` $\rightarrow$ **6.1 : 1** | **AA Pass** |
| **Lake Teal** | `#157A74` | `--ht-lake-teal` | Nhãn điểm đến hồ/thác nước, trạng thái thông tin (`Info`) | Trên nền `#FFFFFF` $\rightarrow$ **5.2 : 1** | **AA Pass** |
| **Sunrise Dark** | `#9A5B06` | `--ht-sunrise-dark` | Văn bản cảnh báo / giữ chỗ TTL trên nền vàng nhạt `#FFF5E4` | Trên nền `#FFF5E4` $\rightarrow$ **5.4 : 1** | **AA Pass** |
| **Deep Pine 950/850** | `#0C1D14` / `#10261B` | `--ht-pine-950` / `--ht-pine-850` | Khung Bản đồ hành trình (`#explore`) và Global Footer (`#contact`) | Chữ `#FFFFFF` $\rightarrow$ **16.8 : 1** | **AAA Pass** |

---

## 2. Hệ Thống Typography, Spacing & Grid

### 2.1. Typography (Hỗ trợ đầy đủ dấu Tiếng Việt)
- **Display & Heading Font**: `Plus Jakarta Sans` (`weights: 600, 700, 800`), `letter-spacing: -0.02em`, `line-height: 1.08–1.18`.
- **Body & UI Font**: `Inter` (`weights: 400, 500, 600, 700`), `line-height: 1.55–1.65`, đảm bảo không bị cắt dấu tiếng Việt ở các chữ in hoa có dấu (`Ấ`, `Ể`, `Ữ`, `Đ`).
- **Monospace Font** (Mã đơn hàng `booking_code`, đồng hồ đếm ngược giữ chỗ TTL, tọa độ GPS): `JetBrains Mono` / `ui-monospace`, bật `font-variant-numeric: tabular-nums` để số tiền VND và đồng hồ đếm ngược không bị giật ngang khi thay đổi.

### 2.2. Spacing & Grid System
- **Base Unit**: `4px` (`0.25rem`). Thang khoảng cách chuẩn: `4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 112px`.
- **Container**: Chiều rộng tối đa `1280px` (`max-w-7xl`), padding ngang tự thích ứng: `16px` (`< 640px`), `24px` (`640px–1023px`), `32px` (`>= 1024px`).
- **Grid**:
  - **Public Discovery & Bento**: Lưới 12 cột (`gap: 24px` đến `28px`).
  - **Tour Listing & Search Results**: Cột trái Bộ lọc `280px` cố định trên Desktop (Drawer trượt từ dưới lên trên Mobile) + Cột phải Lưới 3 cột (`1440px`), 2 cột (`768px–1024px`), 1 cột (`360px–639px`).
  - **Tour Details & Checkout**: Bố cục 2 cột `8/12` (Nội dung chính) + `4/12` (Sticky Booking / Order Summary Panel; trên Mobile chuyển thành thanh tóm tắt neo dưới đáy `fixed bottom-0` cao `72px` kèm Drawer mở rộng).
  - **Admin & Partner Portal**: Sidebar dọc thu gọn được (`256px` / `72px`) + Vùng làm việc chính có `Data Table` và `Detail Drawer` trượt ngang.

---

## 3. Hợp Đồng Chi Tiết 22 Component Tái Sử Dụng (Mục 5 & Mục 3.3 SRS)

Mỗi component dưới đây được chuẩn hóa về biến thể (`variants`), trạng thái (`states`), hỗ trợ bàn phím (`keyboard`), và ngữ nghĩa (`ARIA`):

| STT | Tên Component | Biến thể & Thuộc tính cốt lõi | Trạng thái bắt buộc & Quy tắc Accessibility (WCAG 2.2 AA) |
| :--- | :--- | :--- | :--- |
| **1** | **Design Tokens** (`src/styles/tokens.css`) | Màu sắc, Typography, Spacing, Radius (`4px`..`16px`, `999px`), Shadows, Easing. | Tích hợp sẵn `:focus-visible` rõ nét và `@media (prefers-reduced-motion: reduce)`. |
| **2** | **Typography** (`Heading`, `Text`, `Eyebrow`, `PriceVnd`) | `PriceVnd`: nhận số nguyên `amountVnd: bigint \| number`, định dạng `1.890.000 ₫` với `tabular-nums`. | Tuyệt đối không nhận số thực `float`; nếu giá là giá khởi điểm phải có nhãn `"Giá từ"`. |
| **3** | **Color Palette & Theme Surface** | `Surface="hero-dark" \| "alabaster" \| "meadow-topo" \| "pine-stage"`. | Tự động áp dụng màu chữ và focus ring tương phản đạt chuẩn `>= 4.5:1`. |
| **4** | **Spacing & Container** (`Container`, `Section`) | `size="default (1280px)" \| "narrow (960px)" \| "wide (1440px)"`. | Sử dụng thẻ ngữ nghĩa `<section aria-labelledby="...">`. |
| **5** | **Grid & Bento Grid** (`Grid`, `BentoGrid`, `BentoCard`) | Kế thừa `.bento-card` và `.scrim-emerald \| sunrise \| teal \| twilight` từ `index_bottom.html`. | Các thẻ `.bento-card` hỗ trợ `tabindex="0"`, mở rộng `.bento-perks` cả khi `:hover` và `:focus-within` (và hiển thị mặc định trên màn hình cảm ứng `@media (hover: none)`). |
| **6** | **Button** (`Button`) | 4 biến thể: `lime-pill` (kế thừa `.btn-pill` / `.btn-magnetic` có vòng tròn mũi tên), `outline-crisp` (`.btn-outline-crisp` bo góc `8px`), `pine-solid` (`#0F2419`), `danger` (`#A8201A`). | Có trạng thái `loading` (hiển thị spinner + `aria-busy="true"` + khóa nhấn đúp khi gửi đơn đặt tour), `disabled`; kích thước vùng chạm tối thiểu `44x44px` trên mobile. |
| **7** | **Input** (`Input`, `Textarea`, `SearchBox`) | Bo góc `8px`, viền `#DCE5D8`, focus viền `#1F6E43` + ring. `SearchBox` hỗ trợ tìm nhanh Điểm đến, Ngày đi, Số khách, Hoạt động (`FR-03`). | Mọi input bắt buộc có `<label htmlFor="...">` hiển thị rõ; thông báo lỗi gắn qua `aria-describedby` và `aria-invalid="true"`. |
| **8** | **Select** (`Select`, `FilterChipGroup`) | Kế thừa style `#planner-destination-select` và `.style-chip` từ `index_bottom.html`. | Điều hướng bằng phím mũi tên `Up/Down`, `Enter`, `Escape`; không mất giá trị khi form báo lỗi. |
| **9** | **Date Picker & Departure Selector** (`DepartureDatePicker`) | Hiển thị lịch khởi hành theo `tour_departures` thực tế từ server: ngày đi, ngày về, giá VND theo ngày, số chỗ còn lại (`remaining_seats`), trạng thái `OPEN \| SOLD_OUT \| CUTOFF_PASSED`. | Ngày hết chỗ (`remaining_seats === 0`) hoặc quá hạn chót (`booking_cutoff_at`) bị vô hiệu hóa (`aria-disabled="true"`) kèm nhãn `"Hết chỗ"` / `"Đã đóng nhận khách"`. |
| **10** | **Tour Card** (`TourCard`) | Kế thừa `.tilt-card` từ `index_bottom.html`, bổ sung đầy đủ 11 trường theo **`FR-08`**: Ảnh đại diện (`aspect-[16/10]`, lazy-load), Tên tour, Địa điểm, Loại trải nghiệm, Thời lượng, Giá từ (`VND`), Đánh giá thực tế (hoặc nhãn `"Chưa có đánh giá"`), Điều kiện độ tuổi (`Từ 12 tuổi`), Mức độ vận động (`Easy/Moderate/Challenging`), Nút Yêu thích (`aria-pressed`), Nút Xem chi tiết (`/tours/[slug]`). | Không gộp cả thẻ thành một thẻ `<div>` có `onclick` đơn thuần: tiêu đề là `<a href="/tours/[slug]">`, nút Yêu thích là `<button type="button" aria-pressed="...">` độc lập để hỗ trợ chuột giữa (mở tab mới) và trình đọc màn hình. |
| **11** | **Destination Card** (`DestinationCard`) | Kế thừa `.tilt-card` + `.feature-card`: Ảnh đại diện, Tên điểm đến, Khu vực/Tỉnh thành, Mô tả ngắn, Số lượng tour đang mở bán thực tế (`FR-06`). | Hỗ trợ fallback gradient (`.fallbackGrad`) khi ảnh chậm hoặc lỗi mạng (`Mục 3.6 SRS`). |
| **12** | **Navigation** (`HeroGlassNotchNavbar`, `StickyFrostedNavbar`, `MobileNavDrawer`) | Đáp ứng đầy đủ **`FR-01`**: Logo, Trang chủ (`/`), Khám phá (`/explore`), Tour du lịch (`/tours`), Điểm đến (`/destinations`), Trải nghiệm (`/activities`), Cẩm nang (`/blog`), Giới thiệu (`/about`), Tìm kiếm (`/search`), Yêu thích (`/favorites` kèm badge số lượng), Đăng nhập / Tài khoản (`/login` hoặc `/profile`), Nút Đặt tour (`/tours`). | Hỗ trợ `aria-current="page"`, dropdown menu đóng bằng phím `Escape`, Mobile Drawer có focus trap và khóa cuộn nền. |
| **13** | **Sidebar** (`DashboardSidebar`, `CatalogFilterSidebar`) | Dùng cho Admin (`/admin`), Partner (`/partner`), Customer Account (`/profile`, `/my-bookings`) và cột lọc `/tours`, `/search`. | Tự động ẩn/hiện các mục menu theo quyền RBAC (nhưng quyền thực tế luôn kiểm tra ở server theo Rule `03-security-privacy.md`). |
| **14** | **Dialog / Modal** (`DialogModal`) | Kế thừa `.modal-backdrop` + `.modal-box` (`16px` radius) từ `#destination-modal` và `#planner-modal`. | Bắt buộc có `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, **Focus Trap** trong modal, đóng bằng phím `Escape`, và trả focus về đúng nút đã mở modal khi đóng. |
| **15** | **Dropdown** (`DropdownMenu`) | Menu chọn nhanh trên Navbar (`Điểm đến`, `Trải nghiệm`), menu tài khoản cá nhân và menu thao tác dòng trên bảng Admin. | Hỗ trợ `aria-expanded`, `aria-haspopup="menu"`, điều hướng bằng phím `Tab` và `ArrowUp/ArrowDown`. |
| **16** | **Toast & Notification** (`ToastRegion`, `HoldCountdownBanner`, `NotificationCenter`) | Kế thừa `#toast-root` từ `index_bottom.html`; bổ sung `HoldCountdownBanner` hiển thị thời gian giữ chỗ còn lại (`14:59`) tại trang `/checkout` và `/payment`. | Dùng `role="status"` (`aria-live="polite"`) cho thông báo thường và `role="alert"` (`aria-live="assertive"`) khi lỗi thanh toán hoặc sắp hết hạn giữ chỗ (`< 2 phút`). |
| **17** | **Badge** (`Badge`, `SafetyVerifiedBadge`, `BookingStatusBadge`) | Bo góc `6px`. Phân biệt màu VÀ biểu tượng/nhãn chữ cho: `Booking Status` (8 trạng thái), `Payment Status` (5 trạng thái), `Refund Status` (5 trạng thái), `Safety Verified` (`Đơn vị tổ chức đã xác minh`). | Không chỉ dùng màu sắc để biểu thị trạng thái (luôn kèm icon/chữ rõ ràng theo Rule `05-ui-ux-accessibility.md`). |
| **18** | **Skeleton** (`TourCardSkeleton`, `TableSkeleton`, `DetailSkeleton`) | Khung xương kích thước khớp 1:1 với component thật trên nền `#F1F5EC` để triệt tiêu Layout Shift (`CLS <= 0.1`). | Có `aria-busy="true"` và `aria-label="Đang tải dữ liệu..."`. |
| **19** | **Pagination** (`Pagination`) | Phân trang đồng bộ URL query (`?page=2&limit=12`), hiển thị tổng số kết quả thực tế. | Dùng `<nav aria-label="Phân trang">`, trang hiện tại có `aria-current="page"`. |
| **20** | **Data Table** (`DataTable`) | Bảng dữ liệu cho Admin (`/admin`) và Partner (`/partner`): hỗ trợ sắp xếp cột, lọc theo trạng thái, chọn dòng, thanh tìm kiếm và nút xuất CSV/Excel theo quyền (`FR-40`). | Trên màn hình nhỏ (`< 768px`), hỗ trợ cuộn ngang có chỉ báo bóng đổ hoặc chuyển sang dạng thẻ tóm tắt (`Responsive Card Stack`) để không vỡ giao diện. |
| **21** | **Empty State** (`EmptyState`) | Hiển thị khi tìm kiếm không có tour (`TC-01`), danh sách yêu thích trống, hoặc chưa có đơn hàng. | Có minh họa vector nhẹ, thông điệp rõ ràng và nút hành động phục hồi (ví dụ: `"Đặt lại bộ lọc"` hoặc `"Khám phá các tour nổi bật"`). |
| **22** | **Error State** (`ErrorState`, `BookingExceptionState`) | Bao phủ 9 trạng thái lỗi hệ thống & nghiệp vụ: `Network Error`, `Payment Failed`, `Booking Expired`, `Sold Out`, `Session Expired`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `500 Server Error`. | Giữ nguyên dữ liệu form khách đã nhập khi lỗi mạng (`TC-13`), hiển thị mã tham chiếu lỗi (`correlation_id`) và nút `"Thử lại"` idempotent hoặc kênh liên hệ hỗ trợ. |
