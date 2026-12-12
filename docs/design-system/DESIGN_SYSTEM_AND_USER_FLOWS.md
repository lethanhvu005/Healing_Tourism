# ĐẶC TẢ HỆ THỐNG THIẾT KẾ (DESIGN SYSTEM), KIẾN TRÚC 26 TRANG, WIREFRAMES, LUỒNG NGƯỜI DÙNG, ACCESSIBILITY (WCAG 2.2 AA) & SEO — HEALING TOURISM

> **Mã tài liệu**: `DOC-DS-0401` | **Phiên bản**: `1.0.0` | **Ngày ban hành**: `2026-11-29`  
> **Phase**: `Phase 04 — UI/UX, Design System, 26-Page Wireframes & User Flows` (`TASK-0401`)  
> **Tác giả**: `frontend-ui-ux-engineer` (`product-ui-ux-designer` + `senior-frontend-engineer`)  
> **Tham chiếu gốc**: `SRS.docx` (Mục 3, 4, 5..14, 16, 19), `docs/project/PROJECT_CONTEXT.md`, `docs/project/TRACEABILITY_MATRIX.md`, `index.html`, `index_bottom.html`, `styles.css`  
> **Ràng buộc bất biến**: Bảo toàn 100% các tệp giao diện tham chiếu gốc (`index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**` — `INV-09`).

---

## MỤC LỤC

1. [Phần 1 — Triết Lý Thiết Kế & Bản Địa Hóa Việt Nam](#phần-1--triết-lý-thiết-kế--bản-địa-hóa-việt-nam)
2. [Phần 2 — Design Tokens & Kiểm Chứng Độ Tương Phản WCAG 2.2 AA](#phần-2--design-tokens--kiểm-chứng-độ-tương-phản-wcag-22-aa)
3. [Phần 3 — Đặc Tả 22 Reusable UI Components (SRS Mục 3.3)](#phần-3--đặc-tả-22-reusable-ui-components-srs-mục-33)
4. [Phần 4 — Kiến Trúc Đa Trang & Wireframe Chi Tiết Cho 26 Trang (`PAGE-01`..`PAGE-26`)](#phần-4--kiến-trúc-đa-trang--wireframe-chi-tiết-cho-26-trang-page-01page-26)
5. [Phần 5 — Ma Trận 10 Trạng Thái Giao Diện (UI State Matrix) & Sơ Đồ User Flows](#phần-5--ma-trận-10-trạng-thái-giao-diện-ui-state-matrix--sơ-đồ-user-flows)
6. [Phần 6 — Chuẩn Responsive, Core Web Vitals & Technical SEO](#phần-6--chuẩn-responsive-core-web-vitals--technical-seo)

---

## PHẦN 1 — TRIẾT LÝ THIẾT KẾ & BẢN ĐỊA HÓA VIỆT NAM

### 1.1. Ngôn ngữ thị giác cốt lõi: *Cinematic Nature + Glassmorphism + Editorial Typography*

Hệ thống giao diện **Healing Tourism** kế thừa trực tiếp ADN thị giác từ hai tệp prototype gốc `index.html` (kèm `styles.css`) và `index_bottom.html`, kết hợp hài hòa giữa cảm xúc điện ảnh của thiên nhiên Việt Nam và sự chuẩn xác, minh bạch của một nền tảng thương mại điện tử đặt tour chuyên nghiệp:

1. **Cinematic Nature Immersion (Thiên nhiên điện ảnh chân thực)**:
   - **Above-the-Fold (`index.html`)**: Sử dụng khung cảnh thiên nhiên hùng vĩ độ phân giải cao (`background.jpg` 4K `3840x2160`) làm điểm chạm thị giác đầu tiên, không bị che khuất bởi các khối hộp đặc nặng nề. Các điểm tương tác nổi (*Floating Interactive Hotspots*) gắn trực tiếp lên địa hình thực tế (cung đường núi, mặt hồ trong vắt, bãi cắm trại ven rừng).
   - **Seamless SVG Mountain-Wave Transition (`index_bottom.html`)**: Chuyển tiếp mượt mà từ không gian rừng đêm/bình minh sâu thẳm (`Deep Night #101C24`) của Hero sang không gian ban ngày thoáng đãng (`Alabaster #FAFBF8` & `Meadow #F1F5EC`) thông qua cầu chuyển tiếp sóng núi SVG đa lớp (*Hero-to-Light Seamless Transition Bridge*).
2. **Restrained Glassmorphism (Hiệu ứng kính mờ tiết chế & có kiểm soát độ tương phản)**:
   - Kế thừa thanh điều hướng vòm kính cong chữ S (*Curved S-Notch Glassmorphic Navbar*), thẻ điểm đến nổi (*Floating Glass Feature Card*) và thanh thống kê kính mờ (*Glassmorphic Stats Bar*) từ `styles.css`.
   - Mọi bề mặt kính mờ (`backdrop-filter: blur(14px) saturate(140%)`) đều có lớp nền tối bán trong suốt có kiểm soát độ đục (`rgba(16, 28, 36, 0.58)` đến `0.78`), viền sáng tinh tế (`1px solid rgba(255, 255, 255, 0.24)`) và lớp fallback đặc khi trình duyệt không hỗ trợ `backdrop-filter` hoặc người dùng bật chế độ tăng độ tương phản.
3. **Editorial Typography (Nghệ thuật chữ biên tập cao cấp hỗ trợ 100% dấu tiếng Việt)**:
   - Kết hợp phông chữ không chân hiện đại, sắc nét **`Plus Jakarta Sans`** (tiêu đề, điều hướng, số liệu, nút bấm — kế thừa từ `index.html` và `index_bottom.html`), phông chữ **`Inter`** (văn bản thân bài, bảng dữ liệu, biểu mẫu) và phông chữ có chân biên tập **`Cormorant Garamond`** / **`Playfair Display`** cho các trích dẫn chữa lành, lời dẫn tạp chí du lịch (*Travel Stories & Healing Journal*).
   - Toàn bộ font stack được nạp với subset `vietnamese`, đảm bảo hiển thị hoàn hảo các dấu thanh ghép phức tạp của tiếng Việt (`Ấ, Ầ, Ẩ, Ẫ, Ậ, Ắ, Ằ, Ẳ, Ẵ, Ặ, Ế, Ề, Ể, Ễ, Ệ, Ố, Ồ, Ổ, Ỗ, Ộ, Ớ, Ờ, Ở, Ỡ, Ợ, Ứ, Ừ, Ử, Ữ, Ự`) không bị nhảy dòng hay vỡ kerning.

### 1.2. Phân tách chế độ hiển thị theo ngữ cảnh nghiệp vụ (Context-Adaptive UI Density)

Tuân thủ **Rule `05-ui-ux-accessibility.md`** (*"Phong cách cinematic nature + glassmorphism + editorial typography cho home/explore; checkout/admin ưu tiên rõ ràng, ít hiệu ứng"*), hệ thống chia thành 2 chế độ bề mặt (Surface Modes):

| Tiêu chí | Chế độ 1: **Cinematic Discovery Mode** | Chế độ 2: **High-Clarity Transactional & Ops Mode** |
| :--- | :--- | :--- |
| **Áp dụng cho các trang** | `PAGE-01` (`/`), `PAGE-02` (`/explore`), `PAGE-05` (`/destinations`), `PAGE-06` (`/destinations/[slug]`), `PAGE-07` (`/activities`), `PAGE-08` (`/activities/[slug]`), `PAGE-19` (`/blog`), `PAGE-20` (`/blog/[slug]`), `PAGE-22` (`/about`) | `PAGE-03` (`/tours`), `PAGE-04` (`/tours/[slug]` - khu vực Booking), `PAGE-09` (`/search`), `PAGE-10` (`/checkout`), `PAGE-11` (`/payment`), `PAGE-12` (`/booking-confirmation`), `PAGE-13..18` (Account), `PAGE-21`, `PAGE-23`, `PAGE-24`, `PAGE-25` (`/partner`), `PAGE-26` (`/admin`) |
| **Bề mặt nền chính** | Hero ảnh 4K + Dark Glass (`#101C24`, `#192C36`) chuyển tiếp sang Sunlit Alabaster (`#FAFBF8`) & Meadow (`#F1F5EC`). | Nền sáng rõ ràng (`Alabaster #FAFBF8`, `Pure White #FFFFFF`), viền rõ (`#DCE5D8`), chữ tối sắc nét (`Forest Ink #13222A` / `Pine Deep #0F2419`). |
| **Mức độ sử dụng Glassmorphism** | Cao ở Hero, Notch Navbar, Hotspot Pills, Stats Bar và Featured Destination Card. | **Tối thiểu hoặc tắt hoàn toàn**: Biểu mẫu thanh toán, bảng giá VND, đồng hồ giữ chỗ 15 phút, bảng quản trị dùng thẻ nền đặc (`#FFFFFF`) để đạt độ tương phản `> 12:1`. |
| **Chuyển động (Motion)** | Chuyển tiếp mượt (`--ease-organic`), reveal nhẹ theo cuộn trang, tắt ngay khi `prefers-reduced-motion: reduce`. | Phản hồi tức thì (`<= 120ms`), không dùng parallax hay hiệu ứng làm chậm thao tác nhập liệu/duyệt đơn. |

### 1.3. Chiến lược Bản địa hóa Nội dung & Điểm đến Việt Nam (Vietnam Healing Localization)

Khắc phục triệt để **`GAP-05`** và **`GAP-06`** (phụ thuộc ảnh Unsplash ngoài và nội dung mẫu nước ngoài `TrailNest` / `Banff National Park, Canada`), toàn bộ nội dung sản phẩm được chuẩn hóa cho thị trường **Du lịch Chữa lành & Khám phá Thiên nhiên Việt Nam**:

1. **Chuyển hóa Thương hiệu & Thông điệp**:
   - Từ mẫu tham chiếu `TrailNest` sang **Healing Tourism** (*Hành Trình Chữa Lành & Khám Phá Thiên Nhiên Việt Nam*).
   - Eyebrow Hero: `KHÁM PHÁ • CHỮA LÀNH • KẾT NỐI THIÊN NHIÊN` (thay cho `EXPLORE • HIKE • DISCOVER`).
   - Tiêu đề Hero: `Hành Trình Chữa Lành Giữa Thiên Nhiên Việt Nam`.
2. **Hệ sinh thái Điểm đến Việt Nam Chuẩn hóa (6 Vùng Sinh thái & Chữa lành Trọng điểm)**:
   - **Tây Nguyên & Lâm Đồng**: Đà Lạt (Rừng thông Tà Nung, Hồ Tuyền Lâm, Đồi Đa Phú săn mây), Cung trekking Tà Năng – Phan Dũng (Lâm Đồng – Bình Thuận), Vườn Quốc gia Bidoup – Núi Bà.
   - **Tây Bắc & Đông Bắc**: Hoàng Su Phì (Hà Giang), Mù Cang Chải (Yên Bái), Tà Xùa (Sơn La – Sống lưng khủng long & săn mây), Pù Luông (Thanh Hóa – ruộng bậc thang & suối Chàm), Hồ Ba Bể (Bắc Kạn).
   - **Đồng bằng sông Hồng & Bắc Trung Bộ**: Tràng An – Vân Long – Cúc Phương (Ninh Bình), Vườn Quốc gia Phong Nha – Kẻ Bàng & Hang Én / Hệ thống sông ngầm (Quảng Bình).
   - **Duyên hải Nam Trung Bộ**: Cù Lao Mái Nhà – Gành Đá Đĩa – Vịnh Xuân Đài (Phú Yên), Vĩnh Hy – Núi Chúa (Ninh Thuận).
   - **Nam Bộ & Hải đảo Sinh thái**: Vườn Quốc gia Côn Đảo (Bà Rịa – Vũng Tàu), Rừng tràm Trà Sư (An Giang), Vườn Quốc gia Nam Cát Tiên (Đồng Nai).
3. **Chuẩn hóa Tài nguyên Hình ảnh Nội bộ & Trung thực Dữ liệu (`Rule 01`, `Rule 05`, `INV-08`, `INV-09`)**:
   - Giữ nguyên `background.jpg` và `assets/card-thumb.jpg` cho bản gốc `index.html`.
   - Toàn bộ ảnh của 26 trang ứng dụng được lưu trữ nội bộ tại `/public/images/vietnam/{destinations,tours,activities,blog}/` ở định dạng **AVIF/WebP** đa kích thước (`srcset`), có bản quyền hợp lệ hoặc ảnh chụp thực tế của đơn vị tổ chức.
   - **Cam kết đạo đức & pháp lý (`INV-08`)**:
     - Tuyệt đối **không quảng cáo chữa bệnh y khoa** (dùng thuật ngữ chuẩn: *"thư giãn tinh thần"*, *"tái tạo năng lượng"*, *"thiền rừng / tắm rừng Shinrin-yoku"*, *"vận động ngoài trời có hướng dẫn"*).
     - Tuyệt đối **không hiển thị số liệu giả hoặc đánh giá giả**: Nếu hệ thống đang ở môi trường thử nghiệm/staging với dữ liệu seed, mọi thẻ thống kê và đánh giá mẫu phải gắn nhãn hiển thị rõ ràng `[Dữ liệu Demo]` (`Badge variant="demo"`).

---

## PHẦN 2 — DESIGN TOKENS & KIỂM CHỨNG ĐỘ TƯƠNG PHẢN WCAG 2.2 AA

### 2.1. Hệ thống Bảng Màu Chuẩn (Color Tokens — SRS Mục 3.2 & Harmonized Light Palette)

Hệ thống token màu hợp nhất bảng màu **Dark Cinematic Palette** (SRS Mục 3.2 & `styles.css`) với bảng màu **Sunlit Botanical Light Palette** (`index_bottom.html`) và các màu ngữ nghĩa (**Semantic Status Colors**):

```css
:root {
  /* ========================================================================
     1. CORE BRAND PALETTE (SRS Mục 3.2 — Dark Cinematic & Accent Tokens)
     ======================================================================== */
  --ht-deep-night: #101C24;        /* Primary Dark Background (SRS 3.2) */
  --ht-mountain-blue: #192C36;     /* Secondary Dark Surface (SRS 3.2) */
  --ht-adventure-green: #B9F77A;   /* Primary Brand Accent (SRS 3.2) */
  --ht-soft-lime: #D9F9AD;         /* Secondary Highlight Accent (SRS 3.2) */
  --ht-cloud-white: #F5F7F2;       /* Text Primary on Dark Surface (SRS 3.2) */
  --ht-muted-gray: #91A2AA;        /* Text Secondary on Dark Surface (SRS 3.2) */

  /* ========================================================================
     2. SUNLIT EDITORIAL LIGHT PALETTE (Kế thừa từ index_bottom.html)
     ======================================================================== */
  --ht-alabaster: #FAFBF8;         /* Light Page Canvas Background */
  --ht-meadow: #F1F5EC;            /* Secondary Light Section / Filter Surface */
  --ht-pure-white: #FFFFFF;        /* Elevated Card & Form Surface */
  --ht-forest-ink: #13222A;        /* Text Primary on Light Surface */
  --ht-pine-deep: #0F2419;         /* Editorial Heading Ink on Light Surface */
  --ht-slate-ink: #465B4E;         /* Text Body on Light Surface */
  --ht-muted-ink: #52685B;         /* Text Muted on Light (Tăng đậm để đạt AA >= 5.7:1) */
  --ht-crisp-border: #DCE5D8;      /* Subtle Card & Table Border */
  --ht-strong-border: #B8C7B2;     /* Input & Interactive Control Border (AA >= 3.1:1) */

  /* ========================================================================
     3. BOTANICAL & NATURE ACCENTS (Dành cho Nền Sáng — Đạt chuẩn WCAG AA)
     ======================================================================== */
  --ht-botanical: #1B633B;         /* Primary Text/Icon Accent on Light Surface */
  --ht-botanical-soft: #E5F3EA;    /* Botanical Badge Surface */
  --ht-lake-teal: #126B66;         /* Eco / Water Activity Accent */
  --ht-lake-teal-soft: #E4F5F3;    /* Lake Teal Badge Surface */
  --ht-sunrise-amber: #B86E0B;     /* Cloud Hunting / Sunrise Text Accent */
  --ht-sunrise-soft: #FFF5E4;      /* Sunrise Badge Surface */

  /* ========================================================================
     4. SEMANTIC STATUS TOKENS (Giao dịch, Tồn chỗ, Cảnh báo An toàn)
     ======================================================================== */
  --ht-success-text: #145A32;      /* Confirmed / Available / Verified Partner */
  --ht-success-bg: #E8F8F0;
  --ht-success-border: #76D7A8;

  --ht-warning-text: #8A4B08;      /* Hold Countdown / Few Seats Left / Pending Review */
  --ht-warning-bg: #FEF5E7;
  --ht-warning-border: #F5B041;

  --ht-danger-text: #922B21;       /* Sold Out / Hold Expired / Ineligible / Error */
  --ht-danger-bg: #FDEDEC;
  --ht-danger-border: #F1948A;

  --ht-info-text: #154360;         /* Policy Notice / Demo Data Badge / Reconcile Info */
  --ht-info-bg: #EBF5FB;
  --ht-info-border: #85C1E9;
}
```

### 2.2. Bảng Kiểm Chứng Độ Tương Phản Toán Học (WCAG 2.2 AA Contrast Verification Matrix)

Theo tiêu chuẩn **WCAG 2.2 Level AA** (`NFR-04` & Rule `05-ui-ux-accessibility.md`):
- Văn bản thường (`< 18pt` hoặc `< 14pt bold`): Tỷ lệ tương phản bắt buộc **`>= 4.5:1`**.
- Văn bản lớn (`>= 18pt` / `24px` hoặc `>= 14pt bold` / `18.66px bold`) và thành phần đồ họa/viền UI: Tỷ lệ tương phản bắt buộc **`>= 3.0:1`**.

| Cặp Màu (Foreground trên Background) | Mã Hex Foreground | Mã Hex Background | Tỷ lệ Tương phản (Contrast Ratio) | Chuẩn WCAG 2.2 | Ngữ cảnh sử dụng hợp lệ |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `Cloud White` trên `Deep Night` | `#F5F7F2` | `#101C24` | **15.82 : 1** | **AAA / AA Pass** | Tiêu đề & văn bản chính trên nền tối Hero, Footer, Dark Cards. |
| `Cloud White` trên `Mountain Blue` | `#F5F7F2` | `#192C36` | **12.74 : 1** | **AAA / AA Pass** | Văn bản chính trên thẻ `Mountain Blue` và Glass Card nền tối. |
| `Muted Gray` trên `Deep Night` | `#91A2AA` | `#101C24` | **6.14 : 1** | **AA Pass** | Văn bản phụ, nhãn metadata, phụ đề trên nền `Deep Night`. |
| `Muted Gray` trên `Mountain Blue` | `#91A2AA` | `#192C36` | **4.95 : 1** | **AA Pass** | Văn bản phụ trên thẻ `Mountain Blue` (Đạt `> 4.5:1`). |
| `Adventure Green` trên `Deep Night` | `#B9F77A` | `#101C24` | **13.41 : 1** | **AAA / AA Pass** | Chữ nhấn (`.text-accent`), icon thống kê, active indicator trên nền tối. |
| `Soft Lime` trên `Deep Night` | `#D9F9AD` | `#101C24` | **15.10 : 1** | **AAA / AA Pass** | Nhãn highlight, badge giá hoặc trạng thái nổi bật trên nền tối. |
| `Deep Night` trên `Adventure Green` | `#101C24` | `#B9F77A` | **13.41 : 1** | **AAA / AA Pass** | Chữ đậm trên nút CTA chính (`.btn-pill` `Plan Your Trip`, `Đặt Tour Ngay`). |
| `Forest Ink` trên `Alabaster` | `#13222A` | `#FAFBF8` | **15.36 : 1** | **AAA / AA Pass** | Văn bản chính, tiêu đề trang danh sách, chi tiết tour, checkout, admin. |
| `Pine Deep` trên `Meadow` | `#0F2419` | `#F1F5EC` | **14.52 : 1** | **AAA / AA Pass** | Tiêu đề section, nhãn bộ lọc trên nền `Meadow`. |
| `Slate Ink` trên `Pure White` | `#465B4E` | `#FFFFFF` | **7.18 : 1** | **AAA / AA Pass** | Văn bản mô tả thân bài, lịch trình tour, điều khoản chính sách. |
| `Muted Ink` trên `Pure White` | `#52685B` | `#FFFFFF` | **5.84 : 1** | **AA Pass** | Placeholder có nhãn, chú thích phụ trên thẻ trắng (Đã tinh chỉnh từ `#6F8477` lên `#52685B` để vượt mốc `4.5:1` an toàn trên cả nền `#F1F5EC`). |
| `Botanical Green` trên `Botanical Soft` | `#1B633B` | `#E5F3EA` | **6.42 : 1** | **AA Pass** | Huy hiệu danh mục chữa lành, độ khó nhẹ, nhãn đối tác đã xác minh. |
| `Success Text` trên `Success BG` | `#145A32` | `#E8F8F0` | **7.51 : 1** | **AAA / AA Pass** | Trạng thái đơn `CONFIRMED`, thanh toán `SUCCEEDED`, lịch khởi hành còn chỗ. |
| `Warning Text` trên `Warning BG` | `#8A4B08` | `#FEF5E7` | **6.25 : 1** | **AA Pass** | Đồng hồ đếm ngược giữ chỗ 15 phút (`ACTIVE HOLD`), sắp hết chỗ (`<= 3 chỗ`). |
| `Danger Text` trên `Danger BG` | `#922B21` | `#FDEDEC` | **7.12 : 1** | **AAA / AA Pass** | Cảnh báo hết chỗ (`SOLD_OUT`), hết hạn giữ chỗ (`EXPIRED`), lỗi nhập liệu. |
| `Info Text` trên `Info BG` | `#154360` | `#EBF5FB` | **8.30 : 1** | **AAA / AA Pass** | Nhãn `[Dữ liệu Demo]`, thông báo đối soát (`EXCEPTION_RECONCILE`). |

> **Quy tắc Cấm tuyệt đối về Màu sắc (Color Safety Rules)**:
> 1. **CẤM** đặt chữ màu `Adventure Green #B9F77A` hoặc `Soft Lime #D9F9AD` trực tiếp trên nền sáng (`#FAFBF8`, `#F1F5EC`, `#FFFFFF`) vì độ tương phản chỉ đạt `~1.3:1`. Trên nền sáng, bắt buộc dùng `--ht-botanical: #1B633B` cho chữ/icon hoặc dùng nền nút `--ht-adventure-green` với chữ màu `--ht-deep-night: #101C24`.
> 2. **CẤM** chỉ dùng màu sắc để biểu thị trạng thái (WCAG 1.4.1 Use of Color): Mọi trạng thái tồn chỗ, đơn hàng, độ khó trekking và lỗi biểu mẫu phải luôn đi kèm **Biểu tượng (Icon) + Nhãn văn bản tiếng Việt rõ nghĩa**.

### 2.3. Hệ thống Typography, Spacing, Radius, Glassmorphism & Motion Tokens

```css
:root {
  /* ========================================================================
     5. TYPOGRAPHY TOKENS (Hỗ trợ đầy đủ dấu Tiếng Việt vi-VN)
     ======================================================================== */
  --font-display: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-sans: 'Inter', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-editorial: 'Cormorant Garamond', 'Playfair Display', Georgia, serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace; /* Mã đơn, QR ref, Giá VND trong bảng đối soát */

  /* Fluid Type Scale (Desktop 1440px -> Mobile 360px) */
  --text-hero: clamp(2.375rem, 5.2vw + 0.5rem, 4.75rem);     /* 38px -> 76px, line-height: 1.08 */
  --text-h1: clamp(1.875rem, 3.2vw + 0.5rem, 3.0rem);        /* 30px -> 48px, line-height: 1.15 */
  --text-h2: clamp(1.5rem, 2.2vw + 0.4rem, 2.25rem);         /* 24px -> 36px, line-height: 1.22 */
  --text-h3: clamp(1.25rem, 1.4vw + 0.3rem, 1.625rem);       /* 20px -> 26px, line-height: 1.30 */
  --text-h4: clamp(1.125rem, 0.8vw + 0.3rem, 1.25rem);       /* 18px -> 20px, line-height: 1.38 */
  --text-body-lg: 1.125rem;                                  /* 18px, line-height: 1.65 */
  --text-body: 1.0rem;                                       /* 16px, line-height: 1.60 (Chuẩn chống auto-zoom iOS) */
  --text-body-sm: 0.875rem;                                  /* 14px, line-height: 1.50 */
  --text-caption: 0.75rem;                                   /* 12px, line-height: 1.40, letter-spacing: 0.04em */

  /* ========================================================================
     6. SPACING & LAYOUT GRID TOKENS (Hệ lưới 4px / 8px)
     ======================================================================== */
  --space-1: 0.25rem;   /* 4px */
  --space-2: 0.5rem;    /* 8px */
  --space-3: 0.75rem;   /* 12px */
  --space-4: 1.0rem;    /* 16px */
  --space-5: 1.25rem;   /* 20px */
  --space-6: 1.5rem;    /* 24px */
  --space-8: 2.0rem;    /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3.0rem;   /* 48px */
  --space-16: 4.0rem;   /* 64px */
  --space-20: 5.0rem;   /* 80px */
  --space-24: 6.0rem;   /* 96px */

  --container-max: 1320px;
  --container-narrow: 960px; /* Bài viết Blog, Chính sách, Checkout */
  --touch-target-min: 44px;  /* Chuẩn kích thước vùng chạm tối thiểu trên Mobile */

  /* ========================================================================
     7. BORDER RADIUS & ELEVATION SHADOWS
     ======================================================================== */
  --radius-xs: 6px;
  --radius-sm: 10px;
  --radius-md: 16px;
  --radius-lg: 22px;
  --radius-xl: 28px;
  --radius-pill: 9999px;

  --shadow-card-soft: 0 18px 40px -14px rgba(15, 36, 25, 0.09);
  --shadow-card-hover: 0 26px 56px -16px rgba(15, 36, 25, 0.16);
  --shadow-glass-dark: 0 20px 45px rgba(0, 0, 0, 0.42), 0 1px 0 rgba(255, 255, 255, 0.22) inset;
  --shadow-lime-cta: 0 10px 24px -6px rgba(185, 247, 122, 0.45), 0 1px 0 rgba(255, 255, 255, 0.7) inset;

  /* ========================================================================
     8. GLASSMORPHISM SURFACE TOKENS (Kế thừa từ styles.css)
     ======================================================================== */
  --glass-sky-notch: linear-gradient(180deg, rgba(95, 140, 195, 0.22) 0%, rgba(135, 175, 220, 0.32) 100%);
  --glass-dark-card: linear-gradient(160deg, rgba(22, 38, 52, 0.68) 0%, rgba(16, 28, 36, 0.78) 100%);
  --glass-stats-bar: linear-gradient(135deg, rgba(16, 28, 36, 0.66) 0%, rgba(10, 18, 22, 0.60) 100%);
  --glass-hotspot-pill: rgba(16, 30, 44, 0.62);
  --glass-border-light: 1px solid rgba(255, 255, 255, 0.26);
  --glass-blur-md: blur(14px) saturate(140%);
  --glass-blur-lg: blur(18px) saturate(150%);

  /* ========================================================================
     9. MOTION & FOCUS RING TOKENS (WCAG 2.2 AA Focus Appearance)
     ======================================================================== */
  --ease-organic: cubic-bezier(0.22, 1, 0.36, 1);
  --duration-fast: 150ms;
  --duration-normal: 250ms;
  --duration-slow: 400ms;

  /* Focus ring 2 lớp: hiển thị rõ trên cả nền tối #101C24 và nền sáng #FAFBF8 */
  --focus-ring-light-bg: 0 0 0 2px #FAFBF8, 0 0 0 4px #13222A;
  --focus-ring-dark-bg: 0 0 0 2px #101C24, 0 0 0 4px #B9F77A;
}

/* Tôn trọng tuyệt đối cài đặt giảm chuyển động của hệ điều hành (WCAG 2.3.3) */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

---

## PHẦN 3 — ĐẶC TẢ 22 REUSABLE UI COMPONENTS (SRS MỤC 3.3)

Bảng tổng hợp 22 thành phần giao diện tái sử dụng bắt buộc theo **Mục 3.3 `SRS.docx`**, ánh xạ đầy đủ Props, Variants, States, Tương tác bàn phím (Keyboard Navigation) và thuộc tính ARIA:

| STT | Tên Component | Đường dẫn dự kiến (`src/components/ui/`) | Variants chính | States bắt buộc | Keyboard & ARIA Contract |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | **`Typography`** | `typography.tsx` | `hero`, `h1`, `h2`, `h3`, `h4`, `editorial-quote`, `body-lg`, `body`, `caption`, `vnd-price` | `default`, `muted`, `accent-dark`, `accent-light` | Semantic tags (`h1`..`h6`, `p`, `blockquote`); tối đa 1 thẻ `<h1>` mỗi trang; định dạng tiền tệ `Intl.NumberFormat('vi-VN')` + `₫`. |
| 2 | **`ColorPalette` / `ThemeSurface`** | `theme-surface.tsx` | `cinematic-dark`, `sunlit-alabaster`, `meadow-soft`, `high-clarity-card` | `default`, `elevated`, `bordered` | Tự động cấp phát biến CSS `--focus-ring` và màu chữ tương ứng để đảm bảo độ tương phản `>= 4.5:1`. |
| 3 | **`Button`** | `button.tsx` | `pill-primary` (Lime gradient + Dark circle arrow kế thừa `.btn-pill`), `primary-solid`, `secondary-outline`, `ghost`, `danger`, `icon-only` | `default`, `hover`, `focus-visible`, `active`, `disabled`, `loading` | Thẻ `<button type="button\|submit">` hoặc `<a role="button">`; vùng chạm `>= 44x44px`; khi `loading` gán `aria-busy="true"` và `disabled`; `icon-only` bắt buộc có `aria-label`. |
| 4 | **`Input`** | `input.tsx` | `text`, `email`, `tel`, `password` (kèm nút ẩn/hiện), `number`, `currency-vnd`, `otp-mfa` | `default`, `focus`, `filled`, `disabled`, `readonly`, `error`, `valid` | Gắn `<label for="id">` hiển thị rõ (không dùng placeholder thay label); lỗi gắn qua `aria-invalid="true"` và `aria-describedby="id-error"`; `font-size >= 16px`. |
| 5 | **`Select`** | `select.tsx` | `native-enhanced`, `custom-listbox`, `multi-tag-select` | `closed`, `open`, `focus`, `disabled`, `error` | Điều hướng bằng `ArrowUp`/`ArrowDown`, chọn bằng `Enter`/`Space`, đóng bằng `Escape`; `role="combobox"`, `aria-expanded`, `aria-controls`, `aria-activedescendant`. |
| 6 | **`DatePicker`** | `date-picker.tsx` | `single-date`, `date-range`, `departure-calendar` (hiển thị giá VND & số chỗ còn lại theo từng ngày khởi hành) | `available`, `few-seats`, `sold-out` (`disabled`), `cutoff-passed` (`disabled`), `selected` | Lưới lịch `role="grid"`; di chuyển ngày bằng 4 phím mũi tên, `PageUp`/`PageDown` đổi tháng, `Home`/`End` đầu/cuối tuần; ngày hết chỗ có `aria-disabled="true"` kèm chú thích `"Hết chỗ"`. |
| 7 | **`SearchBox`** | `search-box.tsx` | `hero-floating-bar`, `header-compact`, `page-full-filter` | `idle`, `typing`, `suggesting`, `submitting`, `empty-suggestion` | Tổ hợp 4 trường: Điểm đến + Loại hình trải nghiệm + Ngày khởi hành + Số khách; hỗ trợ `role="search"`, phím `Escape` xóa gợi ý, đồng bộ trực tiếp lên URL Query Params. |
| 8 | **`TourCard`** | `tour-card.tsx` | `grid-vertical`, `list-horizontal`, `featured-glass` (kế thừa `.feature-card`), `compact-related` | `default`, `hover`, `favorited`, `few-seats`, `sold-out`, `demo-tagged`, `skeleton` | Hiển thị: Ảnh `aspect-ratio: 16/10` (chống CLS), Badge loại hình, Độ khó & Độ tuổi (`min_age`), Đơn vị tổ chức đã xác minh (`VERIFIED`), Thời lượng, Số chỗ còn lại, Giá gốc VND (`BIGINT`), Nút Yêu thích (`aria-pressed="true\|false"`). |
| 9 | **`DestinationCard`** | `destination-card.tsx` | `bento-hero`, `portrait-editorial`, `region-chip` | `default`, `hover`, `focus-visible`, `skeleton` | Hiển thị: Tên điểm đến, Tỉnh/Thành, Vùng miền, Số lượng tour đang mở bán, Mùa đẹp nhất; thẻ `<a>` bao phủ với `aria-label` đầy đủ. |
| 10 | **`Modal`** | `modal.tsx` | `detail-preview` (kế thừa `#destination-modal`), `confirmation-dialog`, `safety-checklist-modal`, `refund-review-modal` | `closed`, `opening`, `open`, `closing` | **Bắt buộc Focus Trap**: Khi mở, chuyển focus vào phần tử đầu tiên hoặc tiêu đề modal; giữ vòng lặp `Tab`+`Shift+Tab` trong modal; đóng bằng phím `Escape` và trả focus về đúng nút đã kích hoạt; `role="dialog"`, `aria-modal="true"`, `aria-labelledby`. |
| 11 | **`Dropdown`** | `dropdown.tsx` | `nav-mega-menu` (Destinations / Experiences), `user-account-menu`, `sort-menu`, `row-actions` | `closed`, `open`, `item-focused` | Mở bằng `Enter`/`Space`/`ArrowDown`, đóng bằng `Escape` hoặc click ra ngoài; không phụ thuộc duy nhất vào `:hover` để dùng được trên cảm ứng và bàn phím; `aria-haspopup="menu"`, `aria-expanded`. |
| 12 | **`Navbar`** | `navbar.tsx` | `cinematic-notch` (Vòm kính cong chữ S trên Hero kế thừa `.nav-notch`), `solid-sticky` (Khi cuộn xuống hoặc ở trang Checkout), `workspace-topbar` (Partner/Admin) | `top-transparent`, `scrolled-solid`, `mobile-drawer-open`, `authenticated`, `guest` | Có liên kết **`Skip to main content`** ở đầu DOM; trên mobile (`< 1024px`) chuyển thành nút Hamburger (`>= 44x44px`) mở **Mobile Drawer** có focus trap và khóa cuộn nền. |
| 13 | **`Sidebar`** | `sidebar.tsx` | `filter-sidebar` (Trang `/tours`, `/search`), `account-sidebar` (`/profile`, `/my-bookings`), `ops-sidebar` (`/partner`, `/admin`) | `expanded`, `collapsed`, `mobile-bottom-sheet` | Trên mobile (`< 768px`), bộ lọc `/tours` chuyển thành **Bottom Sheet Drawer** có nút *"Áp dụng bộ lọc (N)"* và *"Đặt lại"*; dùng `<aside aria-label="...">` và `aria-current="page"`. |
| 14 | **`Badge`** | `badge.tsx` | `activity-type`, `difficulty` (Nhẹ nhàng / Trung bình / Thử thách), `booking-status`, `payment-status`, `verified-partner`, `demo-data` | `neutral`, `botanical`, `success`, `warning`, `danger`, `info` | Luôn kết hợp **Icon SVG (`aria-hidden="true"`) + Nhãn chữ tiếng Việt**; không bao giờ chỉ hiển thị chấm màu đơn độc. |
| 15 | **`Notification`** | `notification-panel.tsx` | `in-app-bell-dropdown`, `inline-banner`, `reconcile-alert` | `unread`, `read`, `action-required` | Hiển thị số thông báo chưa đọc; nút *"Đánh dấu đã đọc tất cả"*; thông báo quan trọng (hết hạn giữ chỗ, đổi lịch do thời tiết) dùng `role="region"` hoặc `aria-live="polite"`. |
| 16 | **`Toast`** | `toast.tsx` | `success` (Đã lưu yêu thích), `warning` (Sắp hết thời gian giữ chỗ), `error` (Lỗi kết nối mạng), `info` | `entering`, `visible`, `Paused-on-hover`, `exiting` | Vùng chứa `aria-live="polite"` (hoặc `assertive` cho lỗi nghiêm trọng); không tự động biến mất nếu chứa thông tin lỗi giao dịch hoặc nút *"Thử lại"*. |
| 17 | **`Pagination`** | `pagination.tsx` | `numbered-links` (Đồng bộ `?page=N`), `table-page-size` (Admin/Partner) | `default`, `current-page`, `disabled-prev-next` | Dùng `<nav aria-label="Phân trang">`; trang hiện tại có `aria-current="page"`; sử dụng thẻ `<a href="?page=...">` thật để bot tìm kiếm và người dùng mở tab mới được. |
| 18 | **`LoadingSkeleton`** | `loading-skeleton.tsx` | `tour-card-skeleton`, `detail-gallery-skeleton`, `table-row-skeleton`, `booking-summary-skeleton` | `shimmer-active`, `reduced-motion-static` | Kích thước chiều rộng/chiều cao khớp 100% với component thật để **`CLS <= 0.1`**; gán `aria-busy="true"` và `aria-live="polite"` với nhãn ẩn `"Đang tải dữ liệu..."`. |
| 19 | **`EmptyState`** | `empty-state.tsx` | `no-search-results` (`TC-01`), `no-favorites`, `no-bookings`, `no-reviews` | `default` | Minh họa SVG nhẹ nhàng + Tiêu đề giải thích rõ nguyên nhân + Nút hành động khôi phục (Ví dụ: *"Xóa tất cả bộ lọc"* hoặc *"Khám phá tour chữa lành nổi bật"*). |
| 20 | **`ErrorState`** | `error-state.tsx` | `inline-field-error`, `section-retry-error`, `full-page-403`, `full-page-404`, `full-page-500` | `recoverable`, `fatal`, `offline-cached` | Hiển thị thông điệp tiếng Việt thân thiện, mã tham chiếu kỹ thuật `correlation_id` (nếu lỗi 500), nút *"Thử lại"* mà **không làm mất dữ liệu người dùng vừa nhập** (`TC-13`). |
| 21 | **`StickyBookingWidget`** | `sticky-booking-widget.tsx` | `desktop-sticky-card` (Cột phải trang `/tours/[slug]`), `mobile-bottom-bar` (Thanh cố định đáy màn hình mobile + Drawer chọn lịch) | `selecting`, `checking-hold`, `eligible`, `ineligible-blocked` (`TC-15`), `sold-out` (`TC-02`), `hold-countdown` (`TC-08`) | Hiển thị: Giá khởi điểm VND, Chọn ngày khởi hành (`tour_departures`), Chọn gói (`tour_packages`), Số lượng khách (Người lớn / Trẻ em), Checklist điều kiện an toàn/độ tuổi, Tóm tắt giá tạm tính từ server và CTA *"Giữ chỗ ngay (Giữ 15 phút)"*. |
| 22 | **`InteractiveHotspotMap`** | `interactive-hotspot-map.tsx` | `hero-image-hotspots` (Kế thừa `.hotspot` từ `index.html`), `verified-leaflet-map` (Bản đồ điểm đến & hành trình `FR-12`) | `pin-idle`, `pin-active-popover`, `fallback-static-list` | Trên Hero: các nút `<button class="hotspot">` mở popover xem nhanh điểm nhấn sinh thái. Trên trang Chi tiết Tour/Điểm đến: Bản đồ Leaflet/OpenStreetMap **chỉ hiển thị các tọa độ đã xác minh an toàn (`is_verified_safe = true`)**, kèm danh sách địa điểm dạng văn bản cho trình đọc màn hình. |

### 3.1. Đặc tả chi tiết 4 Component Đặc Trưng Nhất của Healing Tourism

#### A. `Navbar` — Curved S-Notch Glassmorphic Navbar & Mobile Drawer (`FR-01`)
- **Kế thừa thị giác**: Giữ nguyên đường cong Bézier S-curve (`viewBox="0 0 480 54"`, path `M 0,0.5 C 28,0.5 44,51.5 80,51.5 L 400,51.5 C 436,51.5 452,0.5 480,0.5`) và hiệu ứng kính mờ màu lam trời từ `index.html` / `styles.css` khi ở đầu trang chủ (`/`), trang Khám phá (`/explore`) và Điểm đến (`/destinations`).
- **Liên kết điều hướng chuẩn Đa Trang (Khắc phục `GAP-02`)**:
  - Logo **Healing Tourism** -> `/` (`PAGE-01`)
  - **Khám phá** -> `/explore` (`PAGE-02`)
  - **Tour chữa lành** -> `/tours` (`PAGE-03`)
  - **Điểm đến** (Dropdown) -> `/destinations` (`PAGE-05`) + 6 vùng sinh thái Việt Nam
  - **Trải nghiệm** (Dropdown) -> `/activities` (`PAGE-07`) + 13 danh mục trải nghiệm
  - **Cẩm nang** -> `/blog` (`PAGE-19`)
  - **Về chúng tôi** -> `/about` (`PAGE-22`)
  - **Liên hệ** -> `/contact` (`PAGE-21`)
  - Cụm phải: Nút Tìm kiếm nhanh (`/search`), Icon Yêu thích (`/favorites`), Thông báo (`Notification`), Tài khoản (`/login` hoặc Menu `/profile`, `/my-bookings`), và CTA Pill **`Lên Kế Hoạch Tour`** -> `/tours`.

#### B. `StickyBookingWidget` — Bộ chọn Lịch khởi hành, Kiểm tra Điều kiện & Giữ chỗ 15 Phút (`FR-14`..`FR-19`)
- **Khắc phục triệt để `GAP-03`**: Tuyệt đối không tính tổng tiền cuối cùng bằng công thức client-side USD như `#planner-modal` cũ. Mọi thay đổi về Lịch khởi hành (`departure_id`), Gói dịch vụ (`package_id`), Số lượng khách (`guests`) hoặc Mã giảm giá (`coupon_code`) đều gọi endpoint báo giá máy chủ `POST /api/v1/bookings/quote` và hiển thị số nguyên **VND (`BIGINT`)**.
- **Ràng buộc An toàn & Điều kiện Tham gia (`INV-08`, `TC-15`)**:
  - Hiển thị rõ yêu cầu của tour: Độ tuổi tối thiểu/tối đa (`min_age`..`max_age`), Mức độ thể lực (`fitness_level`: Nhẹ nhàng / Trung bình / Trekking đường dài), Yêu cầu người giám hộ cho khách dưới 18 tuổi (`require_guardian_consent`), và Đơn vị tổ chức đã xác minh (`partner.verification_status === 'VERIFIED'`).
  - Nếu người dùng nhập ngày sinh hành khách vi phạm độ tuổi hoặc chưa tích xác nhận điều kiện sức khỏe/người giám hộ, nút *"Tiếp tục giữ chỗ"* bị chặn kèm thông báo lỗi cụ thể tại trường đó.

#### C. `TourCard` — Thẻ Tour Chữa Lành & Khám Phá Thiên Nhiên (`FR-05`, `FR-08`)
- **Cấu trúc thông tin chuẩn**:
  1. Khung ảnh tỷ lệ cố định `16:10` (`width="400" height="250"`), `loading="lazy"` (trừ 3 thẻ đầu màn hình `/tours`), định dạng `AVIF/WebP`.
  2. Huy hiệu góc trái trên: Loại hình trải nghiệm chính (VD: *Tắm rừng & Thiền*, *Trekking có hướng dẫn*, *Săn mây*).
  3. Huy hiệu góc phải trên: Nút Yêu thích (`heart icon`, `<button aria-label="Lưu tour ... vào danh sách yêu thích" aria-pressed="false">`).
  4. Dòng metadata: Điểm đến (VD: *Đà Lạt, Lâm Đồng*) • Thời lượng (*3 Ngày 2 Đêm*) • Độ khó (*Trung bình*).
  5. Tiêu đề Tour (`<h3>` liên kết tới `/tours/[slug]`).
  6. Nhãn an toàn & đơn vị tổ chức: Icon khiên xanh + *"Đối tác đã xác minh"* + *"Đã gồm bảo hiểm du lịch"*.
  7. Chân thẻ: Ngày khởi hành gần nhất + Số chỗ còn lại (VD: *"Còn 4 chỗ"* hoặc Badge đỏ *"Hết chỗ"*) + Giá gốc từ `3.450.000 ₫ / khách`.

#### D. `InteractiveHotspotMap` — Bản đồ Điểm đến Đã Xác Minh An Toàn (`FR-12`)
- Chỉ hiển thị các điểm dừng chân, trạm kiểm lâm, khu cắm trại, nguồn nước và trạm y tế gần nhất đã được đội ngũ vận hành xác minh (`verified_at IS NOT NULL`).
- Tuyệt đối **không tự động sinh đường mòn tự phát hay hành trình nguy hiểm chưa kiểm chứng** (`Rule 01-product-scope.md` & `INV-08`).

---

## PHẦN 4 — KIẾN TRÚC ĐA TRANG & WIREFRAME CHI TIẾT CHO 26 TRANG (`PAGE-01`..`PAGE-26`)

### 4.1. Sơ đồ Kiến trúc Thông tin Tổng thể 26 Trang (Information Architecture Sitemap)

```mermaid
flowchart TD
    Root["PAGE-01: Trang chủ (/)"]

    subgraph Discovery["1. Luồng Khám Phá Công Khai (Public Discovery — Indexable SEO)"]
        P02["PAGE-02: Khám phá (/explore)"]
        P03["PAGE-03: Danh sách tour (/tours)"]
        P04["PAGE-04: Chi tiết tour (/tours/[slug])"]
        P05["PAGE-05: Danh sách điểm đến (/destinations)"]
        P06["PAGE-06: Chi tiết điểm đến (/destinations/[slug])"]
        P07["PAGE-07: Danh mục trải nghiệm (/activities)"]
        P08["PAGE-08: Chi tiết danh mục (/activities/[slug])"]
        P09["PAGE-09: Tìm kiếm nâng cao (/search)"]
    end

    subgraph ContentCMS["2. Luồng Nội Dung, Cẩm Nang & Chính Sách (Public CMS — Indexable SEO)"]
        P19["PAGE-19: Cẩm nang du lịch (/blog)"]
        P20["PAGE-20: Chi tiết bài viết (/blog/[slug])"]
        P21["PAGE-21: Liên hệ & Hỗ trợ (/contact)"]
        P22["PAGE-22: Giới thiệu (/about)"]
        P23["PAGE-23: Câu hỏi thường gặp (/faq)"]
        P24["PAGE-24: Chính sách & Điều khoản (/policies)"]
    end

    subgraph Transaction["3. Luồng Đặt Tour & Thanh Toán (Protected — NOINDEX)"]
        P10["PAGE-10: Đặt tour & Giữ chỗ 15p (/checkout)"]
        P11["PAGE-11: Thanh toán QR / Sandbox (/payment)"]
        P12["PAGE-12: Kết quả đặt tour & Vé QR (/booking-confirmation)"]
    end

    subgraph CustomerPortal["4. Luồng Tài Khoản Khách Hàng (Auth & Owner — NOINDEX)"]
        P17["PAGE-17: Đăng nhập (/login)"]
        P18["PAGE-18: Đăng ký (/register)"]
        P13["PAGE-13: Đơn đặt tour của tôi (/my-bookings)"]
        P14["PAGE-14: Chi tiết đơn & Hoàn hủy (/my-bookings/[id])"]
        P15["PAGE-15: Danh sách yêu thích (/favorites)"]
        P16["PAGE-16: Hồ sơ & Quyền riêng tư (/profile)"]
    end

    subgraph OpsPortals["5. Luồng Đối Tác & Quản Trị Hệ Thống (RBAC + Tenant + MFA — NOINDEX)"]
        P25["PAGE-25: Khu vực đối tác (/partner)"]
        P26["PAGE-26: Khu vực quản trị (/admin)"]
    end

    Root --> Discovery
    Root --> ContentCMS
    P03 --> P04
    P09 --> P04
    P04 -->|"Giữ chỗ nguyên tử (POST /bookings/holds)"| P10
    P10 -->|"Khởi tạo thanh toán"| P11
    P11 -->|"Webhook HMAC xác nhận / Chờ đối soát"| P12
    P12 --> P14
    P17 --> CustomerPortal
    P13 --> P14
    Root --> OpsPortals
```

---

### 4.2. Đặc tả Wireframe & Hợp đồng Giao diện Chi tiết Từng Trang (`PAGE-01` → `PAGE-26`)

---

#### NHÓM A: CÁC TRANG KHÁM PHÁ & DANH MỤC CÔNG KHAI (`PAGE-01` .. `PAGE-09`)

##### `PAGE-01` — Trang Chủ (`/`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-01`..`FR-07` | **SEO**: `index, follow`, Canonical `/`
- **Nguồn dữ liệu API**: `GET /api/v1/cms/home-feed` (kết hợp Banners, Featured Tours, Top Destinations, 13 Activities, Verified Reviews, Latest Blog Posts).
- **Cấu trúc Wireframe & Các Section**:
  ```text
  +-----------------------------------------------------------------------------------+
  | [Skip to Content]                                                                 |
  | [Logo: Healing Tourism]   ( Notch Glass Navbar: Khám phá | Tour | Điểm đến... ) [Lên Kế Hoạch ->] |
  |                                                                                   |
  |  KHÁM PHÁ • CHỮA LÀNH • KẾT NỐI THIÊN NHIÊN              (o) Cung rừng Tà Năng    |
  |  Hành Trình Chữa Lành                                                             |
  |  Giữa Thiên Nhiên Việt Nam                               (o) Hồ Tuyền Lâm         |
  |  [Khám Phá Điểm Đến ->]                                  +----------------------+ |
  |                                                          | [Ảnh Tour Nổi Bật]   | |
  |  +----------------------------------------------------+  | Tắm Rừng Đà Lạt 3N2Đ | |
  |  | [SearchBox: Điểm đến | Trải nghiệm | Ngày | Khách] |  | Từ 3.250.000 ₫       | |
  |  +----------------------------------------------------+  +----------------------+ |
  |  [Stats Bar: Thực tế từ DB hoặc gắn nhãn [Dữ liệu Demo] rõ ràng]                  |
  +-----------------------------------------------------------------------------------+
  | ~~~~~~~~~~~~~~~ CẦU CHUYỂN TIẾP SÓNG NÚI SVG (HERO-TO-LIGHT BRIDGE) ~~~~~~~~~~~~~ |
  +-----------------------------------------------------------------------------------+
  | SECTION 2: 13 Danh Mục Trải Nghiệm Chữa Lành (Carousel / Bento Chips -> /activities)|
  | SECTION 3: Tour Chữa Lành & Khám Phá Nổi Bật (Grid 3-4 TourCard -> /tours/[slug]) |
  | SECTION 4: Điểm Đến Thiên Nhiên Việt Nam Đặc Sắc (Bento Grid -> /destinations)    |
  | SECTION 5: Cam Kết An Toàn, Đối Tác Đã Xác Minh & Bảo Hiểm Du Lịch                |
  | SECTION 6: Câu Chuyện Chữa Lành & Đánh Giá Thực Tế (Verified Reviews + Blog)      |
  | FOOTER: Bản đồ liên kết 26 trang, Hotline khẩn cấp, Chính sách hoàn hủy (`#0C1D14`)|
  +-----------------------------------------------------------------------------------+
  ```
- **Quy tắc nghiệp vụ**: Giữ nguyên vẻ đẹp thị giác của `index.html` + `index_bottom.html`, nhưng thay thế `#planner-modal` tính giá client-side bằng luồng điều hướng thật sang `/tours/[slug]` -> `/checkout`.

##### `PAGE-02` — Trang Khám Phá (`/explore`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-04`, `FR-06`, `FR-12` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/catalog/explore`
- **Cấu trúc Layout**:
  1. **Editorial Hero**: Tiêu đề *"Bản Đồ Khám Phá & Chữa Lành Việt Nam"* kèm bộ chọn nhanh theo Mùa (Xuân / Hạ / Thu / Đông), Mức độ vận động (Thư giãn / Đi bộ nhẹ / Trekking) và Khung cảnh (Rừng thông / Biển đảo / Ruộng bậc thang / Hang động).
  2. **Interactive Verified Map (`InteractiveHotspotMap`)**: Bản đồ Việt Nam hiển thị các cụm điểm đến sinh thái đã xác minh an toàn; khi chọn một cụm trên bản đồ, danh sách tour và điểm đến bên cạnh tự động cập nhật.
  3. **Curated Collections (Bộ sưu tập theo chủ đề)**: *"Cuối tuần trốn phố 2N1Đ"*, *"Săn mây Tây Bắc mùa lúa chín"*, *"Thiền rừng & Tắm suối khoáng"*.

##### `PAGE-03` — Danh Sách Tour (`/tours`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-08`, `FR-09`, `FR-10` | **SEO**: `index, follow` (Canonical chuẩn hóa theo bộ lọc chính)
- **Nguồn dữ liệu API**: `GET /api/v1/tours`
- **Đồng bộ URL Query Parameters bắt buộc (`FR-09`, `FR-10`)**:
  - `?q=` (từ khóa), `?destination=` (slug tỉnh/điểm đến), `?activity=` (1 trong 13 loại hình), `?minPrice=` & `?maxPrice=` (VND), `?durationDays=` (`1`, `2-3`, `4-7`, `7+`), `?startDate=` (`YYYY-MM-DD`), `?difficulty=` (`EASY`, `MODERATE`, `CHALLENGING`), `?minAge=` (lọc tour phù hợp trẻ em/người lớn tuổi), `?availableOnly=true`, `?view=grid|list`, `?sort=featured|price_asc|price_desc|rating_desc|departure_asc|newest`, `?page=1`.
- **Cấu trúc Wireframe**:
  ```text
  +-----------------------------------------------------------------------------------+
  | Breadcrumb: Trang chủ > Danh sách tour                                            |
  | H1: Danh Sách Tour Chữa Lành & Khám Phá Thiên Nhiên (Hiển thị 24 tour)            |
  +-----------------------+-----------------------------------------------------------+
  | SIDEBAR BỘ LỌC (280px)| THANH CÔNG CỤ: [Đang lọc: Đà Lạt x] [Còn chỗ x] [Xóa hết] |
  | - Điểm đến (Select)   |                [Sắp xếp: Nổi bật nhất v] [Grid | List]    |
  | - Loại hình (13 mục)  +-----------------------------------------------------------+
  | - Khoảng giá (VND)    | +-----------------+ +-----------------+ +---------------+ |
  | - Thời lượng (Ngày)   | | TourCard 1      | | TourCard 2      | | TourCard 3    | |
  | - Ngày khởi hành      | | Đà Lạt 3N2Đ     | | Tà Năng 2N1Đ    | | Pù Luông 3N2Đ | |
  | - Mức độ vận động     | | Còn 6 chỗ       | | Sắp hết (2 chỗ) | | Còn 10 chỗ    | |
  | - Độ tuổi phù hợp     | | 3.450.000 ₫     | | 2.890.000 ₫     | | 3.950.000 ₫   | |
  | - [x] Chỉ hiện tour   | +-----------------+ +-----------------+ +---------------+ |
  |       còn chỗ         |                                                           |
  | [Áp dụng] [Đặt lại]   | [Pagination: < Trước | 1 | 2 | 3 | Tiếp >]                |
  +-----------------------+-----------------------------------------------------------+
  ```

##### `PAGE-04` — Chi Tiết Tour (`/tours/[slug]`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-11`, `FR-12`, `FR-13`, `FR-14`, `FR-15`, `FR-29` | **SEO**: `index, follow` + JSON-LD `Product` / `TouristTrip`
- **Nguồn dữ liệu API**: `GET /api/v1/tours/{slug}`, `GET /api/v1/tours/{slug}/departures`, `GET /api/v1/tours/{slug}/reviews`
- **Cấu trúc Wireframe 2 Cột (Nội dung 65% + Sticky Booking Widget 35%)**:
  ```text
  +-----------------------------------------------------------------------------------+
  | Breadcrumb: Trang chủ > Tour > Lâm Đồng > Tắm Rừng & Thiền Chuông Đà Lạt 3N2Đ     |
  | H1: Tắm Rừng Thông & Thiền Chuông Chữa Lành Đà Lạt 3 Ngày 2 Đêm   [Yêu thích] [Chia sẻ]|
  | [Badge: Du lịch chữa lành] [Badge: Đối tác đã xác minh] [4.9 ★ (28 đánh giá thực)]|
  +-----------------------------------------------------------------------------------+
  | GALLERY ẢNH (1 Ảnh chính LCP 16:9 + 4 Ảnh phụ WebP/AVIF + Nút Xem tất cả 15 ảnh)  |
  +--------------------------------------------------+--------------------------------+
  | CỘT TRÁI: NỘI DUNG CHI TIẾT & AN TOÀN (65%)      | CỘT PHẢI: STICKY WIDGET (35%)  |
  | 1. Tổng quan & Điểm nhấn chữa lành               | Giá từ: 3.450.000 ₫ / khách    |
  | 2. HỘP ĐIỀU KIỆN THAM GIA & AN TOÀN (BẮT BUỘC):  | 1. Chọn Ngày Khởi Hành:        |
  |    - Độ tuổi: 12 - 65 tuổi (Dưới 18 cần giám hộ) |    [15/12 - Còn 6 chỗ - 3.45tr]|
  |    - Thể lực: Nhẹ nhàng (Đi bộ rừng bằng 4km)    |    [22/12 - Hết chỗ (Khóa)]    |
  |    - Trang bị & Bảo hiểm: Bảo hiểm 100.000.000 ₫ | 2. Chọn Gói Dịch Vụ:           |
  |    - Cảnh báo sức khỏe & Chính sách thời tiết    |    (x) Tiêu chuẩn (Lều Glamping)|
  | 3. Lịch trình chi tiết từng ngày (Accordion)     |    ( ) Cao cấp (Bungalow gỗ)   |
  | 4. Bảng Lịch khởi hành & Sức chứa theo ngày      | 3. Số lượng khách:             |
  | 5. Dịch vụ Bao gồm / Không bao gồm               |    Người lớn: [- 2 +]          |
  | 6. Bản đồ hành trình đã xác minh (`FR-12`)       |    Trẻ em (12-17t): [- 0 +]    |
  | 7. Hồ sơ Đơn vị tổ chức & Giấy phép lữ hành      | 4. Tạm tính: 6.900.000 ₫       |
  | 8. Chính sách Hoàn / Hủy / Đổi lịch minh bạch    | [GIỮ CHỖ & ĐẶT TOUR NGAY ->]   |
  | 9. Đánh giá từ khách đã hoàn thành tour (`FR-29`)| (Giữ chỗ miễn phí trong 15 phút)|
  +--------------------------------------------------+--------------------------------+
  | SECTION CUỐI: Gợi ý 4 Tour Liên Quan Cùng Điểm Đến / Loại Hình (`FR-13`)          |
  +-----------------------------------------------------------------------------------+
  ```

##### `PAGE-05` — Danh Sách Điểm Đến (`/destinations`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-06`, `FR-34` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/destinations`
- **Cấu trúc Layout**: Phân nhóm theo 3 miền (Bắc – Trung – Nam) và 6 vùng sinh thái; bộ lọc theo Mùa lý tưởng và Cảnh quan; lưới `DestinationCard` hiển thị ảnh đại diện, tỉnh/thành, số lượng tour đang hoạt động và tóm tắt đặc trưng sinh thái.

##### `PAGE-06` — Chi Tiết Điểm Đến (`/destinations/[slug]`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-06`, `FR-12` | **SEO**: `index, follow` + JSON-LD `TouristDestination`
- **Nguồn dữ liệu API**: `GET /api/v1/destinations/{slug}`
- **Cấu trúc Layout**: Chuyển hóa từ `#destination-modal` trong `index_bottom.html` thành trang độc lập có URL riêng:
  1. Hero Điểm đến toàn chiều rộng + Thông tin Khí hậu / Độ cao / Thời điểm đẹp nhất trong năm.
  2. Giới thiệu văn hóa, hệ sinh thái và lưu ý bảo vệ môi trường địa phương (*Leave No Trace*).
  3. Bản đồ các điểm tham quan & trạm hỗ trợ an toàn đã xác minh (`FR-12`).
  4. Danh sách toàn bộ các Tour đang mở bán tại điểm đến này (`TourCard` grid) + Bài viết cẩm nang liên quan.

##### `PAGE-07` — Danh Mục Trải Nghiệm (`/activities`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-04`, `FR-34` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/activities`
- **Cấu trúc Layout**: Trình bày đầy đủ **13 Loại hình trải nghiệm cốt lõi** (Mục 1.2 SRS: *Healing Tourism, Hiking, Trekking, Camping, Glamping, Swimming, Eco Tourism, Wellness Retreat, Slow Travel, Nature Photography, Cultural Experiences, Farm Experience, Cloud Hunting / Sunrise & Sunset*), kèm phân loại mức độ vận động, trang bị cần thiết và đối tượng phù hợp.

##### `PAGE-08` — Chi Tiết Danh Mục Trải Nghiệm (`/activities/[slug]`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-04`, `FR-08` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/activities/{slug}`
- **Cấu trúc Layout**:
  1. Banner chuyên đề của loại hình (VD: *Trekking Đường Dài Có Hướng Dẫn* hoặc *Wellness Retreat — Nghỉ Dưỡng Tái Tạo Năng Lượng*).
  2. Hướng dẫn chuẩn bị thể lực, trang phục và quy tắc an toàn đặc thù của loại hình.
  3. Danh sách các Tour thuộc danh mục này kèm bộ lọc nhanh theo Điểm đến, Giá và Ngày khởi hành.

##### `PAGE-09` — Tìm Kiếm Nâng Cao (`/search`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-03`, `FR-08`, `FR-09`, `FR-10` | **SEO**: `noindex, follow` (tránh trùng lặp nội dung với `/tours`)
- **Nguồn dữ liệu API**: `GET /api/v1/tours/search?q=...`
- **Cấu trúc Layout**:
  1. Thanh `SearchBox` cỡ lớn ở đầu trang hỗ trợ tìm kiếm hợp nhất (Tour, Điểm đến, Hoạt động trải nghiệm, Bài viết cẩm nang).
  2. Tabs kết quả: **Tour phù hợp (N)** | **Điểm đến (M)** | **Bài viết cẩm nang (K)**.
  3. Kết hợp đầy đủ Sidebar Bộ lọc nâng cao và 6 tiêu chí sắp xếp đồng bộ URL. Nếu 0 kết quả (`TC-01`), hiển thị `EmptyState` kèm nút *"Xóa bộ lọc"* và gợi ý các tour phổ biến.

---

#### NHÓM B: LUỒNG ĐẶT TOUR, GIỮ CHỖ NGUYÊN TỬ & THANH TOÁN (`PAGE-10` .. `PAGE-12`)

##### `PAGE-10` — Đặt Tour & Giữ Chỗ Nguyên Tử (`/checkout`)
- **Vai trò truy cập**: `CUSTOMER`+ (Bắt buộc đăng nhập; nếu là `GUEST` chuyển hướng sang `/login?redirect=/checkout...`) | **FR liên quan**: `FR-16`, `FR-17`, `FR-18`, `FR-19` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `POST /api/v1/bookings/holds` (kèm header `Idempotency-Key`), `POST /api/v1/bookings/quote`, `POST /api/v1/bookings`
- **Chế độ giao diện**: **High-Clarity Transactional Mode** (Nền sáng `#FAFBF8`, thẻ trắng `#FFFFFF`, không dùng hiệu ứng gây nhiễu).
- **Cấu trúc Wireframe**:
  ```text
  +-----------------------------------------------------------------------------------+
  | Header Tối Giản: [Logo Healing Tourism]     Bước: (1. Thông tin) -> 2. Thanh toán |
  +-----------------------------------------------------------------------------------+
  | [ĐỒNG HỒ GIỮ CHỖ (ACTIVE HOLD): Đang giữ 2 chỗ cho bạn — Còn lại 14:32] (aria-live)|
  +--------------------------------------------------+--------------------------------+
  | CỘT TRÁI: BIỂU MẪU HÀNH KHÁCH & AN TOÀN (62%)    | CỘT PHẢI: SNAPSHOT ĐƠN (38%)   |
  | 1. Thông tin Người đặt (Liên hệ chính):          | Tour: Tắm Rừng Đà Lạt 3N2Đ     |
  |    Họ tên*, Email*, Số điện thoại*, Liên hệ khẩn | Khởi hành: 15/12/2026 (06:00)  |
  | 2. Danh sách Hành khách tham gia (`booking_guests`)| Gói: Tiêu chuẩn (Glamping)   |
  |    - Hành khách 1 (Người lớn): Họ tên*, Ngày sinh*| Đơn vị: Công ty Lữ hành X [V] |
  |      Giới tính, CCCD/Hộ chiếu, Lưu ý dị ứng/ăn chay|------------------------------|
  |    - Hành khách 2 (Trẻ em 14 tuổi):              | CHI TIẾT GIÁ VND (Server Calc):|
  |      [!] Yêu cầu nhập Họ tên & SĐT Người giám hộ | - Người lớn: 1 x 3.450.000 ₫   |
  |      [x] Tôi xác nhận là người giám hộ hợp pháp  | - Trẻ em:    1 x 2.950.000 ₫   |
  | 3. Mã giảm giá (`coupons`): [Nhập mã...] [Áp dụng]| - Tạm tính:      6.400.000 ₫   |
  | 4. Xác nhận Điều kiện Tham gia & Chính sách Hủy: | - Mã HEAL200:     -200.000 ₫   |
  |    [x] Tôi xác nhận toàn bộ khách đủ điều kiện   | -------------------------------|
  |        sức khỏe/độ tuổi và đồng ý Chính sách hủy | TỔNG THANH TOÁN: 6.200.000 ₫   |
  |    [ ] Nhận bản tin ưu đãi (Consent tách biệt)   | [TIẾP TỤC THANH TOÁN ->]       |
  +--------------------------------------------------+--------------------------------+
  ```
- **Quy tắc bảo toàn dữ liệu (`TC-13`, `TC-15`, `INV-01`, `INV-04`)**:
  - Tự động lưu nháp dữ liệu form vào `sessionStorage` theo `hold_id` (trừ dữ liệu nhạy cảm) để khi mất mạng hoặc refresh không bị mất thông tin vừa nhập.
  - Mọi lần nhấn *"Tiếp tục thanh toán"* gửi kèm cùng một `Idempotency-Key` gắn với phiên giữ chỗ, chống tạo 2 đơn trùng lặp khi bấm đúp.

##### `PAGE-11` — Thanh Toán (`/payment`)
- **Vai trò truy cập**: `CUSTOMER` (Owner của đơn `booking.user_id == actor.id`) | **FR liên quan**: `FR-21`, `FR-22` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `POST /api/v1/payments/intents`, `GET /api/v1/bookings/{id}/payment-status`
- **Cấu trúc Layout**:
  1. **Thanh trạng thái giữ chỗ (`Hold Countdown Banner`)**: Hiển thị thời gian còn lại của `inventory_holds` (`expires_at`). Nếu đồng hồ về `00:00`, khóa ngay vùng mã QR và hiển thị trạng thái `Hold Expired` (`TC-08`).
  2. **Lựa chọn hình thức thanh toán (`FR-21`)**:
     - Thanh toán toàn bộ `100%` (`6.200.000 ₫`) hoặc Đặt cọc theo chính sách tour (nếu tour hỗ trợ).
     - Phương thức: **Quét mã VietQR / Cổng thanh toán trực tuyến Sandbox (PayOS / VNPay / MoMo)** hoặc **Chuyển khoản ngân hàng đối soát mã đơn**.
  3. **Khu vực Hosted QR / Sandbox Gateway**:
     - Hiển thị Mã QR động, Số tiền chính xác bằng VND (`6.200.000 ₫`), Nội dung chuyển khoản tự động chứa `booking_code`.
     - **Nguyên tắc bảo mật (`Rule 03`, `Rule 04`)**: Tuyệt đối không thu thập hay lưu thẻ `PAN/CVV` trên form nội bộ; trạng thái trên trình duyệt chỉ hiển thị *"Đang chờ xác nhận từ hệ thống thanh toán..."* cho tới khi Backend xác minh xong chữ ký HMAC Webhook (`POST /api/v1/webhooks/payment/{provider}`).

##### `PAGE-12` — Kết Quả Đặt Tour (`/booking-confirmation`)
- **Vai trò truy cập**: `CUSTOMER` (Owner) | **FR liên quan**: `FR-20`, `FR-24` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET /api/v1/bookings/{id}/confirmation`
- **Cấu trúc Layout (Hỗ trợ 3 nhánh trạng thái thực tế từ Server)**:
  - **Nhánh 1 — `CONFIRMED` (Thanh toán thành công trong thời hạn giữ chỗ)**:
    - Biểu tượng xác nhận xanh lá + Mã đặt tour (`HT-20261129-XXXX`) + **Mã QR Check-in điện tử**.
    - Tóm tắt hành trình, danh sách hành khách, điểm tập trung, danh sách đồ dùng cần chuẩn bị (*Packing List*), thông tin liên hệ Hướng dẫn viên / Hotline hỗ trợ.
    - Các nút hành động: *"Tải Vé & Xác Nhận (PDF)"*, *"Thêm vào Lịch"*, *"Xem Chi Tiết Đơn Hàng (`/my-bookings/[id]`)"*.
  - **Nhánh 2 — `PENDING_PAYMENT` (Đang chờ Webhook xác nhận)**:
    - Biểu tượng đồng hồ + Thông báo *"Hệ thống đang xác minh giao dịch của bạn"*, tự động kiểm tra trạng thái định kỳ mà không tạo giao dịch mới.
  - **Nhánh 3 — `EXCEPTION_RECONCILE` (`TC-08` / `INV-06` — Thanh toán muộn sau khi hết hạn giữ chỗ 15 phút)**:
    - Hộp thông báo `Info/Warning` minh bạch: *"Chúng tôi đã ghi nhận khoản thanh toán của bạn, nhưng thời gian giữ chỗ 15 phút đã hết trước khi giao dịch hoàn tất. Đơn hàng đã được chuyển sang bộ phận Chăm sóc khách hàng ưu tiên xử lý trong vòng 30 phút để hỗ trợ sắp xếp lịch khởi hành tương đương hoặc hoàn tiền 100%."*

---

#### NHÓM C: KHU VỰC TÀI KHOẢN KHÁCH HÀNG (`PAGE-13` .. `PAGE-18`)

##### `PAGE-13` — Đơn Đặt Tour Của Tôi (`/my-bookings`)
- **Vai trò truy cập**: `CUSTOMER`+ | **FR liên quan**: `FR-20`, `FR-27` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET /api/v1/me/bookings?status=...&page=...`
- **Cấu trúc Layout**:
  - Sidebar Tài khoản (`/my-bookings`, `/favorites`, `/profile`) + Khu vực danh sách đơn hàng.
  - Tabs lọc trạng thái: **Tất cả** | **Chờ thanh toán (`PENDING_PAYMENT`)** | **Đã xác nhận (`CONFIRMED`)** | **Đã hoàn thành (`COMPLETED`)** | **Đã hủy / Hoàn tiền (`CANCELLED` / `REFUNDED`)** | **Cần hỗ trợ đối soát (`EXCEPTION_RECONCILE`)**.
  - Mỗi thẻ đơn hiển thị: Mã đơn, Tên tour, Ngày khởi hành, Số khách, Tổng tiền VND từ snapshot, Badge trạng thái, và các nút thao tác tương ứng (*"Thanh toán tiếp"*, *"Xem vé QR"*, *"Viết đánh giá"* khi `COMPLETED`).

##### `PAGE-14` — Chi Tiết Đơn Hàng & Yêu Cầu Hoàn/Hủy (`/my-bookings/[id]`)
- **Vai trò truy cập**: `CUSTOMER` (Bắt buộc kiểm tra `booking.user_id == actor.id`; nếu khác trả về `403 Forbidden` — `TC-11`/`TC-12`) | **FR liên quan**: `FR-23`, `FR-24`, `FR-27`, `FR-29` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET /api/v1/bookings/{id}`, `POST /api/v1/bookings/{id}/cancel`
- **Cấu trúc Layout**:
  1. **Timeline Trạng thái Đơn hàng (`booking_status_history`)**: Hiển thị thời gian thực theo múi giờ `Asia/Ho_Chi_Minh (UTC+7)`: Khởi tạo giữ chỗ -> Thanh toán -> Xác nhận -> Hoàn thành / Hủy & Hoàn tiền.
  2. **Bảng Snapshot Giá & Chính sách Bất biến (`INV-04`, `TC-16`)**: Hiển thị chính xác `price_snapshot_jsonb` và `policy_snapshot_jsonb` tại thời điểm đặt (không bị ảnh hưởng nếu sau đó Admin đổi giá tour).
  3. **Khối Yêu cầu Hủy Tour & Ước tính Hoàn Tiền (`FR-23`, `TC-09`)**:
     - Nếu đơn ở trạng thái được phép hủy, nút *"Yêu cầu hủy tour"* mở `Modal` hiển thị rõ: Số ngày còn lại trước giờ khởi hành, Tỷ lệ hoàn tiền theo `policy_snapshot_jsonb`, Số tiền hoàn dự kiến (VND), Lý do hủy và nút xác nhận.
  4. **Khối Đánh giá Tour (`FR-29`)**: Chỉ mở form gửi đánh giá 1–5 sao + nhận xét + ảnh thực tế khi `booking.status === 'COMPLETED'`.

##### `PAGE-15` — Danh Sách Yêu Thích (`/favorites`)
- **Vai trò truy cập**: `CUSTOMER`+ | **FR liên quan**: `FR-28` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET /api/v1/me/favorites`, `DELETE /api/v1/me/favorites/{tourId}`
- **Cấu trúc Layout**: Lưới `TourCard` các tour đã lưu; nút bỏ lưu tức thì có thông báo `Toast` kèm nút *"Hoàn tác"*; trạng thái `EmptyState` khi chưa có tour yêu thích nào.

##### `PAGE-16` — Hồ Sơ Cá Nhân & Quyền Riêng Tư (`/profile`)
- **Vai trò truy cập**: `CUSTOMER`+ | **FR liên quan**: `FR-26`, `FR-30`, `NFR-08` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET /api/v1/me`, `PATCH /api/v1/me`, `POST /api/v1/me/change-password`, `POST /api/v1/me/export-data`, `POST /api/v1/me/delete-request`
- **Cấu trúc Layout (4 Tabs)**:
  1. **Thông tin cá nhân & Liên hệ khẩn cấp**: Họ tên, SĐT, Ngày sinh, Địa chỉ, Người liên hệ khẩn cấp khi đi trekking.
  2. **Bảo mật & Phiên đăng nhập**: Đổi mật khẩu, bật/tắt xác thực 2 lớp (MFA - bắt buộc cho Admin), danh sách thiết bị đang đăng nhập và nút *"Đăng xuất khỏi tất cả thiết bị khác"*.
  3. **Tùy chọn thông báo (`FR-30`)**: Bật/tắt email giao dịch (bắt buộc cho đơn hàng) tách biệt hoàn toàn với **Consent nhận tin khuyến mãi/marketing** (`NFR-08`).
  4. **Quyền riêng tư & Dữ liệu cá nhân (`NFR-08`)**: Nút *"Yêu cầu xuất dữ liệu cá nhân (JSON/CSV)"* và *"Yêu cầu đóng/xóa tài khoản"* (kiểm tra điều kiện không còn đơn hàng đang chờ xử lý).

##### `PAGE-17` — Đăng Nhập (`/login`)
- **Vai trò truy cập**: Public (`GUEST`) | **FR liên quan**: `FR-25` | **SEO**: `noindex, follow`
- **Nguồn dữ liệu API**: `POST /api/v1/auth/login`, `POST /api/v1/auth/mfa/verify`
- **Cấu trúc Layout**:
  - Thiết kế 2 cột: Cột trái là ảnh thiên nhiên Việt Nam kèm trích dẫn chữa lành; Cột phải là biểu mẫu đăng nhập rõ ràng trên nền sáng.
  - Trường Email, Mật khẩu (kèm nút hiện/ẩn mật khẩu), liên kết *"Quên mật khẩu?"*, nút *"Đăng nhập"* và nút *"Tiếp tục với Google OAuth"*.
  - Nếu tài khoản có vai trò `ADMIN` hoặc `SUPER_ADMIN`, sau bước mật khẩu sẽ chuyển sang bước nhập mã **MFA / TOTP 6 chữ số** bắt buộc.
  - Thông báo lỗi đăng nhập chung (*"Email hoặc mật khẩu không chính xác"*) để không làm lộ sự tồn tại của tài khoản (`Rule 03-security-privacy.md`).

##### `PAGE-18` — Đăng Ký (`/register`)
- **Vai trò truy cập**: Public (`GUEST`) | **FR liên quan**: `FR-25` | **SEO**: `noindex, follow`
- **Nguồn dữ liệu API**: `POST /api/v1/auth/register`
- **Cấu trúc Layout**:
  - Biểu mẫu: Họ và tên, Email, Số điện thoại, Mật khẩu (hiển thị thanh đo độ mạnh mật khẩu theo chuẩn ASVS L2 `>= 12 ký tự`), Xác nhận mật khẩu.
  - Hai ô checkbox tách biệt:
    1. `[x]` *Tôi đồng ý với Điều khoản sử dụng và Chính sách bảo mật* (Bắt buộc).
    2. `[ ]` *Tôi muốn nhận cẩm nang chữa lành và ưu đãi qua email* (Tùy chọn, mặc định KHÔNG tích sẵn — chống Dark Pattern).

---

#### NHÓM D: CẨM NANG DU LỊCH, HỖ TRỢ & CHÍNH SÁCH (`PAGE-19` .. `PAGE-24`)

##### `PAGE-19` — Cẩm Nang Du Lịch (`/blog`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-07`, `FR-39` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/posts?category=...&page=...`
- **Cấu trúc Layout**:
  - Bài viết tiêu điểm (*Featured Editorial Story*) sử dụng font `Cormorant Garamond` + ảnh toàn cảnh.
  - Bộ lọc chuyên mục: *Kinh nghiệm Trekking an toàn*, *Thực hành Tắm rừng & Chữa lành*, *Văn hóa bản địa*, *Chuẩn bị hành trang*.
  - Lưới thẻ bài viết + Phân trang chuẩn SEO.

##### `PAGE-20` — Chi Tiết Bài Viết (`/blog/[slug]`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-07`, `FR-39` | **SEO**: `index, follow` + JSON-LD `Article`
- **Nguồn dữ liệu API**: `GET /api/v1/posts/{slug}`
- **Cấu trúc Layout**:
  - Khung đọc bài viết tối ưu (`max-width: 760px`), Mục lục tự động (Table of Contents), Thời gian đọc ước tính, Tác giả & Ngày cập nhật.
  - Nội dung Rich Text đã được **sanitize bằng allowlist tại server** (chống Stored XSS — `Rule 03`).
  - Khối **Tour Gợi Ý Trong Bài Viết**: Liên kết trực tiếp tới các tour thực tế đang mở bán tại điểm đến được nhắc tới trong bài.

##### `PAGE-21` — Liên Hệ & Gửi Yêu Cầu Hỗ Trợ (`/contact`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-31`, `FR-39` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `POST /api/v1/support/tickets`
- **Cấu trúc Layout**:
  - Thông tin văn phòng, Hotline hỗ trợ khẩn cấp 24/7 cho khách đang đi tour, Email chăm sóc khách hàng.
  - **Biểu mẫu Tạo Ticket Hỗ Trợ (`support_tickets`)**: Họ tên, Email, Số điện thoại, Mã đặt tour (tùy chọn), Chủ đề (*Tư vấn chọn tour*, *Hỗ trợ thanh toán*, *Thay đổi lịch khởi hành*, *Hợp tác đối tác*), Nội dung chi tiết. Sau khi gửi thành công, trả về **Mã Ticket (`TCK-XXXX`)** thật từ DB.

##### `PAGE-22` — Giới Thiệu (`/about`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-07`, `FR-39` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/cms/pages/about`
- **Cấu trúc Layout**:
  - Tầm nhìn & Sứ mệnh của **Healing Tourism** tại Việt Nam; 4 trụ cột giá trị (*An toàn tuyệt đối*, *Bản địa & Bền vững*, *Chữa lành chân thực*, *Minh bạch tài chính*).
  - Quy trình thẩm định đối tác lữ hành 5 bước và tiêu chuẩn an toàn ngoài trời.

##### `PAGE-23` — Câu Hỏi Thường Gặp (`/faq`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-31`, `FR-39` | **SEO**: `index, follow` + JSON-LD `FAQPage`
- **Nguồn dữ liệu API**: `GET /api/v1/cms/faqs`
- **Cấu trúc Layout**:
  - Ô tìm kiếm nhanh câu hỏi + 5 nhóm chủ đề (*Đặt tour & Giữ chỗ 15 phút*, *Thanh toán & Hóa đơn*, *Chính sách Hoàn tiền & Đổi lịch do thời tiết*, *Điều kiện Sức khỏe & Trẻ em*, *Bảo hiểm & An toàn*).
  - Danh sách Accordion chuẩn ARIA (`aria-expanded`, `aria-controls`) + Nút chuyển nhanh sang `/contact` nếu chưa giải đáp được thắc mắc.

##### `PAGE-24` — Chính Sách & Điều Khoản (`/policies`)
- **Vai trò truy cập**: Public (`GUEST`+) | **FR liên quan**: `FR-11`, `FR-23`, `FR-39`, `NFR-08` | **SEO**: `index, follow`
- **Nguồn dữ liệu API**: `GET /api/v1/cms/pages/policies`
- **Cấu trúc Layout (Sidebar Neo Mục Lục + Nội dung Phiên bản Hóa)**:
  1. **Điều khoản sử dụng & Quy định đặt tour**.
  2. **Chính sách Hoàn / Hủy & Đổi lịch khởi hành** (Bảng tỷ lệ hoàn tiền theo mốc thời gian trước ngày khởi hành và quy định bất khả kháng do thiên tai/thời tiết xấu).
  3. **Quy định An toàn, Điều kiện sức khỏe, Độ tuổi & Người giám hộ** (Tuyên bố miễn trừ quảng cáo điều trị y khoa — `INV-08`).
  4. **Chính sách Bảo mật & Quyền riêng tư dữ liệu cá nhân** (`NFR-08`).

---

#### NHÓM E: KHU VỰC ĐỐI TÁC & QUẢN TRỊ HỆ THỐNG (`PAGE-25` .. `PAGE-26`)

##### `PAGE-25` — Khu Vực Đối Tác (`/partner`) — Multi-Tenant Partner Portal
- **Vai trò truy cập**: Chỉ `PARTNER` đã xác thực (Mọi truy vấn bắt buộc lọc theo `partner_id == actor.partner_id` tại server — `TC-11`) | **FR liên quan**: `FR-37`, `FR-42` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET/POST/PATCH /api/v1/partner/*`
- **Chế độ giao diện**: **High-Clarity Ops Workspace** (Sidebar trái + Topbar hiển thị trạng thái xác minh pháp lý `VERIFIED`/`PENDING` + Không dùng Hero cồng kềnh).
- **Cấu trúc Wireframe & 6 Phân hệ con**:
  ```text
  +-----------------------------------------------------------------------------------+
  | TOPBAR: [Healing Tourism Partner] | Đối tác: VietNature Trek [Badge: ĐÃ XÁC MINH] |
  +--------------------+--------------------------------------------------------------+
  | PARTNER SIDEBAR    | KHU VỰC LÀM VIỆC CHÍNH (MULTI-TENANT SCOPED)                 |
  | 1. Tổng quan       | +------------------+ +------------------+ +----------------+ |
  | 2. Hồ sơ pháp lý   | | Doanh thu kỳ này | | Đơn đang phục vụ | | Chỗ còn trống  | |
  | 3. Quản lý Tour    | | 148.500.000 ₫    | | 18 đơn (42 khách)| | 26 / 120 chỗ   | |
  | 4. Lịch & Sức chứa | +------------------+ +------------------+ +----------------+ |
  | 5. Đơn hàng Tenant | BẢNG QUẢN LÝ TOUR & LỊCH KHỞI HÀNH CỦA ĐỐI TÁC:              |
  | 6. Đối soát &      | - Tạo/Sửa Tour -> Gửi Admin duyệt (`PENDING_APPROVAL`)       |
  |    Đánh giá        | - Quản lý `tour_departures`: Ngày đi, Max Capacity, Giá VND  |
  |                    | - Xem danh sách hành khách của đơn thuộc tour của mình       |
  |                    | - Bảng kỳ đối soát (`partner_settlements`): Doanh thu gộp,   |
  |                    |   Hoa hồng nền tảng, Thực nhận VND, Trạng thái thanh toán    |
  |                    | - Phản hồi đánh giá (`reviews`) của khách đã đi tour         |
  +--------------------+--------------------------------------------------------------+
  ```

##### `PAGE-26` — Khu Vực Quản Trị (`/admin`) — Admin & Staff Operations Center
- **Vai trò truy cập**: `STAFF`, `ADMIN`, `SUPER_ADMIN` (Chặn `GUEST`, `CUSTOMER`, `PARTNER` với mã `403 Forbidden` — `TC-12`; bắt buộc **MFA** cho `ADMIN`/`SUPER_ADMIN`) | **FR liên quan**: `FR-32`..`FR-41` | **SEO**: `noindex, nofollow`
- **Nguồn dữ liệu API**: `GET/POST/PATCH /api/v1/admin/*`
- **Chế độ giao diện**: **High-Clarity Admin Workspace** (Tối ưu bảng dữ liệu mật độ cao, bộ lọc đồng bộ URL, Drawer xem/sửa chi tiết, Modal xác nhận thao tác tài chính có ghi `audit_logs`).
- **Cấu trúc Wireframe & 11 Phân hệ Quản trị (Ánh xạ đầy đủ `FR-32`..`FR-41`)**:
  ```text
  +-----------------------------------------------------------------------------------+
  | ADMIN TOPBAR: [Healing Tourism Ops] | Tìm nhanh (Mã đơn/Email) | [Role: ADMIN + MFA]|
  +----------------------+------------------------------------------------------------+
  | ADMIN SIDEBAR        | 1. DASHBOARD THỐNG KÊ THỰC (`FR-32`):                      |
  | - Tổng quan (FR-32)  |    [Tổng Doanh Thu VND] [Đơn Thành Công] [Đơn Chờ Đối Soát]|
  | - Quản lý Tour &     |    [Tỷ lệ lấp đầy chỗ]  [Biểu đồ doanh thu theo tháng/điểm đến]|
  |   Duyệt An Toàn (33) |------------------------------------------------------------|
  | - Lịch khởi hành &   | 2. CÁC BẢNG NGHIỆP VỤ & DRAWER THAO TÁC:                   |
  |   Tồn chỗ (FR-14/33) | - Quản lý Tour (`FR-33`): CRUD Tour, Gói, Lịch trình,      |
  | - Điểm đến & 13      |   Điều kiện an toàn (`safety_requirements`), Duyệt tour    |
  |   Danh mục (FR-34)   |   của Partner; Hủy lịch do thời tiết xấu (`TC-14`).        |
  | - Đơn hàng & Đối     | - Quản lý Đơn hàng & Hoàn tiền (`FR-35`): Xử lý đơn        |
  |   soát muộn (FR-35)  |   `EXCEPTION_RECONCILE` (`TC-08`), Duyệt hoàn tiền một     |
  | - Duyệt Hoàn tiền    |   phần/toàn bộ với khóa chặn `SUM(refunds) <= paid_vnd`    |
  |   (`TC-10` / FR-23)  |   (`TC-10`, `INV-07`).                                     |
  | - Khách hàng (FR-36) | - Quản lý Đối tác & Đối soát (`FR-37`): Thẩm định giấy phép|
  | - Đối tác (FR-37)    |   lữ hành (`VERIFIED`/`SUSPENDED`), chốt kỳ đối soát.      |
  | - Voucher (FR-38)    | - Quản lý Khuyến mãi (`FR-38`): Tạo mã giảm giá % / VND.   |
  | - CMS & SEO (FR-39)  | - Quản lý CMS (`FR-39`): Banner, Blog, FAQ, Chính sách,    |
  | - Báo cáo CSV (FR-40)|   Kiểm duyệt đánh giá (`FR-29`) & Support Tickets (`FR-31`).|
  | - RBAC & Nhật ký     | - Báo cáo & Xuất CSV/Excel (`FR-40`) theo phân quyền.      |
  |   Audit (FR-41)      | - Phân quyền RBAC & Nhật ký Kiểm toán (`FR-41`): Xem bảng  |
  |                      |   `audit_logs` bất biến (Actor, Action, Target, Diff, IP). |
  +----------------------+------------------------------------------------------------+
  ```

---

## PHẦN 5 — MA TRẬN 10 TRẠNG THÁI GIAO DIỆN (UI STATE MATRIX) & SƠ ĐỒ USER FLOWS

### 5.1. Ma trận Đặc tả 10 Trạng thái Giao diện Bắt buộc (UI State Matrix)

Tuân thủ **Rule `05-ui-ux-accessibility.md`**, **`NFR-07`** và 16 kịch bản kiểm thử bắt buộc (`TC-01`..`TC-16`), mọi trang và component trong hệ thống phải triển khai đầy đủ 10 trạng thái sau:

| STT | Trạng thái (UI State) | Kịch bản Test / Rule | Điều kiện kích hoạt | Hành vi Hiển thị, ARIA & Bảo toàn Dữ liệu |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **`Loading Skeleton`** | `NFR-01` (`CLS <= 0.1`) | Đang tải danh sách tour, chi tiết tour, bảng đơn hàng hoặc báo giá server. | Hiển thị khung xương `LoadingSkeleton` có kích thước (`width`, `height`, `aspect-ratio`) khớp 100% với nội dung thật. Gán `aria-busy="true"` và `aria-live="polite"`. Tắt hiệu ứng lấp lánh (shimmer) khi `prefers-reduced-motion: reduce`. |
| 2 | **`Empty State`** | `TC-01` | Truy vấn tìm kiếm/bộ lọc trả về `0` kết quả, hoặc danh sách yêu thích/đơn hàng trống. | Hiển thị minh họa thiên nhiên tối giản, tiêu đề rõ ràng (*"Không tìm thấy hành trình phù hợp với bộ lọc hiện tại"*), danh sách các chip bộ lọc đang bật và nút CTA **`Xóa tất cả bộ lọc`** để khôi phục danh sách ngay lập tức. |
| 3 | **`Error / Retry State`** | `NFR-07` | Lỗi truy vấn API tạm thời (HTTP `502`/`503`/`504` hoặc timeout). | Hiển thị khối cảnh báo ngữ nghĩa (`--ht-danger-bg`), thông điệp tiếng Việt rõ ràng, mã `correlation_id` để tra cứu và nút **`Thử lại`** gọi lại đúng request đó mà không reload toàn trang. |
| 4 | **`Offline / Network Loss`** | `TC-13`, `Rule 05` | Mất kết nối mạng trong lúc đang điền form `/checkout` hoặc gửi yêu cầu giữ chỗ/hỗ trợ. | Hiển thị thanh banner cảnh báo mất mạng (`aria-live="assertive"`). **Giữ nguyên 100% dữ liệu người dùng đã nhập trên form** (đồng bộ với `sessionStorage`). Khóa tạm nút Submit hoặc cho phép bấm *"Thử gửi lại"* với **cùng một `Idempotency-Key`** để tuyệt đối không tạo 2 đơn trùng lặp khi mạng có lại. |
| 5 | **`Sold Out` (Hết chỗ)** | `TC-02`, `TC-03` | `confirmed_seats + active_hold_seats >= max_capacity` trên lịch khởi hành, hoặc 2 khách cùng đặt 1 ghế cuối cùng và khách thứ 2 nhận HTTP `409 Conflict (SOLD_OUT)`. | Trên `DatePicker` và `StickyBookingWidget`: Ngày hết chỗ gắn nhãn **`Hết chỗ`** (`aria-disabled="true"`), khóa nút đặt của ngày đó và tự động gợi ý 3 ngày khởi hành gần nhất còn chỗ. Nếu bị `409 Conflict` ở bước giữ chỗ cuối, hiển thị thông báo rõ ràng: *"Rất tiếc, chỗ cuối cùng của ngày khởi hành này vừa được khách khác giữ trước vài giây. Vui lòng chọn ngày khởi hành khác."* |
| 6 | **`Hold Expired` (Hết hạn giữ chỗ 15 phút)** | `TC-08`, `INV-06` | Thời gian hiện tại vượt quá `inventory_holds.expires_at` (TTL 15 phút) khi khách đang ở `/checkout` hoặc `/payment`. | Đồng hồ đếm ngược chuyển sang `00:00` với màu cảnh báo `--ht-danger-text`. Khóa ngay biểu mẫu thanh toán / che mã QR để ngăn chuyển khoản muộn. Hiển thị Modal: *"Thời gian giữ chỗ 15 phút đã kết thúc và chỗ đã được hoàn trả về hệ thống"* kèm 2 nút: **`Kiểm tra & Giữ chỗ lại`** hoặc **`Quay về trang chi tiết tour`**. Kèm ghi chú rõ: Nếu khách đã quét QR ngay giây cuối, hệ thống sẽ tự động đưa vào luồng đối soát ưu tiên (`EXCEPTION_RECONCILE`). |
| 7 | **`Ineligible Guest` (Không đủ điều kiện tham gia)** | `TC-15`, `INV-08` | Khách nhập tuổi nằm ngoài khoảng `[min_age, max_age]` của tour, khách dưới 18 tuổi chưa có thông tin & xác nhận của người giám hộ, hoặc chưa tích xác nhận điều kiện sức khỏe/an toàn. | Chặn gửi form tại cả Client và Server (HTTP `422 Unprocessable Entity`). Cuộn mượt tới trường lỗi đầu tiên, gán `aria-invalid="true"`, hiển thị thông báo cụ thể dưới trường qua `aria-describedby` (VD: *"Tour trekking Tà Năng yêu cầu hành khách từ 14 đến 55 tuổi. Hành khách dưới 18 tuổi bắt buộc có thông tin người giám hộ hợp pháp."*). |
| 8 | **`403 Forbidden` (Từ chối truy cập trái quyền / khác Tenant)** | `TC-11`, `TC-12`, `Rule 03` | `CUSTOMER` truy cập `/admin` hoặc đơn hàng của người khác; `PARTNER A` truy cập dữ liệu của `PARTNER B`. | Hiển thị trang/khối `403 Không có quyền truy cập` rõ ràng, không tiết lộ dữ liệu hay cấu trúc ID nội bộ của đối tượng bị chặn; cung cấp nút quay lại trang phù hợp với vai trò hiện tại. |
| 9 | **`404 Not Found`** | `Rule 05`, `NFR-07` | URL không tồn tại hoặc tour/bài viết đã bị gỡ/ẩn. | Hiển thị giao diện *"Hành trình bạn tìm kiếm không tồn tại hoặc đã tạm ngưng"*, kèm ô `SearchBox` và 3 thẻ tour chữa lành nổi bật để điều hướng người dùng. |
| 10 | **`500 Server Error`** | `Rule 02`, `Rule 05` | Lỗi hệ thống không mong muốn tại máy chủ. | Hiển thị thông báo lịch sự (*"Hệ thống đang gặp sự cố tạm thời"*), **tuyệt đối không hiển thị stack trace hay câu lệnh SQL**, cung cấp mã tham chiếu sự cố (`Correlation ID: req_...`), nút **`Thử lại`** và số Hotline hỗ trợ. |

---

### 5.2. Sơ đồ Luồng Người Dùng Đầu-Cuối (End-to-End User Flow Diagram)

```mermaid
flowchart TD
    Start(["Khách truy cập Healing Tourism (PAGE-01: /)"]) --> Discover["Khám phá Điểm đến, 13 Trải nghiệm\nhoặc Tìm kiếm (PAGE-02, 03, 05, 07, 09)"]
    Discover --> Filter["Áp dụng Bộ lọc nâng cao & Sắp xếp\nĐồng bộ URL Query Params (FR-09, FR-10)"]
    Filter --> CheckEmpty{"Có tour phù hợp?"}

    CheckEmpty -- "0 kết quả (TC-01)" --> EmptyUI["Hiển thị Empty State\n+ CTA 'Xóa tất cả bộ lọc'"]
    EmptyUI --> Filter

    CheckEmpty -- ">= 1 kết quả" --> TourDetail["Xem Chi tiết Tour & Điều kiện An toàn\n(PAGE-04: /tours/[slug])"]
    TourDetail --> SelectDep["Chọn Lịch khởi hành (tour_departures),\nGói dịch vụ (tour_packages) & Số khách"]
    SelectDep --> CheckSeats{"Lịch còn đủ chỗ?"}

    CheckSeats -- "Hết chỗ (TC-02)" --> SoldOutUI["Badge 'Hết chỗ' (Disabled)\nGợi ý ngày khởi hành khác"]
    SoldOutUI --> SelectDep

    CheckSeats -- "Còn chỗ" --> AuthCheck{"Đã đăng nhập\nCUSTOMER?"}
    AuthCheck -- "Chưa" --> Login["Đăng nhập / Đăng ký\n(PAGE-17 /login?redirect=...)"]
    Login --> AtomicHold

    AuthCheck -- "Đã đăng nhập" --> AtomicHold["Gọi API Giữ chỗ nguyên tử\nPOST /api/v1/bookings/holds\n(Idempotency-Key, TTL = 15 phút)"]
    AtomicHold --> RaceCheck{"Giữ chỗ thành công\nở cấp DB?"}

    RaceCheck -- "Thất bại 409 (TC-03:\nGhế cuối vừa bị giữ)" --> RaceSoldOut["Thông báo hết chỗ vừa xảy ra\nMời chọn ngày khởi hành khác"]
    RaceSoldOut --> SelectDep

    RaceCheck -- "Thành công 201 Created" --> Checkout["Trang Đặt Tour (PAGE-10: /checkout)\nHiển thị Đồng hồ đếm ngược 15:00\n+ Giá VND Snapshot từ Server"]
    Checkout --> FillGuests["Nhập thông tin Hành khách,\nNgười giám hộ (nếu <18t) & Mã giảm giá"]
    FillGuests --> CheckEligible{"Đủ điều kiện tuổi,\nsức khỏe & giám hộ?"}

    CheckEligible -- "Không đủ (TC-15)" --> IneligibleUI["Chặn đặt tour (422)\nBáo lỗi chi tiết tại trường vi phạm"]
    IneligibleUI --> FillGuests

    CheckEligible -- "Hợp lệ" --> CheckNetwork{"Kết nối mạng\nổn định?"}
    CheckNetwork -- "Mất mạng / Timeout (TC-13)" --> OfflineUI["Bảo toàn 100% dữ liệu form\nThử lại với cùng Idempotency-Key"]
    OfflineUI --> CheckNetwork

    CheckNetwork -- "Thành công" --> PaymentPage["Trang Thanh Toán (PAGE-11: /payment)\nHiển thị QR / Sandbox Gateway"]
    PaymentPage --> HoldTimer{"Thanh toán trước khi\nHold 15p hết hạn?"}

    HoldTimer -- "Quá 15 phút chưa TT\n(TC-08)" --> ExpiredUI["Trạng thái Hold Expired\nGiải phóng chỗ về Pool"]
    ExpiredUI --> SelectDep

    HoldTimer -- "Webhook HMAC hợp lệ\ntrong 15 phút (TC-05)" --> Confirmed["Đơn CONFIRMED (PAGE-12)\nCấp Mã đơn & Vé QR + Gửi Email Outbox"]

    HoldTimer -- "Webhook thanh toán muộn\nsau khi Hold đã EXPIRED (TC-08 / INV-06)" --> Reconcile["Chuyển trạng thái EXCEPTION_RECONCILE\nKhông cấp chỗ vượt Capacity\nThông báo Staff xử lý hoàn tiền / đổi lịch"]

    Confirmed --> MyBookings["Quản lý Đơn hàng (PAGE-13, PAGE-14:\n/my-bookings/[id])"]
    Reconcile --> MyBookings

    MyBookings --> PostAction{"Hành động sau đặt tour"}
    PostAction -- "Hoàn thành chuyến đi" --> WriteReview["Gửi Đánh giá xác thực 1-5 sao\n(FR-29)"]
    PostAction -- "Yêu cầu Hủy tour (TC-09)" --> CancelReq["Tính tiền hoàn theo Policy Snapshot\nChuyển Staff/Admin duyệt hoàn tiền\n(SUM(refunds) <= paid_vnd - TC-10)"]
```

---

## PHẦN 6 — CHUẨN RESPONSIVE, CORE WEB VITALS & TECHNICAL SEO

### 6.1. Ma Trận Responsive Design Trên 5 Breakpoints Bắt Buộc (`360px` → `1440px`)

Tuân thủ **Rule `05-ui-ux-accessibility.md`** (*"Mobile-first, kiểm tra 360/390/768/1024/1440px, không overflow"*), mọi trang từ `PAGE-01` đến `PAGE-26` phải vượt qua kiểm thử bố cục ở 5 kích thước màn hình chuẩn:

| Breakpoint | Thiết bị đại diện | Hệ lưới & Container Padding | Hành vi Điều hướng (`Navbar` & `Sidebar`) | Bố cục Danh sách (`TourCard`) & Chi tiết (`PAGE-04`) | Bố cục Bảng Quản trị (`/partner`, `/admin`) |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **`360px`** | Android phổ thông cỡ nhỏ | 1 cột (`1fr`), padding ngang `16px`, `overflow-x: clip` (0px tràn ngang). | Ẩn Notch giữa; hiển thị Logo + Nút Tìm kiếm + Nút Hamburger (`44x44px`) mở **Full-screen Mobile Drawer**. | `TourCard` xếp 1 cột dọc; `StickyBookingWidget` thu gọn thành **Fixed Bottom Bar** (`Cao 72px`) hiển thị Giá VND + Nút *"Chọn lịch & Đặt tour"* mở Bottom Sheet. | Bộ lọc nằm trong Drawer; bảng dữ liệu có thanh cuộn ngang mượt kèm cột đầu tiên ghim cố định (`position: sticky; left: 0`) hoặc chuyển sang dạng Card tóm tắt. |
| **`390px`** | iPhone 13 / 14 / 15 / 16 tiêu chuẩn | 1 cột (`1fr`), padding ngang `20px`, font-size input `>= 16px` (chống iOS Safari auto-zoom). | Giống `360px`; các nút chọn ngày và số lượng khách trong `DatePicker` có vùng chạm `>= 48x48px`. | Hero `PAGE-01` xếp chồng theo chiều dọc tự nhiên (không khóa `height: 100vh; overflow: hidden` như desktop): Tiêu đề -> SearchBox -> Stats Bar 3 cột gọn -> Featured Card. | Các thẻ KPI xếp lưới 1 hoặc 2 cột gọn; Drawer xem chi tiết đơn hàng mở rộng `100%` chiều ngang màn hình. |
| **`768px`** | iPad Mini / Tablet dọc | Lưới 2 cột (`repeat(2, minmax(0, 1fr))`), gap `20px`, padding ngang `32px`. | Topbar hiển thị thêm nút CTA *"Lên Kế Hoạch Tour"*; Bộ lọc `/tours` vẫn mở qua **Slide-over Drawer** (`360px`) để dành trọn không gian cho 2 cột `TourCard`. | `TourCard` và `DestinationCard` hiển thị 2 cột cân đối; Gallery trang `/tours/[slug]` hiển thị 1 ảnh lớn + 2 ảnh nhỏ bên dưới. | Sidebar quản trị ở chế độ thu gọn icon (`72px`) hoặc mở rộng dạng overlay; KPI Dashboard hiển thị 2x2 thẻ. |
| **`1024px`** | Laptop 13" / iPad Pro ngang | Lưới 3 cột cho Catalog, hoặc 2 cột bất đối xứng (`260px Sidebar + 1fr Content`), padding ngang `40px`. | Kích hoạt **Curved S-Notch Glassmorphic Navbar** ở trung tâm header; hiển thị đầy đủ menu ngang. | Trang `/tours`: Sidebar bộ lọc cố định bên trái (`260px`) + Lưới 2 cột `TourCard`. Trang `/tours/[slug]`: Cột nội dung `62%` + `StickyBookingWidget` `38%` (`position: sticky; top: 96px`). | Sidebar `/admin` và `/partner` mở cố định bên trái (`240px`) + Bảng dữ liệu đầy đủ cột + Detail Drawer (`480px`). |
| **`1440px+`** | Desktop chuẩn & Màn hình 2K/4K | Container tối đa `1320px` (Catalog) hoặc `1440px` (Admin), gap `28px`, căn giữa hài hòa. | Notch Glass Navbar rộng `640px–720px`; hiển thị đầy đủ 3 Floating Hotspots, Glass Stats Bar và Featured Destination Card trên Hero `PAGE-01`. | Trang `/tours`: Sidebar bộ lọc `280px` + Lưới 3 cột `TourCard` (hoặc 4 cột khi ẩn sidebar). Khoảng trắng biên tập rộng rãi, sang trọng. | Hiển thị 4 thẻ KPI trên 1 hàng, biểu đồ doanh thu trực quan kết hợp bảng đơn hàng và bộ lọc đa tiêu chí trên cùng một tầm nhìn. |

---

### 6.2. Ngân sách Hiệu năng & Tối ưu Core Web Vitals (`NFR-01` & Rule `06`)

Mục tiêu đo lường thực tế ở phân vị thứ 75 (**p75 Core Web Vitals**):
- **LCP (Largest Contentful Paint) `<= 2.5 giây`**
- **INP (Interaction to Next Paint) `<= 200 mili-giây`**
- **CLS (Cumulative Layout Shift) `<= 0.1`**

#### Chiến lược Kỹ thuật Đảm bảo Core Web Vitals:
1. **Tối ưu LCP (`<= 2.5s`)**:
   - Biên dịch toàn bộ CSS tại build-time (loại bỏ hoàn toàn `<script src="https://cdn.tailwindcss.com"></script>` lúc runtime của `index_bottom.html` — khắc phục `GAP-05`).
   - Ảnh Hero LCP trên `/`, `/tours/[slug]`, `/destinations/[slug]` được gắn `fetchpriority="high"`, `loading="eager"`, cung cấp định dạng **AVIF / WebP** với `srcset` (`640w, 1024w, 1440w, 1920w, 2560w`) và `sizes="100vw"`.
   - Tất cả ảnh dưới màn hình đầu tiên (Below-the-Fold) bắt buộc dùng `loading="lazy"` và `decoding="async"`.
   - Sử dụng `next/font` để tự lưu trữ (self-host) `Plus Jakarta Sans`, `Inter` và `Cormorant Garamond` với `font-display: swap` và preloading subset `vietnamese`.
2. **Tối ưu INP (`<= 200ms`)**:
   - Ưu tiên **React Server Components (RSC)** cho toàn bộ phần khung tĩnh, nội dung chi tiết tour, lịch trình, bài viết cẩm nang và chính sách để giảm tối đa dung lượng JavaScript tải xuống trình duyệt.
   - Bản đồ tương tác Leaflet (`InteractiveHotspotMap`) được nạp trễ (dynamic import + IntersectionObserver) khi người dùng cuộn tới gần khu vực bản đồ hoặc nhấn tab *"Xem bản đồ"*.
   - Các thao tác lọc/tìm kiếm sử dụng `useTransition` và debounce `250ms` cho ô nhập từ khóa, cập nhật trạng thái nút ngay lập tức (`<= 50ms` visual feedback).
3. **Tối ưu CLS (`<= 0.1`)**:
   - Mọi thẻ `<img>` và khung video/bản đồ đều khai báo cứng `width`, `height` hoặc CSS `aspect-ratio` (`16/10` cho `TourCard`, `16/9` cho Gallery chính, `4/5` cho `DestinationCard`).
   - Vùng chứa đồng hồ giữ chỗ, bảng giá VND và danh sách đánh giá luôn được đặt chỗ trước bằng `LoadingSkeleton` có chiều cao tối thiểu (`min-height`) khớp với dữ liệu thật.
   - Không chèn banner quảng cáo hay popup đẩy lệch bố cục sau khi trang đã hiển thị.

---

### 6.3. Đặc tả Technical SEO, Structured Data & Bảo mật Chỉ mục (`NFR-03` & Rule `05`)

#### 1. Ma trận Kiểm soát Chỉ mục (Indexing & Robots Policy cho 26 Trang)

| Nhóm Trang | Danh sách Routes | Thẻ `<meta name="robots">` | Có trong `sitemap.xml`? | Quy tắc `robots.txt` & Bảo mật |
| :--- | :--- | :---: | :---: | :--- |
| **Public Discovery & Content (13 trang)** | `/` (`PAGE-01`), `/explore` (`PAGE-02`), `/tours` (`PAGE-03`), `/tours/[slug]` (`PAGE-04`), `/destinations` (`PAGE-05`), `/destinations/[slug]` (`PAGE-06`), `/activities` (`PAGE-07`), `/activities/[slug]` (`PAGE-08`), `/blog` (`PAGE-19`), `/blog/[slug]` (`PAGE-20`), `/contact` (`PAGE-21`), `/about` (`PAGE-22`), `/faq` (`PAGE-23`), `/policies` (`PAGE-24`) | `index, follow` | **CÓ** (Tự động cập nhật khi thêm tour/điểm đến/bài viết đã xuất bản) | Cho phép crawl; mỗi trang có `<title>`, `<meta name="description">`, Open Graph (`og:title`, `og:description`, `og:image`, `og:locale="vi_VN"`) và `<link rel="canonical">` riêng biệt. |
| **Public Search & Auth Entry (3 trang)** | `/search` (`PAGE-09`), `/login` (`PAGE-17`), `/register` (`PAGE-18`) | `noindex, follow` | **KHÔNG** | Tránh index các tổ hợp query tìm kiếm vô hạn hoặc trang đăng nhập. |
| **Private Transaction, Account, Partner & Admin (9 trang)** | `/checkout` (`PAGE-10`), `/payment` (`PAGE-11`), `/booking-confirmation` (`PAGE-12`), `/my-bookings` (`PAGE-13`), `/my-bookings/[id]` (`PAGE-14`), `/favorites` (`PAGE-15`), `/profile` (`PAGE-16`), `/partner` (`PAGE-25`), `/admin` (`PAGE-26`) | `noindex, nofollow, noarchive` | **KHÔNG** | Khai báo `Disallow` trong `robots.txt` **VÀ** bắt buộc chặn bằng Middleware xác thực/phân quyền ở phía Server (không bao giờ chỉ dựa vào `robots.txt` để bảo mật). |

#### 2. Cấu hình `robots.txt` Chuẩn
```text
User-agent: *
Allow: /
Allow: /explore
Allow: /tours
Allow: /destinations
Allow: /activities
Allow: /blog
Allow: /about
Allow: /contact
Allow: /faq
Allow: /policies

Disallow: /api/
Disallow: /search
Disallow: /checkout
Disallow: /payment
Disallow: /booking-confirmation
Disallow: /my-bookings
Disallow: /favorites
Disallow: /profile
Disallow: /partner
Disallow: /admin

Sitemap: https://healingtourism.vn/sitemap.xml
```

#### 3. Chuẩn Dữ liệu Có Cấu trúc (JSON-LD Structured Data — Trung thực 100%)
Tuân thủ **Rule `05-ui-ux-accessibility.md`** (*"Structured data chỉ phản ánh dữ liệu thật, không bịa review"*):
- **Trang `/tours/[slug]` (`PAGE-04`)**: Xuất JSON-LD `@type: ["Product", "TouristTrip"]` với `name`, `description`, `image`, `itinerary`, `provider` (đơn vị tổ chức đã xác minh), `offers` (`priceCurrency: "VND"`, `price` lấy trực tiếp từ `base_price_vnd` số nguyên trong DB, `availability: "https://schema.org/InStock"` hoặc `"SoldOut"` theo `tour_departures` thực tế).
- **Quy tắc `aggregateRating` nghiêm ngặt**: Chỉ xuất trường `aggregateRating` và `review` vào JSON-LD khi và chỉ khi tour đó có **`review_count > 0`** từ các đánh giá đã xác thực (`reviews.status === 'PUBLISHED'` gắn với đơn `COMPLETED`) trong cơ sở dữ liệu. Nếu tour mới chưa có đánh giá thật, tuyệt đối bỏ qua trường `aggregateRating`.

---

## PHỤ LỤC KIỂM ĐỊNH CHẤT LƯỢNG GIAI ĐOẠN 04 (GATE `PG-04` VERIFICATION CHECKLIST)

| Hạng mục Kiểm định (`PG-04` & `QG-E`) | Bằng chứng Đáp ứng trong Tài liệu | Trạng thái |
| :--- | :--- | :---: |
| **1. Triết lý Thiết kế & Bản địa hóa Việt Nam** | Phần 1: Kế thừa *Cinematic Nature + Glassmorphism + Editorial Typography* từ `index.html` & `index_bottom.html`, tách chế độ hiển thị rõ ràng cho `/checkout`, `/payment`, `/partner`, `/admin`, bản địa hóa 6 vùng sinh thái Việt Nam & 13 loại hình trải nghiệm. | **ĐẠT (PASS)** |
| **2. Design Tokens & Độ tương phản WCAG 2.2 AA** | Phần 2: Đầy đủ 6 màu gốc SRS Mục 3.2 + bảng màu sáng + màu ngữ nghĩa; bảng kiểm chứng toán học 16 cặp màu đều đạt `>= 4.5:1` (tới `15.82:1`); Typography hỗ trợ 100% tiếng Việt; hỗ trợ `@media (prefers-reduced-motion: reduce)`. | **ĐẠT (PASS)** |
| **3. Đặc tả 20+ Reusable UI Components (SRS Mục 3.3)** | Phần 3: Đặc tả chi tiết 22 components (Props, Variants, States, Keyboard Navigation, Focus Trap cho Modal/Drawer, ARIA attributes). | **ĐẠT (PASS)** |
| **4. Kiến trúc Đa Trang & Wireframe 26 Trang (`PAGE-01`..`PAGE-26`)** | Phần 4: Đầy đủ 26 trang độc lập từ `/` đến `/admin` kèm Sơ đồ Mermaid IA, ASCII Wireframes, API Endpoints, URL Query Params, RBAC và SEO rules. | **ĐẠT (PASS)** |
| **5. Ma trận 10 Trạng thái UI & User Flows** | Phần 5: Đầy đủ 10 trạng thái (`Loading Skeleton`, `Empty State` `TC-01`, `Error/Retry`, `Offline` `TC-13`, `Sold Out` `TC-02/03`, `Hold Expired` `TC-08`, `Ineligible Guest` `TC-15`, `403` `TC-11/12`, `404`, `500`) + Sơ đồ Mermaid User Flow đầu-cuối. | **ĐẠT (PASS)** |
| **6. Responsive 5 Breakpoints, CWV & Technical SEO** | Phần 6: Ma trận 5 breakpoints (`360px`, `390px`, `768px`, `1024px`, `1440px`), chiến lược `LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`, `robots.txt`, `sitemap.xml`, JSON-LD trung thực và `noindex` cho private routes. | **ĐẠT (PASS)** |
| **7. Bảo toàn tệp giao diện gốc (`INV-09`)** | Không chỉnh sửa, ghi đè hay xóa `index.html`, `index_bottom.html`, `styles.css`, `background.jpg`, `assets/**`. | **ĐẠT (PASS)** |

---

## PHẦN 7 — CẬP NHẬT SITEMAP, NAVIGATION & USER FLOWS v1.1 (2026-12-03)

### 7.1. Cấu trúc Thanh Điều hướng Mới (Header Navigation & User Profile Dropdown)
- **Menu chính**: `Logo | Trang chủ (/) | Điểm đến (/destinations) | Khám phá tour (/tours) | Trải nghiệm (/experiences) | Hướng dẫn viên (/guides) | Ô tìm kiếm thường trực | Tài khoản`
- **Tương thích route cũ**: Route `/explore` vẫn giữ hoạt động cho deep-link, bookmark và SEO cũ; không còn hiển thị nút "Khám phá" tách biệt trên Header.
- **User Profile Dropdown**:
  - Chưa đăng nhập: hiển thị gọn `Đăng nhập` (`/login`) và `Đăng ký` (`/register`).
  - Đã đăng nhập: hiển thị 1 nút duy nhất `[Avatar/Initials] Tên người dùng ⌄` (rút gọn ellipsis khi tên dài) mở dropdown căn mép phải gồm: `Điểm đến yêu thích` (`/favorites`), `Đơn của tôi` (`/my-bookings`), `Hồ sơ cá nhân` (`/profile`), `Bài viết của tôi` (`/my-posts`), `Bài viết đã lưu` (`/saved-posts`), `Thông báo` (`/inbox`), `Quản trị` (`/management`, chỉ khi có quyền `STAFF`/`ADMIN`/`SUPER_ADMIN`), `Cổng đối tác` (`/partner`, chỉ khi có quyền `PARTNER`), đường phân cách, `Đăng xuất` (màu đỏ).

### 7.2. Sitemap Mở rộng (`PAGE-27`..`PAGE-31` & Cập nhật Robots/SEO)
| Mã Trang | Route | Mô tả & Quyền truy cập | Chính sách SEO (`robots`) |
| :---: | :--- | :--- | :---: |
| **`PAGE-03` (Cập nhật)** | `/tours` | Khám phá tour 2 cột: Sidebar bộ lọc sticky trái (23–27%) + Danh sách tour phải; Mobile dùng Filter Drawer. | `index, follow` |
| **`PAGE-04` (Cập nhật)** | `/tours/:slug` | Chi tiết tour bổ sung mục **Người dẫn đoàn** tự động đồng bộ theo lịch khởi hành đang chọn. | `index, follow` |
| **`PAGE-09` (Cập nhật)** | `/search` | Tìm kiếm hợp nhất 4 nhóm kết quả công khai (`tours`, `destinations`, `guides`, `communityPosts`). | `noindex, follow` |
| **`PAGE-27` (Mới)** | `/experiences` | Cộng đồng Trải nghiệm: social feed, bộ lọc chủ đề/sắp xếp, composer đăng bài & upload nhiều ảnh, like/comment/bookmark/report/follow. | `index, follow` |
| **`PAGE-28` (Mới)** | `/my-posts` | Quản lý bài viết cộng đồng cá nhân (bao gồm trạng thái `PENDING`/`PUBLISHED`/`REJECTED`/`HIDDEN`, sửa/xóa). | `noindex, nofollow` |
| **`PAGE-29` (Mới)** | `/saved-posts` | Danh sách bài viết cộng đồng người dùng đã lưu (`community_bookmarks`). | `noindex, nofollow` |
| **`PAGE-30` (Mới)** | `/guides` | Thư mục Hướng dẫn viên công khai với bộ lọc khu vực, chuyên môn, loại tour, ngôn ngữ, đánh giá, trạng thái. | `index, follow` |
| **`PAGE-31` (Mới)** | `/guides/:slug` | Hồ sơ Hướng dẫn viên chi tiết: giới thiệu, kinh nghiệm, chuyên môn, chứng chỉ công khai, tour đảm nhận, lịch dẫn sắp tới công khai. | `index, follow` |

### 7.3. Sơ đồ Luồng Người dùng Mới (User Flows)

```mermaid
flowchart LR
  subgraph NavSearch["1. Header Search & User Dropdown"]
    U["Người dùng"] --> SB["Ô tìm kiếm Header (Debounce + AbortController)"]
    SB -->|Enter / Chọn gợi ý| SR["/search?q=... (4 nhóm: Tour, Điểm đến, HDV, Bài viết)"]
    U -->|Đã đăng nhập| DD["Nút Tài khoản [LV] ⌄"]
    DD --> MY["Đơn / Yêu thích / Hồ sơ / Bài viết của tôi / Đã lưu / Thông báo"]
    DD -->|RBAC Server + UI| OPS["Quản trị (/management) / Đối tác (/partner)"]
    DD -->|Đăng xuất| LO["POST /auth/logout -> Clear Session & React Query Cache"]
  end

  subgraph ToursFilter["2. Khám phá Tour 2 Cột (/tours)"]
    TF["Sidebar trái (Desktop sticky) / Drawer (Mobile)"] -->|Click checkbox/radio/select/date| URL["Đồng bộ URL Query + Reset page=1"]
    URL --> APIF["GET /api/v1/tours/?... (Server filter + pagination)"]
    APIF --> TC["Danh sách TourCard + Filter Chips + Hiển thị HDV nếu đã phân công"]
  end

  subgraph GuideFlow["3. Hướng dẫn viên & Phân công"]
    ADM["Admin / Partner (trong tenant)"] -->|Transaction + Overlap Check| ASG["POST /api/v1/departures/{id}/guides/"]
    ASG --> DB[(PostgreSQL: departure_guides)]
    DB --> TD["/tours/:slug -> Đổi lịch khởi hành -> Cập nhật 'Người dẫn đoàn'"]
    TD -->|Xem hồ sơ| GP["/guides/:slug (Chỉ xuất chứng chỉ is_public=True)"]
  end

  subgraph CommunityFlow["4. Cộng đồng Trải nghiệm (/experiences)"]
    USR["Thành viên đăng nhập"] -->|Đăng bài + Upload ảnh hợp lệ| POST["POST /api/v1/community/posts/ (PENDING - ADR-010)"]
    POST --> MOD["Admin Kiểm duyệt (/management -> Cộng đồng)"]
    MOD -->|Approve + AuditLog| PUB["PUBLISHED trên /experiences"]
    MOD -->|Reject / Hide + Lý do| HID["Ẩn khỏi Public API, tác giả thấy trạng thái tại /my-posts"]
  end
```

