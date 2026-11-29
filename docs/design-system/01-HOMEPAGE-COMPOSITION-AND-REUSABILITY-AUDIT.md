# Báo Cáo Rà Soát Cấu Trúc Trang Chủ (`index.html` + `index_bottom.html`) & Ma Trận Tái Sử Dụng Component — Healing Tourism

> **Tài liệu**: `01-HOMEPAGE-COMPOSITION-AND-REUSABILITY-AUDIT.md`  
> **Agent thực hiện**: `frontend-ui-ux-engineer` (`product-ui-ux-designer` + `senior-frontend-engineer`)  
> **Trạng thái**: `IN_REVIEW` (Thuộc nhiệm vụ `T1-01` — Slice 1: Foundation & Design System)  
> **Tham chiếu SRS**: Mục 3 (`3.1`..`3.6`), Mục 4 (`PAGE-01`..`PAGE-26`), Mục 5 (`FR-01`..`FR-07`)

---

## 1. Cấu Trúc Ghép Nối Tổng Thể Trang Chủ (`PAGE-01: /`)

Theo thiết kế gốc trong repository và xác nhận của Chủ dự án, **Trang chủ (`PAGE-01: /`)** là sự hợp nhất liền mạch theo chiều dọc của 2 tệp giao diện:

1. **Phần trên của Trang chủ (Above-the-Fold Hero Stage)** — `index.html` (`225` dòng) + `styles.css` (`582` dòng) + `background.jpg` (`3840x2160`) + `assets/card-thumb.jpg`:
   - Khung Hero toàn màn hình (`100vw x 100vh`) theo phong cách **Cinematic Adventure + Glassmorphism**.
   - Gồm 6 thành phần thị giác cốt lõi:
     1. **Ảnh nền phong cảnh 4K (`.hero-bg`)**: Sử dụng `background.jpg` nguyên bản không làm mờ.
     2. **Thanh Header đỉnh trang (`.top-header`)**:
        - Logo thương hiệu đỉnh núi (`.brand-logo`, `.logo-icon`, `.brand-text`) ở góc trái trên.
        - Thanh điều hướng kính mờ tạo hình đường cong chữ S ở chính giữa (`.nav-notch-wrapper`, `.nav-notch` với `backdrop-filter: blur(14px) saturate(140%)`, mặt nạ SVG `mask-image` và viền sáng chuyển sắc `.nav-notch-border`), hiển thị vạch chỉ báo `.active-indicator` màu xanh lime (`#b5f078`).
        - Nút kêu gọi hành động dạng viên thuốc ở góc phải trên (`.btn-pill.btn-plan` với nền gradient lime `#dcfab9 -> #aee96c -> #9de255` và vòng tròn mũi tên tối `.btn-arrow-circle` có viền trăng khuyết trắng `box-shadow: 2px 0 0 1.6px #ffffff`).
     3. **Khối thông điệp chính bên trái (`.hero-content`)**:
        - Dòng Eyebrow (`.eyebrow`: `EXPLORE • HIKE • DISCOVER`),
        - Tiêu đề lớn `h1.hero-title` (`clamp(40px, min(5.9cqw, 9.4cqh), 92px)`) với từ khóa nhấn màu chuyển sắc xanh lime (`.text-accent`),
        - Đoạn mô tả `.hero-description`,
        - Nút CTA chính `.btn-pill.btn-explore`.
     4. **3 Điểm tương tác nổi trên phong cảnh (`.hotspot`)**:
        - `.hotspot-mountains` (`left: 55.6%; top: 22.2%`),
        - `.hotspot-lakes` (`left: 57.4%; top: 48.2%`),
        - `.hotspot-campsites` (`left: 46.2%; top: 60.8%`),
        - Mỗi điểm gồm chốt định vị tròn trắng có tâm tối (`.hotspot-pin`) và nhãn kính mờ (`.hotspot-pill`).
     5. **Thanh thống kê kính mờ góc trái dưới (`.stats-bar`)**:
        - Khung kính mờ tối (`rgba(14, 24, 28, 0.54)`), chia 3 cột ngăn cách bởi `.stat-divider` với icon vector nét mảnh màu `#b9f27c`.
     6. **Thẻ điểm đến/tour nổi góc phải dưới (`aside.feature-card`)**:
        - Khung kính mờ (`backdrop-filter: blur(16px) saturate(150%)`), ảnh đại diện `assets/card-thumb.jpg` tỉ lệ `178/138`, nút mở rộng tròn `.card-expand-btn`, tiêu đề, địa điểm kèm icon ghim, mô tả và bộ chấm chuyển slide (`.card-dots` / `.dot-ind.active`).

2. **Phần dưới của Trang chủ (Below-the-Fold Body Sections, Modals & Footer)** — `index_bottom.html` (`2.894` dòng):
   - Nối tiếp ngay dưới cạnh đáy của `.hero-frame` (`index.html`) thông qua khối chuyển tiếp **`HERO-TO-LIGHT SEAMLESS TRANSITION BRIDGE`** (`dòng 597–635`):
     - Chuyển màu nền từ tông rừng tối ở chân ảnh Hero (`#13291A -> #1B3923 -> #22482B`) qua 3 lớp sóng đồi chè/núi SVG (`#22482B`, `#DCE9D5`, `#FAFBF8`) sang bề mặt sáng **Alabaster (`#FAFBF8`)** và **Meadow (`#F1F5EC`)**.
   - Gồm 9 phân vùng nối tiếp theo thứ tự từ trên xuống dưới:
     1. **Thanh tiến trình cuộn trang (`#scroll-progress-bar`)**: Cố định trên đỉnh trình duyệt (`height: 3px`, gradient `#1F6E43 -> #B8F255 -> #F4B852`).
     2. **Cầu chuyển tiếp Hero-to-Light & Thanh điều hướng dính nổi (`header.sticky.top-3` + `.glass-nav`)**: Xuất hiện khi người dùng cuộn xuống phần thân trang, kèm Mobile Menu Drawer (`#mobile-menu`) và nút CTA từ tính `.btn-magnetic`.
     3. **Dải băng chữ chạy (`.marquee-ribbon`)**: Chạy ngang vô tận trên nền `#F1F5EC`, tạm dừng khi di chuột vào.
     4. **Section 1 — Điểm đến & Hành trình nổi bật (`section#destinations`)**: Thanh lọc trượt có pill tối `#0F2419` (`#filter-track` + `#filter-slider-pill`), lưới 6 thẻ `.tilt-card` có hiệu ứng nghiêng 3D và vệt nắng `.tilt-glare`, thanh đếm số lượng tuyến cuối mục.
     5. **Section 2 — Bản đồ hành trình tương tác 2 cột & Bộ đếm thống kê (`section#explore`)**:
        - Khung 2 cột nền rừng sâu `#10261B` (`rounded-[16px]`): Cột trái `#map-canvas` với 2 lớp ảnh nền crossfade (`.map-bg-layer`), đường nối hành trình SVG Bezier tính toán động theo tọa độ tâm 4 điểm `.map-hotspot` (`#map-route-svg`), và thanh telemetry góc dưới trái (`#telemetry-gps`, `#telemetry-temp`, `#telemetry-status`); Cột phải `aside#hotspot-detail-card.glass-forest-dark` hiển thị ảnh `16:10`, độ cao, độ khó, thời lượng, mùa đẹp nhất và nút chuyển trước/sau.
        - Hàng 4 thẻ thống kê nền trắng có bộ đếm tăng dần khi cuộn tới (`.stat-counter`).
     6. **Section 3 — Danh mục trải nghiệm Bento Grid bất đối xứng (`section#experiences`)**: Lưới 12 cột gồm 4 thẻ `.bento-card` (`7 cột x 2 hàng`, `5 cột`, `5 cột`, `12 cột`) với lớp phủ chuyển sắc chuyên biệt (`.scrim-emerald`, `.scrim-sunrise`, `.scrim-teal`, `.scrim-twilight`) và ngăn quyền lợi mở rộng khi hover/focus (`.bento-perks`).
     7. **Section 4 — Giới thiệu thương hiệu & Giá trị cốt lõi (`section#about`)**: Bố cục 2 cột trên nền vân địa hình `.topo-meadow`, gồm collage 2 ảnh chồng lớp có hiệu ứng parallax (`.parallax-el`), 2 thẻ chỉ số nổi và 3 thẻ giá trị cốt lõi.
     8. **Section 5 — Câu chuyện & Đánh giá từ khách hàng (`section#stories`)**: Carousel tự động chuyển trang có thanh tiến trình (`#testimonial-progress`), nút điều hướng vuông bo góc `8px`, thẻ đánh giá 5 sao kèm nhãn `Verified Trail`.
     9. **Section 6 — Banner kêu gọi hành động (`section#plan`) & Chân trang (`footer#contact`)**: Banner CTA có ảnh nền parallax và Footer nền `#0C1D14` 4 cột kèm form đăng ký bản tin (`#newsletter-form`), cùng 2 Modal (`#destination-modal`, `#planner-modal`) và hệ thống Toast (`#toast-root`).

---

## 2. Quy Tắc Kỹ Thuật Khi Hợp Nhất `index.html` (Phần Trên) và `index_bottom.html` (Phần Dưới) Thành Route `/` (`PAGE-01`)

Khi chuyển hóa 2 file bản mẫu vào trang chủ `src/app/(public)/page.tsx` (trong khi **giữ nguyên 100% file gốc `index.html`, `index_bottom.html`, `styles.css` ở thư mục root** theo `ADR-004`), cần xử lý 5 điểm khớp nối kỹ thuật sau:

| STT | Hạng mục khớp nối | Hiện trạng trong 2 file tách rời | Giải pháp kỹ thuật khi hợp nhất trên Trang chủ (`/`) |
| :--- | :--- | :--- | :--- |
| **1** | **Khóa cuộn dọc (`overflow: hidden`) trên `html, body`** | `styles.css` (dòng 17–34) đang đặt `html, body { width: 100vw; height: 100vh; overflow: hidden; }` vì `index.html` ban đầu chỉ hiển thị riêng khung Hero. | Chuyển thuộc tính `width: 100%; height: 100vh; min-height: 680px; overflow: hidden; container-type: size;` vào riêng phần tử `<section class="hero-frame">`, trong khi `html, body` đặt `overflow-x: hidden; overflow-y: auto;` để cuộn mượt từ Hero (`index.html`) xuống cầu chuyển tiếp SVG và phần thân (`index_bottom.html`). |
| **2** | **Điều phối 2 thanh Header (`.top-header` và `header.sticky.top-3`)** | `index.html` có `.top-header` (Curved Glassmorphic S-Curve Notch) ở đỉnh Hero; `index_bottom.html` có `header.sticky.top-3` (`.glass-nav` nền sáng) ngay dưới cầu chuyển tiếp. | Giữ `.top-header` (S-Curve Glass Notch) nằm tuyệt đối ở đỉnh khung Hero (`100vh`), và giữ thanh `.glass-nav` ở vị trí `sticky top-3 z-40` ngay dưới cầu nối `HERO-TO-LIGHT SEAMLESS TRANSITION BRIDGE`. Khi người dùng ở phần Hero thì thấy S-Curve Notch; khi cuộn qua cầu nối xuống phần nền sáng `#FAFBF8` thì thanh `.glass-nav` tự động neo dính ở đỉnh màn hình. Đồng bộ đầy đủ các liên kết điều hướng theo `FR-01` (`/`, `/explore`, `/tours`, `/destinations`, `/activities`, `/blog`, `/about`, `/contact`, `/search`, `/favorites`, `/login` hoặc `/profile`). |
| **3** | **Tương tác từ phần trên (`index.html`) xuống phần dưới (`index_bottom.html`)** | Trong `index.html`, nút `.btn-explore` trỏ tới `#explore`, nút `.btn-plan` trỏ tới `#plan`, và 3 điểm `.hotspot` chưa gắn sự kiện click. | Trên trang chủ `/`: 3 điểm `.hotspot-mountains`, `.hotspot-lakes`, `.hotspot-campsites` trên Hero khi nhấn sẽ cuộn mượt xuống `#explore` và kích hoạt đúng điểm hotspot tương ứng trên bản đồ (`selectHotspot('mountains' \| 'lakes' \| 'campsites')`) hoặc chuyển hướng sang `/tours?activity=...`; nút mở rộng `.card-expand-btn` trên `.feature-card` mở modal xem nhanh hoặc điều hướng tới `/tours/[slug]`. |
| **4** | **Chuẩn hóa dữ liệu thật & Loại bỏ tính giá giả lập ở Client** | `index.html` và `index_bottom.html` đang có các con số tĩnh (`300+ Destinations`, `50K+ Happy Travelers`, `4.8`) và `#planner-modal` tính giá bằng USD ở client. | Theo `FR-02`, `FR-19` và Rule `01-product-scope.md`, `04-booking-payments.md`: các chỉ số thống kê, danh sách tour/điểm đến và đánh giá phải nạp từ Backend API / PostgreSQL (hoặc gắn badge `[Dữ liệu Demo]` rõ ràng khi ở chế độ phát triển); công cụ lập kế hoạch chuyến đi (`#planner-modal`) hiển thị giá tham khảo bằng **VND số nguyên** từ bảng `tours`/`tour_departures` và khi nhấn đặt chỗ sẽ chuyển sang luồng `/tours/[slug]` $\rightarrow$ `/checkout` có kiểm tra tồn chỗ & giữ chỗ tại server, tuyệt đối không báo đặt tour thành công giả lập ở client. |
| **5** | **Tài nguyên hình ảnh & Bản địa hóa Việt Nam** | `index.html` dùng ảnh local `background.jpg` và `assets/card-thumb.jpg`; `index_bottom.html` đang gọi 24 URL `images.unsplash.com` và tên địa danh nước ngoài. | Tận dụng toàn bộ bộ ảnh chất lượng cao có sẵn trong repo (`background.jpg`, `assets/hero-bg.jpg`, `assets/card-thumb.jpg`, `assets/alpine-bg.jpg`, `assets/alpine-inner.jpg`, `assets/tea-hills-bg.jpg`) và bổ sung bộ ảnh điểm đến chữa lành Việt Nam (Đà Lạt, Mộc Châu, Tà Xùa, Ninh Bình, Pù Luông, Hồ Ba Bể...) định dạng WebP/AVIF lưu cục bộ trong `public/images/`, loại bỏ hoàn toàn phụ thuộc `images.unsplash.com` và `cdn.tailwindcss.com`. |

---

## 3. Ma Trận Kiểm Kê Tài Nguyên & Tái Sử Dụng Component (`Reusability Matrix`)

Không triển khai lại từ đầu các component đã có thiết kế hoàn chỉnh trong `index.html` (`styles.css`) và `index_bottom.html`. Bảng dưới đây ánh xạ từng thành phần hiện có sang hệ thống Component dùng chung của dự án:

### 3.1. Tài nguyên Hình ảnh Hiện Có trong Repository

| File đường dẫn | Kích thước | Vai trò hiện tại & Kế hoạch tái sử dụng |
| :--- | :--- | :--- |
| `background.jpg` | `2.02 MB` (`3840x2160`) | Ảnh nền 4K chính của Hero trang chủ (`index.html` `.hero-bg`). Sẽ xuất thêm bản tối ưu `AVIF`/`WebP` đa kích thước (`640w`, `1024w`, `1920w`, `2560w`) phục vụ `srcset`/`sizes` và preload LCP. |
| `assets/hero-bg.jpg` | `2.10 MB` | Ảnh phong cảnh núi rừng bình minh chất lượng cao, dùng cho Hero Slide 2 hoặc Banner trang Khám phá (`/explore`). |
| `assets/card-thumb.jpg` | `157.7 KB` | Ảnh đại diện của thẻ `.feature-card` góc phải dưới Hero (`index.html`). |
| `assets/tea-hills-bg.jpg` | `3.35 MB` | Ảnh đồi chè sương sớm, dùng cho danh mục *Healing Tourism / Slow Travel / Săn mây* và trang Điểm đến (`/destinations`). |
| `assets/alpine-bg.jpg` | `792.3 KB` | Ảnh dãy núi cao nguyên, dùng cho nền Bản đồ hành trình (`#explore` `#map-canvas`) thay thế ảnh Unsplash ngoài. |
| `assets/alpine-inner.jpg` | `2.72 MB` | Ảnh thung lũng và rừng thông, dùng cho thẻ chi tiết bản đồ (`#hotspot-detail-card`) và trang Giới thiệu (`/about`). |
| `assets/reference-ui.jpg` | `192.8 KB` | Ảnh mẫu tham chiếu thị giác ban đầu — **Chỉ giữ trong `assets/` để đối chiếu thiết kế, tuyệt đối không dùng làm ảnh nền hay nội dung hiển thị trên website** (tuân thủ Mục 3.6 SRS). |

### 3.2. Danh Mục Component Trích Xuất Từ `index.html` & `index_bottom.html`

| Mã Component | Nguồn trích xuất (File & Selector) | Tên Component trong Design System | Các trang tái sử dụng (`PAGE-01`..`PAGE-26`) |
| :--- | :--- | :--- | :--- |
| **CMP-01** | `index.html` (`.top-header`, `.nav-notch-wrapper`, `.nav-notch`, `.nav-notch-border`) | `HeroGlassNotchNavbar` | `PAGE-01` (`/` — Phần trên Hero), `PAGE-02` (`/explore` — Hero) |
| **CMP-02** | `index_bottom.html` (`header.sticky.top-3`, `.glass-nav`, `#mobile-menu`) | `StickyFrostedNavbar` & `MobileNavDrawer` | Toàn bộ 24 trang Public & Customer (`PAGE-01` khi cuộn xuống dưới Hero, `PAGE-02`..`PAGE-24`) |
| **CMP-03** | `index.html` (`.btn-pill`, `.btn-arrow-circle`) & `index_bottom.html` (`.btn-magnetic`, `.btn-outline-crisp`) | `Button` (`variant="lime-pill" \| "outline-crisp" \| "pine-solid" \| "ghost"`) | Toàn bộ 26 trang (`PAGE-01`..`PAGE-26`) |
| **CMP-04** | `index.html` (`.hotspot`, `.hotspot-pin`, `.hotspot-pill`) | `HeroLandscapeHotspot` | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-06` (`/destinations/[slug]`) |
| **CMP-05** | `index.html` (`.stats-bar`, `.stat-item`) & `index_bottom.html` (`.stat-counter` cards) | `TrustMetricsBar` (Dark Glass & Crisp White variants) | `PAGE-01` (`/`), `PAGE-22` (`/about`), `PAGE-25` (`/partner`), `PAGE-26` (`/admin`) |
| **CMP-06** | `index.html` (`aside.feature-card`, `.card-thumb-wrap`, `.card-dots`) | `HeroFeaturedTourCard` | `PAGE-01` (`/`), `PAGE-02` (`/explore`) |
| **CMP-07** | `index_bottom.html` (Dòng 597–635 SVG multi-tone mountain waves) | `HeroToLightWaveBridge` | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-06` (`/destinations/[slug]`), `PAGE-08` (`/activities/[slug]`) |
| **CMP-08** | `index_bottom.html` (`.filter-track`, `#filter-slider-pill`, `.filter-tab-btn`) | `SlidingPillFilterTabs` | `PAGE-01` (`/`), `PAGE-03` (`/tours`), `PAGE-05` (`/destinations`), `PAGE-07` (`/activities`), `PAGE-13` (`/my-bookings`) |
| **CMP-09** | `index_bottom.html` (`.tilt-card`, `.tilt-glare`, `.photo-zoom`, `.glass-pill-light`) | `TourCard` & `DestinationCard` | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-03` (`/tours`), `PAGE-05` (`/destinations`), `PAGE-09` (`/search`), `PAGE-15` (`/favorites`) |
| **CMP-10** | `index_bottom.html` (`#explore`, `#map-canvas`, `#map-route-svg`, `.map-hotspot`, `#hotspot-detail-card`) | `InteractiveTrailMapStage` | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-04` (`/tours/[slug]`), `PAGE-06` (`/destinations/[slug]`) |
| **CMP-11** | `index_bottom.html` (`#experiences`, `.bento-card`, `.scrim-*`, `.bento-perks`) | `ExperienceBentoGrid` | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-07` (`/activities`) |
| **CMP-12** | `index_bottom.html` (`#about`, `.parallax-el` photo collage + 3 pillar cards) | `BrandStoryCollage` | `PAGE-01` (`/`), `PAGE-22` (`/about`) |
| **CMP-13** | `index_bottom.html` (`#stories`, `#stories-track`, `#testimonial-progress`) | `VerifiedReviewsCarousel` | `PAGE-01` (`/`), `PAGE-04` (`/tours/[slug]#reviews`) |
| **CMP-14** | `index_bottom.html` (`#destination-modal`, `#planner-modal`, `.modal-backdrop`, `.modal-box`) | `AccessibleDialogModal` | Toàn bộ 26 trang (Quick View, Trip Planner, Cancel/Refund Request, Review Form, Admin Confirmations) |
| **CMP-15** | `index_bottom.html` (`#toast-root`, `showToast()`) | `ToastNotificationRegion` (`aria-live="polite"`) | Toàn bộ 26 trang (`PAGE-01`..`PAGE-26`) |
| **CMP-16** | `index_bottom.html` (`footer#contact`, `#newsletter-form`) | `GlobalAlpineFooter` | Toàn bộ 24 trang Public & Customer (`PAGE-01`..`PAGE-24`) |
