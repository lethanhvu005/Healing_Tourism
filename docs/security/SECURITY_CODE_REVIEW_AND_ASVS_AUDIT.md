# Báo Cáo Code Review, Kiểm Thử Bảo Mật (OWASP ASVS Level 2) & Quyền Riêng Tư — Healing Tourism

> **Agent**: `qa-security-devops` | **Branch**: `main` | **Tested Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7` | **Ngày lập**: 2026-11-29

---

## 1. Danh Sách Lỗi Phát Hiện Qua Code Review & Security Audit (Defect Report)

Toàn bộ lỗi dưới đây được phát hiện qua kiểm tra mã nguồn tĩnh và chạy thực nghiệm `python tests/qa_baseline_runner.py` trên commit `9c3cf16cadaae77e864b1505640acd766a0448a7`. Theo quy tắc độc lập QA (`.agents/agents/qa-security-reviewer.md`), QA không tự ý sửa các file giao diện gốc mà giao đúng Owner xử lý và kiểm thử lại độc lập.

### `BUG-SEC-001` — Lỗ hổng DOM-based XSS khi hiển thị tên người dùng trong Toast Notification
- **Bug ID**: `BUG-SEC-001`
- **Task ID**: `T1-01` / `T1-04`
- **Severity**: **High (`P1` - Security Blocker)**
- **Affected file**: `index_bottom.html` (dòng `1829`, `2854–2860`, `2873–2881`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Mọi dữ liệu do người dùng nhập vào form (`#planner-user-name`) phải được gán qua `textContent` hoặc được escape ký tự HTML (`&`, `<`, `>`, `"`, `'`) trước khi hiển thị lên DOM, tuân thủ `.agents/rules/03-security-privacy.md` và `NFR-02` (Chống XSS).
- **Actual behavior**: Sự kiện `submit` của `#planner-form` lấy trực tiếp chuỗi `name` từ `#planner-user-name` và truyền vào `showToast(message)`. Hàm `showToast` gán trực tiếp `toast.innerHTML = \`...<span class="leading-snug font-medium">\${message}</span>\``. Khi người dùng nhập `<img src=x onerror=alert(document.domain)>`, mã JavaScript độc hại được thực thi ngay trong trình duyệt.
- **Evidence**:
  - `index_bottom.html:2856`: `const name = document.getElementById('planner-user-name').value.trim();`
  - `index_bottom.html:2859`: `showToast(\`Custom itinerary for \${planner.destination} (\${planner.days} days) sent to \${name}!\`);`
  - `index_bottom.html:2877-2880`: `toast.innerHTML = \`...<span class="leading-snug font-medium">\${message}</span>\`;`
  - Test tự động `BaselineQATestSuite.test_04_dom_xss_sink_in_planner_toast` (`QA-SEC-02`): **FAIL**.
- **Recommended fix**: Khi chuyển các component từ `index_bottom.html` sang ứng dụng ReactJS (Vite + React Router) (`src/components/**`) ở `T1-01`, tuyệt đối không dùng `dangerouslySetInnerHTML` hay `innerHTML` cho thông báo toast; nếu dùng Vanilla DOM helper thì phải tạo phần tử bằng `document.createElement('span')` và gán `span.textContent = message`.
- **Owner**: `senior-frontend-engineer`

---

### `BUG-BIZ-002` — Tính giá chuyến đi bằng USD phía Client và giả lập xác nhận đặt tour thành công khi chưa có Backend
- **Bug ID**: `BUG-BIZ-002`
- **Task ID**: `T1-04`
- **Severity**: **Critical (`P0` - Release & Business Invariant Blocker)**
- **Affected file**: `index_bottom.html` (dòng `1748–1755`, `1806–1843`, `2406`, `2743`, `2762–2803`, `2854–2860`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Giá tour phải được lưu trữ và tính toán tại máy chủ bằng số nguyên **VND (`BIGINT`)**, kiểm tra điều kiện tham gia/độ tuổi (`TC-15`), kiểm tra tồn chỗ thực tế (`TC-02`, `TC-03`) và tạo giữ chỗ nguyên tử (`inventory_holds`) trong PostgreSQL trước khi xác nhận. Không giả lập giao dịch thành công (`.agents/rules/01-product-scope.md`, `02-architecture-code.md`, `04-booking-payments.md`).
- **Actual behavior**: Hàm `updatePlannerSummary()` tính tổng tiền trực tiếp trên trình duyệt theo đơn vị USD (`$195–$255/day * days * styleMultiplier * travelers`) và form `#planner-form` hiển thị thông báo gửi lịch trình thành công giả lập mà không gọi bất kỳ API hay kiểm tra tồn chỗ nào.
- **Evidence**:
  - `index_bottom.html:2792-2801`: `const perPerson = Math.round(rate * planner.days * mult); const total = perPerson * planner.travelers; ... document.getElementById('planner-total-price').textContent = \`$\${total.toLocaleString()}\`;`
  - Test tự động `BaselineQATestSuite.test_06_server_side_vnd_pricing_vs_client_usd_mock` (`QA-BIZ-01`): **FAIL**.
- **Recommended fix**: Chuyển toàn bộ logic báo giá, kiểm tra điều kiện tham gia và tạo giữ chỗ về Backend (`src/modules/booking` & `src/modules/inventory`) với đơn vị VND (`BIGINT`); tại UI `/checkout`, chỉ hiển thị giá trả về từ snapshot của server.
- **Owner**: `senior-backend-engineer` & `senior-frontend-engineer`

---

### `BUG-ARCH-003` — Thiếu kiến trúc 26 trang độc lập, Backend API và PostgreSQL Schema
- **Bug ID**: `BUG-ARCH-003`
- **Task ID**: `T1-01` .. `T1-05`
- **Severity**: **Critical (`P0` - Architecture Blocker)**
- **Affected file**: `index.html` (dòng `21, 38–60, 84, 115`), `index_bottom.html` (dòng `641–656`), toàn bộ thư mục gốc repository (chưa có `src/`, `prisma/`, `package.json`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Hệ thống phải có 26 routes độc lập (`PAGE-01` `/` đến `PAGE-26` `/admin`) hỗ trợ deep-linking, SSR/SEO và kết nối với 8 domain modules cùng 24 bảng PostgreSQL theo Mục 4, 14, 15 `SRS.docx`.
- **Actual behavior**: Hiện tại repository chỉ gồm 2 file HTML tĩnh (`index.html` và `index_bottom.html`), các thẻ `<a>` trỏ vào `#` hoặc anchor nội bộ (`#destinations`, `#explore`, `#plan`), chưa có ứng dụng ReactJS (Vite + React Router) & Django 5.2 LTS, Django Models & Migrations hay database migrations.
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_09_fullstack_devops_and_schema_readiness` (`QA-DEVOPS-01`): **FAIL** (`package.json=False`, `backend/apps/*/models.py=False`).
- **Recommended fix**: Thực thi `T1-01` (Khởi tạo ReactJS + Vite + React Router + TypeScript Strict + Django ORM + PostgreSQL 24 bảng, bảo toàn file prototype gốc theo `ADR-004`).
- **Owner**: `system-database-architect`, `senior-backend-engineer`, `senior-frontend-engineer`

---

### `BUG-SEC-004` — Phụ thuộc Tailwind Play CDN lúc Runtime không có SRI và 24 URL ảnh Unsplash bên ngoài
- **Bug ID**: `BUG-SEC-004`
- **Task ID**: `T1-01` / `T1-02`
- **Severity**: **High (`P1` - Security & Rule Compliance Blocker)**
- **Affected file**: `index_bottom.html` (dòng `14`, và 24 vị trí nạp ảnh từ `https://images.unsplash.com/...`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Không nạp script biên dịch CSS lúc runtime từ CDN bên thứ ba không có Subresource Integrity (`SRI`), tuân thủ CSP chặt chẽ (`.agents/rules/03-security-privacy.md`). Không phụ thuộc vào ảnh mẫu bên ngoài (`.agents/rules/05-ui-ux-accessibility.md`).
- **Actual behavior**: Dòng `14` của `index_bottom.html` dùng `<script src="https://cdn.tailwindcss.com"></script>` và 24 vị trí trong HTML/JS tải ảnh trực tiếp từ `images.unsplash.com`.
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_05_third_party_runtime_cdn_and_external_images` (`QA-SEC-03`): **FAIL** (`cdn.tailwindcss.com=True`, `Unsplash URLs=24`).
- **Recommended fix**: Biên dịch Tailwind CSS tại build-time trong quy trình build chuẩn và lưu trữ tài nguyên hình ảnh điểm đến Việt Nam hợp lệ trong thư mục `public/assets/` hoặc Object Storage của dự án dưới định dạng AVIF/WebP.
- **Owner**: `senior-frontend-engineer` & `product-ui-ux-designer`

---

### `BUG-BIZ-005` — Số liệu thống kê và đánh giá "Verified Trail" cố định chưa kết nối DB hoặc gắn nhãn Demo
- **Bug ID**: `BUG-BIZ-005`
- **Task ID**: `T1-02` / `T2-03`
- **Severity**: **High (`P1` - Product Scope & Data Truthfulness Blocker)**
- **Affected file**: `index.html` (dòng `154, 170, 183`), `index_bottom.html` (dòng `612–614`, `1050, 1067, 1082`, `1447, 1458`, `2103–2158`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Theo `.agents/rules/01-product-scope.md`, `05-ui-ux-accessibility.md`, `FR-02`, `FR-29` và Mục 19 `SRS.docx`: dữ liệu thống kê và review phải được truy vấn từ DB thực (chỉ khách có đơn `COMPLETED` mới được tạo review xác thực); nếu là dữ liệu minh họa trong giai đoạn thử nghiệm thì bắt buộc phải gắn nhãn `[Dữ liệu Demo]`.
- **Actual behavior**: Hiển thị cứng `300+ Destinations`, `50K+ Happy Travelers`, `4.8 Average Rating (12,400+ reviews)` và 6 bài đánh giá gắn huy hiệu `"Verified Trail"` cố định trong mảng JavaScript `travelerStories`.
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_08_dead_buttons_and_unverified_stats` (`QA-UI-01`): **FAIL**.
- **Recommended fix**: Truy vấn số liệu tổng hợp thực từ PostgreSQL hoặc hiển thị rõ nhãn `[Dữ liệu Demo]` trên giao diện khi chạy ở chế độ demo/staging.
- **Owner**: `senior-backend-engineer` & `senior-frontend-engineer`

---

### `BUG-UI-006` — Tồn tại các nút bấm/liên kết rỗng trong Prototype và liên kết Chính sách chỉ hiện Toast
- **Bug ID**: `BUG-UI-006`
- **Task ID**: `T1-01` / `T1-02` / `T1-05`
- **Severity**: **Medium (`P2`)**
- **Affected file**: `index.html` (dòng `21, 38–60, 128–143, 193, 215–220`), `index_bottom.html` (dòng `1559, 1632–1633`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Không có nút chức năng rỗng trong phạm vi cam kết (`.agents/rules/01-product-scope.md`, Mục 19 `SRS.docx`). Các mục điều hướng chính và liên kết `Privacy Policy`, `Terms of Service` phải dẫn tới trang thực (`/policies` — `PAGE-24`).
- **Actual behavior**:
  1. Trong `index.html`: 6 thẻ `<a href="#">` trên thanh điều hướng, 3 `.hotspot` có `cursor: pointer` nhưng không có sự kiện click, nút `<button class="card-expand-btn">` không có handler, và 4 chấm `.dot-ind` (`role="tab"`) không chuyển slide.
  2. Trong `index_bottom.html:1632-1633`: Nút `Privacy Policy` và `Terms of Service` chỉ gọi `showToast(...)` 1 dòng thay vì mở trang chính sách đầy đủ.
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_08_dead_buttons_and_unverified_stats` (`QA-UI-01`): **FAIL**.
- **Recommended fix**: Khi tích hợp vào 26 routes ReactJS (Vite + React Router) & Django 5.2 LTS, nối toàn bộ liên kết/nút bấm vào route thực hoặc modal/carousel hoạt động đầy đủ.
- **Owner**: `senior-frontend-engineer`

---

### `BUG-A11Y-007` — Vi phạm WCAG 2.2 AA & Responsive Mobile (`360px`/`390px`): Thiếu `<label>`, thiếu Focus Trap Modal, thiếu `prefers-reduced-motion` và khóa `overflow: hidden`
- **Bug ID**: `BUG-A11Y-007`
- **Task ID**: `T1-01` / `T1-02`
- **Severity**: **Medium (`P2` - Accessibility & Responsive Gate `QG-E` Blocker)**
- **Affected file**: `index.html` (dòng `35–81, 215–220`), `styles.css` (dòng `17–34, 100–108`), `index_bottom.html` (dòng `399, 432, 491, 503, 788–806, 1486, 1643, 1728, 1829–1830, 2676, 2691–2718`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Đạt chuẩn WCAG 2.2 AA và responsive `360px`, `390px`, `768px`, `1024px`, `1440px` theo `.agents/rules/05-ui-ux-accessibility.md` và `NFR-04`.
- **Actual behavior**:
  1. **Thiếu Form Label**: Hai ô nhập `#planner-user-name` và `#planner-user-email` (`index_bottom.html:1829-1830`) chỉ có `placeholder`, không có `<label for="...">` hay `aria-label`.
  2. **Thiếu Focus Trap & Focus Return trên Modal**: `openModal()` và `closeModal()` (`index_bottom.html:2691-2706`) không chuyển focus vào phần tử đầu tiên trong `#destination-modal` / `#planner-modal`, không giữ vòng lặp `Tab` bên trong modal và không trả focus về nút đã mở modal khi đóng.
  3. **Thiếu `prefers-reduced-motion`**: Cả `styles.css` và `index_bottom.html` đều không có `@media (prefers-reduced-motion: reduce)` để tắt các hiệu ứng chuyển động liên tục (`hotspotPulse`, `dashFlow`, `floatBalloon`, `marqueeRun`, 3D tilt, parallax, auto-carousel).
  4. **Responsive `360px`/`390px` trên Hero**: `styles.css:106` đặt `.nav-notch-wrapper { width: clamp(480px, 48cqw, 720px); }` làm thanh navbar rộng tối thiểu `480px`, vượt quá màn hình mobile `360px`/`390px`, đồng thời `styles.css:17-34` khóa cứng `overflow: hidden` và chưa có `@media` query cho màn hình nhỏ.
  5. **ARIA Tablist chưa hoàn chỉnh**: `#filter-track` (`index_bottom.html:788`) và `#stories-dots` (`index_bottom.html:1486`) có `role="tablist"` nhưng các nút con bên trong chưa gắn `role="tab"` và `aria-selected`.
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_07_wcag_form_labels_and_reduced_motion` (`QA-A11Y-01`): **FAIL**.
- **Recommended fix**: Bổ sung `<label>` cho mọi `<input>`, dùng Radix Dialog / Headless UI Dialog có sẵn Focus Trap chuẩn ARIA, thêm `@media (prefers-reduced-motion: reduce)` và thiết kế responsive drawer cho Hero ở viewport `360px`–`768px`.
- **Owner**: `product-ui-ux-designer` & `senior-frontend-engineer`

---

### `BUG-PERF-008` — Ảnh nền và tài nguyên hình ảnh dung lượng lớn (`2.02 MB` – `3.35 MB`) chưa có định dạng AVIF/WebP và `srcset`/`sizes`
- **Bug ID**: `BUG-PERF-008`
- **Task ID**: `T1-01` / `T1-02`
- **Severity**: **Medium (`P2` - Core Web Vitals `LCP` Risk)**
- **Affected file**: `background.jpg` (`2.021.204 B`), `assets/tea-hills-bg.jpg` (`3.356.186 B`), `assets/alpine-inner.jpg` (`2.728.364 B`), `assets/hero-bg.jpg` (`2.103.815 B`), `styles.css` (dòng `56`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Theo `.agents/rules/05-ui-ux-accessibility.md`, `06-performance-scale.md` và `NFR-01`: ảnh cần cung cấp responsive `srcset`/`sizes`, nén AVIF/WebP và ưu tiên tải ảnh Hero LCP để đạt `LCP <= 2.5s` ở phân vị p75.
- **Actual behavior**: Ảnh Hero đang nạp qua CSS `background-image: url('background.jpg')` nặng `2.02 MB` và các ảnh trong `assets/` nặng tới `3.35 MB` ở định dạng JPEG gốc.
- **Evidence**: Kiểm tra kích thước file thực tế trong thư mục gốc và `assets/`.
- **Recommended fix**: Khi chuyển sang ReactJS (Vite + React Router) & Django 5.2 LTS (`T1-01`/`T1-02`), giữ nguyên các file ảnh gốc theo `ADR-004` nhưng cấu hình `<Image priority sizes="100vw" />` hoặc tạo bản phái sinh AVIF/WebP theo kích thước màn hình trong `public/`.
- **Owner**: `senior-frontend-engineer`

---

### `BUG-DEVOPS-009` — Thiếu `.gitignore`, `.env.example` và GitHub Actions CI/CD Quality Gate Workflow
- **Bug ID**: `BUG-DEVOPS-009`
- **Task ID**: `T1-01` / `T2-04`
- **Severity**: **High (`P1` - DevOps & Repository Hygiene Blocker)**
- **Affected file**: Thư mục gốc repository (thiếu `.gitignore`, `.env.example`, `.github/workflows/ci.yml`)
- **Commit SHA**: `9c3cf16cadaae77e864b1505640acd766a0448a7`
- **Expected behavior**: Repository phải có `.gitignore` chặn commit nhầm `.env`, `node_modules/`, `frontend/dist/`, coverage/logs; có `.env.example` đã làm sạch; và có `.github/workflows/ci.yml` chạy kiểm tra tự động trên mỗi PR/push (`.agents/rules/07-testing-release.md`, `08-devops-reliability.md`, Mục 17 `SRS.docx`).
- **Actual behavior**: Cả 3 file `.gitignore`, `.env.example` và `.github/workflows/ci.yml` đều chưa tồn tại trên nhánh `main` (`9c3cf16`).
- **Evidence**:
  - Test tự động `BaselineQATestSuite.test_09_fullstack_devops_and_schema_readiness` (`QA-DEVOPS-01`): **FAIL**.
- **Recommended fix**: Bổ sung `.gitignore`, `.env.example` và `.github/workflows/ci.yml` ngay trong `T1-01`.
- **Owner**: `devops-performance-engineer`

---

## 2. Danh Mục Kiểm Tra Bảo Mật OWASP ASVS Level 2 & Quyền Riêng Tư (21 Hạng Mục)

| # | Hạng mục kiểm tra (Section 7) | Mục tiêu OWASP ASVS L2 & Rule 03 | Trạng thái trên `9c3cf16` | Bằng chứng & Nhận xét chi tiết |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Authentication** | Xác thực đa kênh an toàn, chống lộ sự tồn tại tài khoản, MFA bắt buộc cho `Admin`/`Super Admin`. | `NOT_IMPLEMENTED` | Chưa có `/login`, `/register` và module `identity` (`T1-03`). |
| 2 | **Authorization (RBAC)** | Deny-by-default tại server cho 6 vai trò (`Guest`, `Customer`, `Partner`, `Staff`, `Admin`, `Super Admin`). | `NOT_IMPLEMENTED` | Chưa có backend RBAC middleware (`T1-03`). |
| 3 | **Session Management** | Cookie `HttpOnly`, `Secure`, `SameSite=Lax/Strict`, thời hạn rõ ràng, hỗ trợ thu hồi phiên (revocation). | `NOT_IMPLEMENTED` | Chưa có quản lý phiên trên server (`T1-03`). |
| 4 | **Password Handling** | Băm mật khẩu bằng Argon2id (hoặc bcrypt cost >= 12), kiểm tra độ mạnh, luồng reset token một lần có TTL ngắn. | `NOT_IMPLEMENTED` | Chưa có bảng `users` (`T1-03`). |
| 5 | **Broken Access Control** | Chặn truy cập trái phép vào `/admin`, `/partner`, `/my-bookings` ở cả tầng route và API. | `NOT_IMPLEMENTED` | Chờ kiểm thử `TC-12` ở `T1-03`/`T1-05`. |
| 6 | **Object-level Authorization (IDOR)** | Kiểm tra `booking.user_id == session.user_id` hoặc phạm vi role trước khi trả dữ liệu đơn hàng/hồ sơ. | `NOT_IMPLEMENTED` | Chờ kiểm thử `TC-12` ở `T1-04`/`T1-05`. |
| 7 | **Input Validation** | Schema validation runtime (Zod) tại mọi API boundary; từ chối payload sai kiểu hoặc vượt kích thước. | `FAIL` | Form `#planner-form` hiện chỉ dùng HTML5 `required`/`type="email"` ở client, chưa có validation server-side. |
| 8 | **Injection Prevention (SQLi)** | Truy vấn tham số hóa 100% qua Django ORM / parameterized cursor.execute; cấm nối chuỗi SQL. | `NOT_TESTED` | Chưa có tầng DB (`T1-01`). |
| 9 | **XSS Prevention** | Escape mọi dữ liệu đầu ra; cấm `innerHTML`/`dangerouslySetInnerHTML` với dữ liệu chưa sanitize bằng allowlist. | **`FAIL` (`BUG-SEC-001`)** | Phát hiện lỗ hổng DOM XSS tại `index_bottom.html:2856-2880` (`showToast` dùng `toast.innerHTML`). |
| 10 | **CSRF Protection** | Bảo vệ mọi mutation requests bằng CSRF token / Origin & Referer verification + `SameSite` cookie. | `NOT_IMPLEMENTED` | Chưa có backend mutations (`T1-03`). |
| 11 | **SSRF Prevention** | Kiểm tra allowlist cho mọi outbound URL, chặn dải IP nội bộ/metadata (`169.254.169.254`, `127.0.0.1`, RFC1918). | `PASS (STATIC)` | Hiện tại không có server-side outbound fetcher nào. |
| 12 | **Secure File Upload** | Giới hạn dung lượng/MIME, kiểm tra magic bytes, đổi tên file UUID ngẫu nhiên, lưu private storage cho giấy tờ đối tác. | `NOT_IMPLEMENTED` | Chưa có tính năng upload (`T1-05`/`T3-01`). |
| 13 | **Rate Limiting** | Giới hạn tốc độ theo IP/Account cho `/login`, `/register`, `/forgot-password`, `/search`, `/api/v1/bookings/holds`. | `NOT_IMPLEMENTED` | Chưa có Edge/API Rate Limiter (`T1-01`/`T1-03`). |
| 14 | **Sensitive Data Exposure** | Không lưu PAN/CVV, không trả về password hash/token nhạy cảm trong API response hay client state. | `PASS (STATIC)` | Không có dữ liệu nhạy cảm trong code hiện tại. |
| 15 | **Secret Management** | Không commit `.env` hoặc khóa bí mật vào Git; chỉ nạp qua biến môi trường. | **`PASS` (`QA-SEC-01`)** | Đã quét toàn bộ repo trên commit `9c3cf16`: `0` secret bị lộ. Tuy nhiên cần bổ sung `.gitignore` (`BUG-DEVOPS-009`). |
| 16 | **Dependency Vulnerabilities** | Kiểm tra lockfile, license và chạy `npm audit` / Dependabot trong CI. | **`FAIL` (`BUG-SEC-004`)** | Đang nạp `https://cdn.tailwindcss.com` lúc runtime không khóa phiên bản và không có SRI (`index_bottom.html:14`). |
| 17 | **Security Headers** | Cấu hình `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY` / `frame-ancestors 'none'`, `Referrer-Policy`, `X-Content-Type-Options: nosniff`. | `NOT_IMPLEMENTED` | Cần cấu hình trong `backend/config/settings/prod.py & infrastructure/nginx/default.conf` / middleware ở `T1-01`. |
| 18 | **Webhook Verification** | Kiểm tra chữ ký HMAC trên raw body, kiểm tra timestamp chống replay, unique `provider_event_id` và khớp số tiền VND. | `NOT_IMPLEMENTED` | Thiết kế đã chuẩn trong `ADR-003`; chờ thực thi và test `TC-06`, `TC-07`, `TC-17` ở `T2-01`. |
| 19 | **Audit Logging** | Ghi nhật ký `audit_logs` (append-only) có `actor_id`, `role`, `action`, `target_id`, `correlation_id`, `created_at` cho mọi thao tác nhạy cảm. | `NOT_IMPLEMENTED` | Chờ thực thi bảng `audit_logs` ở `T1-01`/`T1-03`. |
| 20 | **Data Privacy (`privacy-compliance`)** | Thu thập dữ liệu tối thiểu, tách biệt consent marketing và giao dịch, hỗ trợ yêu cầu xuất/xóa dữ liệu cá nhân, lọc bỏ PII khỏi log. | **`FAIL` (`BUG-UI-006`)** | Nút `Privacy Policy` ở `index_bottom.html:1632` chỉ hiện toast 1 dòng, chưa có trang `/policies` (`PAGE-24`) và quy trình quản lý dữ liệu cá nhân. |
| 21 | **Multi-tenant Isolation** | Cô lập dữ liệu đối tác theo `partner_id` ở tầng query/service (`TC-11`); đối tác không đọc/sửa được tài nguyên của đối tác khác. | `NOT_IMPLEMENTED` | Chờ thực thi và kiểm thử `TC-11` ở `T3-01`. |
