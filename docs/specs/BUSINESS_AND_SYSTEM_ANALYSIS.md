# ĐẶC TẢ PHÂN TÍCH NGHIỆP VỤ VÀ HỆ THỐNG (BUSINESS & SYSTEM ANALYSIS SPECIFICATION) — HEALING TOURISM

> **Mã tài liệu**: `BSA-HT-0101` | **Phiên bản**: `1.0.0` | **Ngày lập**: `2026-11-29`  
> **Task ID**: `TASK-0101` (Phase 01 — Gate `PG-01`) | **Tác giả**: `backend-engineer` (`business-system-analyst`)  
> **Tham chiếu**: `SRS.docx` (Mục 1–13, 18–20), [`PROJECT_CONTEXT.md`](../project/PROJECT_CONTEXT.md), [`TRACEABILITY_MATRIX.md`](../project/TRACEABILITY_MATRIX.md), `.agents/rules/00-agent-contract.md` .. `09-skill-routing.md`

---

## MỤC LỤC
1. [Tầm nhìn Sản phẩm, Mục tiêu Nghiệp vụ & Ranh giới Phạm vi](#1-tầm-nhìn-sản-phẩm-mục-tiêu-nghiệp-vụ--ranh-giới-phạm-vi)
2. [Đặc tả 6 Vai trò Hệ thống, Ma trận RBAC & Cô lập Multi-Tenant](#2-đặc-tả-6-vai-trò-hệ-thống-ma-trận-rbac--cô-lập-multi-tenant)
3. [Đặc tả 9 Bất biến Nghiệp vụ (`INV-01`..`INV-09`) & Quy tắc An toàn Mục 13 SRS](#3-đặc-tả-9-bất-biến-nghiệp-vụ-inv-01inv-09--quy-tắc-an-toàn-mục-13-srs)
4. [Đặc tả Chi tiết 23 Phân hệ Nghiệp vụ & 42 Yêu cầu Chức năng (`FR-01`..`FR-42`)](#4-đặc-tả-chi-tiết-23-phân-hệ-nghiệp-vụ--42-yêu-cầu-chức-năng-fr-01fr-42)
5. [Đặc tả `Given/When/Then` cho 16 Kịch bản Kiểm thử Bắt buộc (`TC-01`..`TC-16`)](#5-đặc-tả-givenwhenthen-cho-16-kịch-bản-kiểm-thử-bắt-buộc-tc-01tc-16)
6. [Đặc tả 8 Yêu cầu Phi chức năng (`NFR-01`..`NFR-08`)](#6-đặc-tả-8-yêu-cầu-phi-chức-năng-nfr-01nfr-08)
7. [Kiểm kê Dữ liệu Cá nhân (PII Inventory), Quản lý Consent & Quy trình Xóa Tài khoản (`FR-26`, `NFR-08`)](#7-kiểm-kê-dữ-liệu-cá-nhân-pii-inventory-quản-lý-consent--quy-trình-xóa-tài-khoản-fr-26-nfr-08)

---

## 1. Tầm nhìn Sản phẩm, Mục tiêu Nghiệp vụ & Ranh giới Phạm vi

### 1.1. Định vị Sản phẩm & 4 Trụ cột Giá trị (`SRS Section 1`)
**Healing Tourism** là nền tảng thương mại điện tử chuyên biệt cho du lịch chữa lành, khám phá thiên nhiên và trải nghiệm ngoài trời an toàn tại Việt Nam. Hệ thống kết hợp 4 trụ cột:
1. **Travel Discovery Platform**: Khám phá điểm đến thiên nhiên Việt Nam (Đà Lạt, Tây Bắc, Ninh Bình, Quảng Bình, Phú Yên, Tây Nguyên...) và 13 danh mục trải nghiệm ngoài trời/chữa lành.
2. **Online Tour Booking Platform (Nghiệp vụ cốt lõi — Core MVP)**: Tìm kiếm, kiểm tra lịch khởi hành và tồn chỗ thời gian thực, kiểm tra điều kiện an toàn/độ tuổi, giữ chỗ nguyên tử có thời hạn (`inventory_holds`), thanh toán trực tuyến và quản lý vòng đời đơn đặt tour.
3. **Travel Content Platform**: Cung cấp cẩm nang du lịch (`/blog`), hướng dẫn chuẩn bị thể lực, thông tin an toàn thời tiết và đánh giá thực tế từ khách hàng đã hoàn thành hành trình.
4. **Travel Experience Marketplace (Giai đoạn mở rộng P2)**: Cho phép các đối tác lữ hành (`PARTNER`) đã qua thẩm định pháp lý và an toàn vận hành tour, lịch khởi hành và đối soát doanh thu trong phạm vi tenant độc lập.

### 1.2. Danh mục 13 Loại hình Trải nghiệm Cốt lõi (`FR-04`, `SRS Section 1.3`)
| Mã | Tên danh mục (EN / VI) | Mức độ vận động (`fitness_level`) | Ràng buộc an toàn đặc thù (Mục 13 SRS) |
| :---: | :--- | :---: | :--- |
| `ACT-01` | **Healing Tourism** (Du lịch chữa lành) | `LOW` – `MODERATE` | Không tuyên bố điều trị bệnh lý y khoa; công bố rõ nội dung thư giãn tinh thần. |
| `ACT-02` | **Hiking** (Đi bộ khám phá thiên nhiên) | `MODERATE` | Yêu cầu khai báo thể lực, giày chuyên dụng, tỷ lệ người dẫn đường tối thiểu. |
| `ACT-03` | **Trekking** (Đi bộ đường dài có hướng dẫn) | `HIGH` – `EXTREME` | Bắt buộc đơn vị tổ chức `VERIFIED`, bảo hiểm du lịch, giới hạn độ tuổi & sức khỏe, lộ trình đã thẩm định. |
| `ACT-04` | **Camping** (Cắm trại dã ngoại) | `LOW` – `MODERATE` | Bắt buộc công bố phương án thời tiết xấu, trang thiết bị cứu hộ và khu vực hạ trại hợp pháp. |
| `ACT-05` | **Glamping** (Cắm trại tiện nghi) | `LOW` | Kiểm tra tiêu chuẩn PCCC, vệ sinh và an toàn khu lưu trú ngoài trời. |
| `ACT-06` | **Swimming** (Bơi lội tại khu vực được quản lý) | `MODERATE` | Chỉ tổ chức tại khu vực được cấp phép, có áo phao và nhân sự cứu hộ giám sát trực tiếp. |
| `ACT-07` | **Eco Tourism** (Du lịch sinh thái) | `LOW` – `MODERATE` | Tuân thủ quy định bảo tồn khu dự trữ sinh quyển/vườn quốc gia. |
| `ACT-08` | **Wellness Retreat** (Nghỉ dưỡng & thư giãn) | `LOW` | Không quảng cáo chữa khỏi bệnh; minh bạch thực đơn/chương trình chăm sóc sức khỏe. |
| `ACT-09` | **Slow Travel** (Du lịch chậm) | `LOW` | Lịch trình thư thái, phù hợp đa dạng lứa tuổi, minh bạch phương tiện di chuyển. |
| `ACT-10` | **Nature Photography** (Nhiếp ảnh thiên nhiên) | `LOW` – `MODERATE` | Lưu ý an toàn địa hình khi di chuyển lúc bình minh/hoàng hôn. |
| `ACT-11` | **Cultural Experiences** (Trải nghiệm văn hóa bản địa) | `LOW` | Tôn trọng văn hóa cộng đồng địa phương, hướng dẫn viên am hiểu bản địa. |
| `ACT-12` | **Farm Experience** (Trải nghiệm nông trại) | `LOW` | Phù hợp gia đình/trẻ em (trẻ em dưới tuổi quy định bắt buộc có người giám hộ đi kèm). |
| `ACT-13` | **Cloud Hunting / Sunrise & Sunset** (Săn mây, đón bình minh) | `MODERATE` – `HIGH` | Cảnh báo nhiệt độ thấp, sương mù, đường đèo dốc và phương án hủy/đổi lịch khi thời tiết nguy hiểm. |

### 1.3. Ranh giới Phạm vi & Các Hạng mục Loại trừ Rõ ràng (`Rule 01-product-scope.md`)
- **Trong phạm vi cam kết (In-Scope)**:
  - **Phase 1 (P0 — MVP)**: Toàn bộ luồng khám phá công khai, tìm kiếm/lọc/sắp xếp, chi tiết tour & điều kiện an toàn, đăng ký/đăng nhập & RBAC 6 vai trò, lịch khởi hành & giữ chỗ nguyên tử (`inventory_holds`), đặt tour & snapshot giá VND (`BIGINT`), trang cá nhân khách hàng (`/my-bookings`, `/favorites`, `/profile`), trang quản trị (`/admin`) và CMS cơ bản.
  - **Phase 2 (P0/P1 — Production Readiness)**: Cổng thanh toán trực tuyến/QR qua Sandbox + xác minh chữ ký Webhook HMAC, đối soát thanh toán muộn (`EXCEPTION_RECONCILE`), luồng hủy tour & hoàn tiền theo snapshot chính sách, mã giảm giá (`coupons`), đánh giá xác thực (`reviews`), bản đồ tương tác đã xác minh (`Leaflet/OSM`), thông báo qua `outbox_events`, ticket hỗ trợ và báo cáo xuất CSV/Excel.
  - **Phase 3 (P2 — Partner Marketplace)**: Cổng đối tác (`/partner`) với cô lập dữ liệu Multi-Tenant (`partner_id`), luồng duyệt hồ sơ pháp lý & duyệt tour, bảng đối soát hoa hồng (`partner_settlements`).
- **Ngoài phạm vi cam kết MVP (Explicit Exclusions — P3 Ecosystem)**:
  - Đặt vé phương tiện độc lập (vé xe khách, tàu hỏa, máy bay), đặt phòng khách sạn rời, thuê xe tự lái, AI Travel Assistant, ứng dụng di động原生 (Native Mobile App).
  - Các hạng mục P3 chỉ được thiết kế sẵn điểm nối kiến trúc (**Adapter Interface & Feature Flag** `FF_ECOSYSTEM_*` mặc định `false`), tuyệt đối không tạo nút bấm rỗng hoặc giao diện giả lập trên sản phẩm vận hành.

---

## 2. Đặc tả 6 Vai trò Hệ thống, Ma trận RBAC & Cô lập Multi-Tenant

### 2.1. Định nghĩa 6 Vai trò Hệ thống (`SRS Section 2`, `Rule 03-security-privacy.md`)

| STT | Mã Vai trò (`Role Code`) | Định danh & Điều kiện Kích hoạt | Quy tắc Cô lập Dữ liệu & Bảo mật Bắt buộc |
| :---: | :--- | :--- | :--- |
| 1 | `GUEST` | Người dùng chưa đăng nhập. | Chỉ truy cập các route công khai (`PAGE-01`..`PAGE-09`, `PAGE-17`..`PAGE-24`) và API đọc danh mục đã `PUBLISHED`. Chặn hoàn toàn thao tác giữ chỗ, thanh toán, lưu yêu thích. |
| 2 | `CUSTOMER` | Khách hàng đã đăng ký tài khoản và xác thực phiên hợp lệ. | **Ownership Enforcement**: Chỉ đọc/hủy/tải vé của đơn hàng có `booking.user_id == actor.user_id`; chỉ sửa hồ sơ và danh sách yêu thích của chính mình; chỉ đánh giá tour khi có đơn hàng thuộc tour đó ở trạng thái `COMPLETED`. |
| 3 | `PARTNER` | Đối tác cung cấp tour đã đăng ký doanh nghiệp và được phê duyệt (`partner.verification_status == 'VERIFIED'`). | **Multi-Tenant Isolation**: Mọi truy vấn đọc/ghi trong `/partner` và `/api/v1/partner/*` bắt buộc lọc theo `resource.partner_id == actor.partner_id`. Không được tự xuất bản tour có rủi ro/điều kiện an toàn khi chưa qua `ADMIN` duyệt (`status = 'PENDING_REVIEW'`). |
| 4 | `STAFF` | Nhân viên vận hành & chăm sóc khách hàng nội bộ. | Xử lý `support_tickets`, xác nhận đơn thanh toán chuyển khoản/ngoại lệ (`EXCEPTION_RECONCILE`), thẩm định yêu cầu hủy tour và đề xuất/duyệt hoàn tiền trong hạn mức được cấp. Không được sửa quyền hạn, cấu hình hệ thống hay xóa `audit_logs`. |
| 5 | `ADMIN` | Quản trị viên vận hành toàn hệ thống. | **Bắt buộc bật MFA (TOTP)** mới được cấp phiên truy cập `/admin` và `/api/v1/admin/*`. Toàn quyền quản lý Catalog, Departures, Bookings, Refunds, Customers, Partners, Coupons, CMS, Reports. Mọi thao tác ghi đều sinh bản ghi `audit_logs`. |
| 6 | `SUPER_ADMIN` | Quản trị viên tối cao phụ trách bảo mật & cấu hình hệ thống. | **Bắt buộc bật MFA (TOTP)**. Quản lý tài khoản `ADMIN`/`STAFF`, ma trận `roles`/`permissions`, cấu hình tham số hệ thống, phê duyệt thao tác nhạy cảm và tra cứu `audit_logs` toàn hệ thống (không ai có quyền sửa/xóa `audit_logs`). |

### 2.2. Ma trận Phân quyền Chi tiết theo Tài nguyên & Thao tác (Deny-by-Default RBAC + ABAC Matrix)

> **Quy tắc đánh giá quyền tại Server**:  
> `Allow(actor, action, resource) = HasRolePermission(actor.roles, action) AND CheckOwnership(actor, resource) AND CheckTenant(actor, resource) AND CheckMFA(actor)`  
> Nếu bất kỳ điều kiện nào trả về `false`, hệ thống từ chối ngay lập tức (`401 Unauthorized` nếu chưa đăng nhập, `403 Forbidden` nếu không đủ quyền, hoặc `404 Not Found` khi ẩn sự tồn tại của tài nguyên cross-tenant).

| Nhóm Tài nguyên (Resource) | Thao tác (Action / Permission Code) | `GUEST` | `CUSTOMER` | `PARTNER` | `STAFF` | `ADMIN` | `SUPER_ADMIN` | Ràng buộc ABAC / Ownership / Tenant |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Catalog: Tours, Destinations, Activities** | `catalog:read_published` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Chỉ bản ghi `status = 'PUBLISHED'` & đối tác `VERIFIED`. |
| **Catalog: Tour Management** | `catalog:create_draft` / `catalog:update` | ❌ | ❌ | ✅ (Own) | ❌ | ✅ (All) | ✅ (All) | `PARTNER`: `tour.partner_id == actor.partner_id`; sửa xong chuyển về `PENDING_REVIEW`. |
| **Catalog: Tour Approval & Publish** | `catalog:approve_publish` | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | Kiểm tra đủ `safety_requirements` và `partner.verification_status == 'VERIFIED'`. |
| **Inventory: Departures & Capacity** | `inventory:manage_departures` | ❌ | ❌ | ✅ (Own) | ❌ | ✅ (All) | ✅ (All) | Không cho giảm `max_capacity` xuống thấp hơn `confirmed_seats + active_hold_seats`. |
| **Booking: Hold & Checkout** | `booking:create_hold` / `booking:checkout` | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | Yêu cầu `Idempotency-Key`, kiểm tra tuổi/giám hộ (`INV-08`) và `cutoff_time`. |
| **Booking: Read & Download Ticket** | `booking:read` | ❌ | ✅ (Own) | ✅ (Tenant) | ✅ (All) | ✅ (All) | ✅ (All) | `CUSTOMER`: `user_id == actor.id`; `PARTNER`: `tour.partner_id == actor.partner_id`. |
| **Booking: Request Cancellation** | `booking:request_cancel` | ❌ | ✅ (Own) | ❌ | ✅ | ✅ | ✅ | Tính tiền hoàn dự kiến dựa trên `policy_snapshot_jsonb` đóng băng lúc đặt. |
| **Booking: Reconcile Exception** | `booking:reconcile_exception` | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | Xử lý đơn ở trạng thái `EXCEPTION_RECONCILE` (hoàn tiền hoặc đổi sang lịch còn chỗ). |
| **Payment: Create Intent** | `payment:create_intent` | ❌ | ✅ (Own) | ❌ | ❌ | ❌ | ❌ | Đơn phải đang `PENDING_PAYMENT` và `inventory_hold` còn `ACTIVE`. |
| **Payment: Webhook Ingestion** | `payment:webhook_ingest` | 🌐 (Signed) | ❌ | ❌ | ❌ | ❌ | ❌ | Xác thực bằng chữ ký HMAC-SHA256 trên raw body + `UNIQUE(provider_event_id)`. |
| **Refund: Review & Approve** | `refund:approve` / `refund:process` | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | Ràng buộc `SUM(approved_refunds) <= booking.paid_amount_vnd` (`INV-07`). |
| **Promotion: Coupons** | `promotion:manage_coupons` | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | Quản lý thời hạn, tổng lượt dùng, mức giảm tối đa VND. |
| **Content: CMS (Banners, Blog, FAQ, Policies)** | `cms:manage_content` | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | Sanitize HTML bằng allowlist chặt chẽ trước khi lưu & render chống Stored XSS. |
| **Reviews: Submit Verified Review** | `review:create` | ❌ | ✅ (Own) | ❌ | ❌ | ❌ | ❌ | Chỉ cho phép khi `booking.user_id == actor.id` và `booking.status == 'COMPLETED'`. |
| **Reviews: Reply / Moderate** | `review:reply` / `review:moderate` | ❌ | ❌ | ✅ (Reply Own) | ✅ (Mod) | ✅ (Mod) | ✅ (Mod) | `PARTNER` chỉ phản hồi review của tour thuộc `actor.partner_id`. |
| **Support: Tickets** | `support:create` / `support:manage` | ✅ (Public Form) | ✅ (Own) | ✅ (Tenant) | ✅ (All) | ✅ (All) | ✅ (All) | Rate limit theo IP/User chống spam form liên hệ. |
| **Partner: Legal Profile & Settlements** | `partner:manage_profile` / `partner:view_settlements` | ❌ | ❌ | ✅ (Own) | ❌ | ✅ (All) | ✅ (All) | Cô lập tuyệt đối theo `partner_id` (`TC-11`). |
| **Identity: Profile & Privacy Request** | `identity:manage_own_profile` / `identity:delete_request` | ❌ | ✅ (Own) | ✅ (Own) | ✅ (Own) | ✅ (Own) | ✅ (Own) | Yêu cầu xác thực lại mật khẩu trước khi đổi mật khẩu hoặc yêu cầu xóa tài khoản. |
| **Admin: Role/Permission & Audit Logs** | `system:manage_rbac` / `system:read_audit_logs` | ❌ | ❌ | ❌ | ❌ | 🔍 (Read Own/Ops) | ✅ (Full) | Chỉ `SUPER_ADMIN` được cấp/thu hồi role `ADMIN`/`STAFF`; `audit_logs` là append-only. |

---

## 3. Đặc tả 9 Bất biến Nghiệp vụ (`INV-01`..`INV-09`) & Quy tắc An toàn Mục 13 SRS

Hệ thống bắt buộc duy trì **9 bất biến (System Invariants)** ở cả tầng ứng dụng (Use-Case) và tầng cơ sở dữ liệu (PostgreSQL Constraints & Transactions):

### 3.1. `INV-01` — Tiền tệ VND Số nguyên Chính xác & Tính giá Server-Side
- **Quy tắc dữ liệu**: Mọi trường tiền tệ (`base_price_vnd`, `adult_price_vnd`, `child_price_vnd`, `surcharge_vnd`, `discount_amount_vnd`, `total_amount_vnd`, `paid_amount_vnd`, `refund_amount_vnd`) bắt buộc lưu kiểu **`BIGINT`** (đơn vị: Đồng Việt Nam, `1 VND`), tuyệt đối không dùng `FLOAT`, `REAL`, `DOUBLE PRECISION` và không nhận giá từ payload của client.
- **Công thức tính giá chuẩn tại máy chủ (`FR-19`)**:
  $$\text{Subtotal}_{\text{VND}} = (N_{\text{adult}} \times P_{\text{adult\_vnd}}) + (N_{\text{child}} \times P_{\text{child\_vnd}}) + (N_{\text{infant}} \times P_{\text{infant\_vnd}}) + \sum \text{PackageSurcharge}_{\text{vnd}}$$
  $$\text{Discount}_{\text{VND}} = \min\left(\text{Subtotal}_{\text{VND}}, \text{CouponRule}(\text{Subtotal}_{\text{VND}}, \text{max\_discount\_vnd})\right)$$
  $$\text{TotalAmount}_{\text{VND}} = \max\left(0, \text{Subtotal}_{\text{VND}} - \text{Discount}_{\text{VND}}\right)$$
- Nếu tour cho phép đặt cọc (`deposit_allowed = true`, tỷ lệ `deposit_percentage` nguyên từ `10` đến `100`):
  $$\text{AmountDueNow}_{\text{VND}} = \text{ROUND\_HALF\_UP}\left(\frac{\text{TotalAmount}_{\text{VND}} \times \text{deposit\_percentage}}{100}\right)$$

### 3.2. `INV-02` — Chuẩn Thời gian UTC, Múi giờ Hiển thị & Thời điểm Chốt sổ (`Cutoff Time`)
- Toàn bộ thời điểm sự kiện (`created_at`, `expires_at`, `booking_cutoff_at`, `paid_at`) lưu kiểu **`TIMESTAMPTZ`** theo chuẩn **UTC** trong PostgreSQL.
- Tầng hiển thị và báo cáo chuyển đổi nhất quán sang múi giờ **`Asia/Ho_Chi_Minh` (`UTC+7`)**.
- Ngày khởi hành (`start_date`) và ngày kết thúc (`end_date`) của lịch khởi hành lưu kiểu **`DATE` địa phương** tại điểm xuất phát ở Việt Nam để tránh lệch ngày do chuyển đổi múi giờ.
- Không cho phép tạo giữ chỗ mới nếu `NOW() >= tour_departure.booking_cutoff_at` hoặc `tour_departure.status != 'OPEN'`.

### 3.3. `INV-03` — Không Overbooking (`No Overbooking Invariant`)
- Trên mỗi dòng của bảng `tour_departures` (và `tour_package_quotas` nếu gói giới hạn riêng):
  $$\text{confirmed\_seats} \ge 0 \quad \land \quad \text{active\_hold\_seats} \ge 0 \quad \land \quad (\text{confirmed\_seats} + \text{active\_hold\_seats}) \le \text{max\_capacity}$$
- Khi khách đặt $N$ chỗ ($N = N_{\text{adult}} + N_{\text{child}}$, trẻ sơ sinh không chiếm ghế riêng hoặc cấu hình theo `occupies_seat`), hệ thống thực hiện cập nhật có điều kiện nguyên tử trong PostgreSQL transaction:
  ```sql
  UPDATE tour_departures
  SET active_hold_seats = active_hold_seats + $1,
      updated_at = NOW()
  WHERE id = $2
    AND status = 'OPEN'
    AND booking_cutoff_at > NOW()
    AND (confirmed_seats + active_hold_seats + $1) <= max_capacity
  RETURNING id, max_capacity, confirmed_seats, active_hold_seats;
  ```
- Nếu câu lệnh trả về `0 rows`, transaction lập tức `ROLLBACK` và trả về lỗi `409 Conflict (SOLD_OUT)` (`TC-02`, `TC-03`).

### 3.4. `INV-04` — Bất biến Snapshot Giá & Chính sách Đơn hàng (`Immutable Booking Snapshot`)
- Ngay tại thời điểm tạo đơn hàng trong transaction giữ chỗ, hệ thống đóng băng toàn bộ thông tin thương mại và pháp lý vào 2 cột `JSONB` không được phép ghi đè sau khi tạo:
  1. `price_snapshot_jsonb`: Chứa bảng kê chi tiết đơn giá người lớn/trẻ em, phụ phí gói dịch vụ, mã giảm giá áp dụng, tổng tiền trước/sau giảm, số tiền cọc yêu cầu tại thời điểm đặt.
  2. `policy_snapshot_jsonb`: Chứa các bậc hoàn tiền theo số ngày trước ngày khởi hành (ví dụ: hủy trước `>= 7 ngày` hoàn `100%`, `3–6 ngày` hoàn `50%`, `< 3 ngày` hoàn `0%`), điều kiện thời tiết bất khả kháng (`100%` hoàn hoặc đổi lịch), điều kiện độ tuổi và yêu cầu thể lực của tour lúc khách đặt.
- Khi Admin hoặc Partner thay đổi giá tour hoặc chính sách hoàn hủy trên bảng `tours`/`tour_packages`, các đơn hàng đã tạo trước đó giữ nguyên 100% giá trị và quy tắc hoàn tiền theo snapshot (`TC-16`).

### 3.5. `INV-05` — Chống Giao dịch Trùng lặp (`Zero Duplicate Financial Effect`)
- **Tại API Đặt tour / Tạo thanh toán**: Client bắt buộc gửi header `Idempotency-Key` (UUID v4). Server lưu khóa `(user_id, operation, idempotency_key)` kèm `request_fingerprint = SHA256(canonical_payload)`:
  - Nếu gửi trùng `Idempotency-Key` với **cùng** `request_fingerprint`: Trả về nguyên vẹn kết quả đã tạo trước đó (HTTP `200`/`201` idempotent replay) mà không trừ tồn chỗ lần 2 (`TC-13`).
  - Nếu gửi trùng `Idempotency-Key` nhưng **khác** `request_fingerprint`: Từ chối với lỗi `422 Unprocessable Entity (IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_PAYLOAD)`.
- **Tại API Webhook Thanh toán**: Xác minh chữ ký `HMAC-SHA256` trên raw request body, kiểm tra độ lệch timestamp `<= 300 giây`, và chèn `provider_event_id` vào bảng có ràng buộc `UNIQUE(provider_name, provider_event_id)`. Nếu sự kiện đã tồn tại, trả về ngay `200 OK` và bỏ qua xử lý lặp (`TC-06`).

### 3.6. `INV-06` — Xử lý Thanh toán Muộn & Sai lệch Số tiền An toàn (`Late Payment Reconciliation`)
- Khi giữ chỗ (`inventory_holds`) quá thời hạn TTL (`15 phút` mặc định) mà chưa nhận được xác nhận thanh toán, tiến trình thu hồi chỗ hết hạn chuyển `inventory_holds.status = 'EXPIRED'`, `bookings.status = 'EXPIRED'` và giảm `active_hold_seats = active_hold_seats - N` đúng 1 lần duy nhất.
- Nếu cổng thanh toán gửi webhook `SUCCEEDED` tới **sau khi** hold đã `EXPIRED` (`TC-08`), hoặc số tiền/tiền tệ thanh toán thực tế khác với số tiền đơn hàng (`TC-07`):
  - Hệ thống ghi nhận giao dịch thanh toán vào sổ cái (`transactions`), nhưng **tuyệt đối không tự động cộng `confirmed_seats`** để tránh nguy cơ vượt `max_capacity`.
  - Đơn hàng được chuyển sang trạng thái **`EXCEPTION_RECONCILE`**, phát sự kiện cảnh báo ưu tiên cao qua `outbox_events` để `STAFF`/`ADMIN` kiểm tra: (a) cấp chỗ thủ công có kiểm soát nếu lịch vẫn còn chỗ trống, (b) hỗ trợ đổi lịch khởi hành khác, hoặc (c) khởi tạo hoàn tiền `100%` số tiền khách đã nộp.

### 3.7. `INV-07` — Giới hạn Hoàn tiền Lũy kế (`Refund Cap Invariant`)
- Một đơn hàng có thể được hoàn tiền toàn phần hoặc hoàn tiền một phần nhiều đợt, nhưng tổng số tiền hoàn lũy kế ở trạng thái được duyệt/đã xử lý không bao giờ vượt quá tổng số tiền thực tế hệ thống đã thu của đơn hàng đó (`TC-10`):
  $$\sum_{r \in \text{Refunds}(B), \, r.\text{status} \in \{\text{APPROVED}, \text{PROCESSED}\}} r.\text{amount\_vnd} \le B.\text{paid\_amount\_vnd}$$

### 3.8. `INV-08` — Quy tắc An toàn Dịch vụ, Điều kiện Tham gia & Trung thực Thông tin (`SRS Section 13`)
1. **Xác minh Đơn vị Tổ chức (`Organizer Verification`)**: Tour thuộc nhóm mạo hiểm/ngoài trời (`Trekking`, `Hiking`, `Camping`, `Swimming`, `Cloud Hunting`) chỉ được chuyển sang trạng thái `PUBLISHED` khi đối tác tổ chức có `verification_status == 'VERIFIED'`, có thông tin giấy phép lữ hành, phương án cứu hộ, tỷ lệ người hướng dẫn/khách và thông tin bảo hiểm rõ ràng.
2. **Kiểm tra Độ tuổi & Người giám hộ tại Server (`TC-15`)**:
   - Mỗi hành khách trong `booking_guests` phải có ngày sinh (`date_of_birth`) hoặc nhóm tuổi xác định tại ngày khởi hành (`age_at_departure`).
   - Nếu bất kỳ hành khách nào có `age_at_departure < tour.min_age` hoặc `age_at_departure > tour.max_age`: Chặn đặt tour tại server với mã lỗi `422 INELIGIBLE_GUEST_AGE`.
   - Nếu hành khách là người chưa thành niên (`age_at_departure < 18`) trong tour cho phép trẻ em tham gia (`min_age < 18`): Bắt buộc trong cùng đơn hàng phải có ít nhất 1 hành khách người lớn (`age_at_departure >= 18`) đóng vai trò người giám hộ hợp pháp đi kèm và trường `guardian_consent_confirmed = true`, kèm họ tên & số điện thoại người giám hộ. Thiếu điều kiện này, server từ chối tạo đơn với lỗi `422 GUARDIAN_CONSENT_REQUIRED`.
3. **Khai báo Sức khỏe & Cam kết An toàn**: Với tour có `fitness_level` từ `MODERATE` trở lên, khách đặt phải xác nhận rõ điều kiện thể lực và cam kết tuân thủ quy định an toàn của đoàn (`safety_acknowledgement_accepted = true`).
4. **Cơ chế Tạm dừng / Hủy Tour Khẩn cấp do Thời tiết hoặc An toàn (`TC-14`)**: Khi có cảnh báo thời tiết nguy hiểm (bão, lũ quét, sạt lở) hoặc không đủ điều kiện an toàn xuất phát, `ADMIN` có quyền chuyển lịch khởi hành sang `CANCELLED_BY_WEATHER_OR_SAFETY`, tự động khóa mở bán mới, phát thông báo hàng loạt qua `outbox_events` tới toàn bộ khách đã đặt và mở luồng đổi lịch miễn phí hoặc hoàn tiền `100%`.
5. **Cấm Quảng cáo Y tế Sai sự thật & Cấm Dữ liệu Giả**: Không sử dụng thuật ngữ cam kết chữa khỏi bệnh lý y khoa/tâm lý lâm sàng. Không hiển thị giao dịch thành công giả hoặc đánh giá ảo; mọi dữ liệu mẫu trong môi trường thử nghiệm bắt buộc gắn nhãn `[Dữ liệu Demo]`.

### 3.9. `INV-09` — Bảo toàn Giao diện Prototype Gốc (`Visual Golden Reference`)
- Tuyệt đối không chỉnh sửa, ghi đè hoặc xóa `index.html`, `index_bottom.html`, `styles.css`, `background.jpg` và `assets/**`.

---

## 4. Đặc tả Chi tiết 23 Phân hệ Nghiệp vụ & 42 Yêu cầu Chức năng (`FR-01`..`FR-42`)

### Phân hệ 01: Authentication (`BM-01` — Module `identity` — `FR-25` — `PAGE-17`, `PAGE-18`)
- **Mục tiêu**: Cung cấp cơ chế đăng ký, đăng nhập, đăng xuất, xác minh email, quên/đặt lại mật khẩu và OAuth Google an toàn.
- **Preconditions**: Người dùng truy cập `/login` hoặc `/register` qua kết nối HTTPS.
- **Business Rules**:
  - Email được chuẩn hóa chữ thường (`lowercase + trim`) và là duy nhất (`UNIQUE`).
  - Mật khẩu tối thiểu 8 ký tự (khuyến nghị 12+), được băm bằng **Argon2id** (hoặc bcrypt cost `>= 12`).
  - Phản hồi tại endpoint đăng nhập và quên mật khẩu không được tiết lộ email đã tồn tại hay chưa (chống Account Enumeration); áp dụng rate limit `5 lần thất bại / 15 phút / IP + Email`.
  - Phiên đăng nhập lưu trong cookie `HttpOnly; Secure; SameSite=Lax`, có cơ chế thu hồi phiên tại server khi đổi mật khẩu hoặc đăng xuất.
- **Postconditions**: Tạo bản ghi `users`, `profiles`, phiên đăng nhập hợp lệ và ghi `audit_logs` (`AUTH_LOGIN_SUCCESS` / `AUTH_LOGIN_FAILED`).
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một khách vãng lai tại `/register` nhập email hợp lệ chưa đăng ký, mật khẩu đạt chuẩn và đồng ý điều khoản dịch vụ, **When** gửi biểu mẫu đăng ký, **Then** hệ thống tạo tài khoản với vai trò mặc định `CUSTOMER`, phát sự kiện gửi email xác minh qua `outbox_events` và trả về `201 Created`.
  - **Given** một người dùng gửi yêu cầu đặt lại mật khẩu cho một email bất kỳ, **When** gọi `POST /api/v1/auth/forgot-password`, **Then** hệ thống luôn trả về cùng một thông điệp thành công chung với thời gian phản hồi đồng nhất, và chỉ tạo token đặt lại mật khẩu có TTL `30 phút` (chỉ dùng 1 lần) nếu email tồn tại.

### Phân hệ 02: Authorization (`BM-02` — Module `identity` — `FR-41`, `NFR-02` — Toàn bộ Pages)
- **Mục tiêu**: Thực thi kiểm soát truy cập Deny-by-Default cho 6 vai trò, kiểm tra quyền sở hữu đối tượng (`Ownership`), cô lập đối tác (`Tenant Isolation`) và bắt buộc MFA cho quản trị viên.
- **Preconditions**: Mọi request đến API hoặc trang bảo vệ đều đi qua `AuthGuard` và `RBACMiddleware` tại server.
- **Business Rules**:
  - Không bao giờ tin tưởng `role`, `user_id` hoặc `partner_id` do client gửi trong body/query nếu không khớp với phiên đã xác thực tại server.
  - Tài khoản có vai trò `ADMIN` hoặc `SUPER_ADMIN` bắt buộc hoàn thành bước xác thực MFA (TOTP) trong phiên trước khi truy cập `/admin` hoặc `/api/v1/admin/*`.
- **Postconditions**: Cho phép thực thi use-case nếu thỏa mãn đầy đủ điều kiện; ngược lại từ chối với `401`/`403` và ghi `audit_logs` (`AUTHZ_DENIED`).
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-11` và `TC-12` (Mục 5).

### Phân hệ 03: User Management & Privacy (`BM-03` — Module `identity` — `FR-26`, `FR-36`, `NFR-08` — `PAGE-16`, `PAGE-26`)
- **Mục tiêu**: Cho phép khách hàng quản lý hồ sơ cá nhân (`/profile`), đổi mật khẩu, quản lý tùy chọn nhận thông báo/tiếp thị, xuất dữ liệu cá nhân và yêu cầu xóa tài khoản; cho phép Admin tra cứu và hỗ trợ khách hàng (`/admin`).
- **Preconditions**: Người dùng đã đăng nhập (`CUSTOMER`+) cho `/profile`; hoặc `ADMIN`/`SUPER_ADMIN` đã xác thực MFA cho `/admin/customers`.
- **Business Rules**:
  - Tách biệt hoàn toàn cờ `marketing_consent` (mặc định `false`, khách chủ động bật/tắt bất kỳ lúc nào) khỏi thông báo giao dịch bắt buộc (vé điện tử, cảnh báo an toàn/thời tiết, biên lai hoàn tiền).
  - Yêu cầu xóa tài khoản (`POST /api/v1/me/delete-request`) phải kiểm tra xem khách còn đơn đặt tour đang hoạt động (`PENDING_PAYMENT`, `PENDING_CONFIRMATION`, `CONFIRMED`, `IN_PROGRESS`, `EXCEPTION_RECONCILE`) hoặc yêu cầu hoàn tiền chưa kết thúc hay không.
- **Postconditions**: Cập nhật `profiles`, ghi nhận lịch sử thay đổi consent và thực thi quy trình ẩn danh hóa PII theo đúng chính sách lưu trữ (xem Mục 7).
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** khách hàng đang đăng nhập tại `/profile`, **When** tắt tùy chọn nhận email khuyến mãi (`marketing_consent = false`) và lưu, **Then** hệ thống cập nhật ngay cờ `marketing_consent = false` kèm dấu thời gian `marketing_consent_updated_at`, nhưng vẫn tiếp tục gửi email xác nhận đặt tour/cảnh báo an toàn khi khách có giao dịch.
  - **Given** khách hàng không còn đơn đặt tour hay hoàn tiền đang xử lý gửi yêu cầu xóa tài khoản và xác nhận mật khẩu hợp lệ, **When** hệ thống xử lý yêu cầu, **Then** phiên đăng nhập bị thu hồi ngay, thông tin định danh cá nhân (PII) trên `users`/`profiles` được ẩn danh hóa sau thời gian ân hạn, trong khi mã đơn hàng và số liệu kế toán VND trong `bookings`/`transactions` vẫn được giữ nguyên toàn vẹn để phục vụ đối soát tài chính.

### Phân hệ 04: Tour Catalog (`BM-04` — Module `catalog` — `FR-01`, `FR-05`, `FR-08`, `FR-11`, `FR-13`, `FR-15`, `FR-33` — `PAGE-01`, `PAGE-03`, `PAGE-04`, `PAGE-26`)
- **Mục tiêu**: Hiển thị danh sách tour nổi bật, danh sách tour dạng Grid/List, trang chi tiết tour (`/tours/[slug]`), lịch trình từng ngày (`tour_itineraries`), gói dịch vụ (`tour_packages`), điều kiện tham gia & an toàn (`safety_requirements`), và gợi ý tour liên quan.
- **Preconditions**: Tour có `status = 'PUBLISHED'` và thuộc đơn vị tổ chức `VERIFIED` (khi hiển thị cho khách công khai).
- **Business Rules**:
  - Mỗi tour hiển thị rõ: tên tour, điểm đến, thời lượng (số ngày/đêm), mức giá khởi điểm bằng **VND** (`base_price_vnd`), điểm đánh giá trung bình thực tế (hoặc nhãn `[Chưa có đánh giá]` / `[Dữ liệu Demo]`), mức độ thể lực (`fitness_level`), độ tuổi cho phép (`min_age` – `max_age`), yêu cầu người giám hộ, thông tin bảo hiểm, tỷ lệ hướng dẫn viên và chính sách hoàn hủy/thời tiết (`FR-11`, Mục 13 SRS).
  - Không hiển thị bất kỳ nội dung nào cam kết chữa bệnh y khoa (`INV-08`).
- **Postconditions**: Trả về dữ liệu tour chuẩn xác từ PostgreSQL (hoặc Edge Cache đã đồng bộ tag invalidation).
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một tour Trekking có `status = 'PUBLISHED'`, `min_age = 14`, `max_age = 60`, `fitness_level = 'HIGH'`, **When** khách truy cập `/tours/[slug]`, **Then** trang hiển thị đầy đủ lịch trình từng ngày, các gói dịch vụ bằng VND, bảng lịch khởi hành còn mở, hộp cảnh báo điều kiện độ tuổi `14–60 tuổi`, yêu cầu người giám hộ cho khách `14–17 tuổi`, thông tin đơn vị tổ chức đã xác minh và chính sách hủy do thời tiết.

### Phân hệ 05: Destination & Interactive Verified Map (`BM-05` — Module `catalog` — `FR-06`, `FR-12`, `FR-34` — `PAGE-02`, `PAGE-05`, `PAGE-06`, `PAGE-26`)
- **Mục tiêu**: Quản lý và hiển thị danh sách điểm đến thiên nhiên Việt Nam (`/destinations`), chi tiết điểm đến (`/destinations/[slug]`, thời điểm lý tưởng, hướng dẫn di chuyển, lưu ý an toàn địa phương) và bản đồ tương tác (`Leaflet/OpenStreetMap`).
- **Preconditions**: Tọa độ địa lý (`latitude`, `longitude`) và điểm dừng chân (POIs) đã được `ADMIN` kiểm duyệt an toàn (`is_safety_verified = true`).
- **Business Rules**:
  - Tuyệt đối không hiển thị trên bản đồ công khai các đường mòn tự phát nguy hiểm hoặc tọa độ chưa qua kiểm chứng an toàn (`Rule 01-product-scope.md`).
- **Postconditions**: Hiển thị thông tin điểm đến, danh sách các tour đang mở tại điểm đến đó và bản đồ POI đã xác minh.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một điểm đến có 3 POI đã xác minh an toàn (`is_safety_verified = true`) và 1 POI chưa xác minh (`is_safety_verified = false`), **When** người dùng mở bản đồ tại `/destinations/[slug]` hoặc `/explore`, **Then** API chỉ trả về đúng 3 POI đã xác minh an toàn kèm thông tin tour liên kết.

### Phân hệ 06: Activities / Experience Categories (`BM-06` — Module `catalog` — `FR-04`, `FR-34` — `PAGE-02`, `PAGE-07`, `PAGE-08`, `PAGE-26`)
- **Mục tiêu**: Phân loại và giới thiệu 13 loại hình trải nghiệm chữa lành & khám phá thiên nhiên tại `/activities` và `/activities/[slug]`.
- **Preconditions**: Danh mục đang ở trạng thái kích hoạt (`is_active = true`).
- **Business Rules**: Một tour có thể gắn với 1 hoặc nhiều danh mục trải nghiệm (`tour_activities`), trong đó có 1 danh mục chính (`is_primary = true`).
- **Postconditions**: Lọc và hiển thị danh sách tour thuộc danh mục trải nghiệm tương ứng kèm hướng dẫn chuẩn bị an toàn của danh mục đó.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** khách truy cập `/activities/healing-tourism`, **When** trang tải xong, **Then** hệ thống hiển thị mô tả loại hình Du lịch chữa lành (không chứa tuyên bố điều trị y khoa) và danh sách các tour `PUBLISHED` thuộc danh mục này có phân trang rõ ràng.

### Phân hệ 07: Search, Filter & Sort (`BM-07` — Module `catalog` — `FR-03`, `FR-09`, `FR-10` — `PAGE-01`, `PAGE-03`, `PAGE-09`)
- **Mục tiêu**: Cung cấp công cụ tìm kiếm đa tiêu chí, bộ lọc nâng cao đồng bộ 2 chiều với URL query params và 6 chế độ sắp xếp.
- **Preconditions**: Người dùng thao tác trên thanh tìm kiếm hoặc bảng bộ lọc tại `/`, `/tours`, `/search`.
- **Business Rules**:
  - **Bộ lọc hỗ trợ (`FR-09`)**: Từ khóa (`q`), Điểm đến (`destination`), Danh mục trải nghiệm (`activity`), Ngày khởi hành (`date_from`, `date_to`), Khoảng giá VND (`min_price_vnd`, `max_price_vnd`), Thời lượng (`duration_days`), Số lượng chỗ trống tối thiểu (`guests`), Mức độ vận động (`fitness_level`), Phù hợp trẻ em (`child_friendly`), Đánh giá tối thiểu (`min_rating`).
  - **6 Chế độ sắp xếp (`FR-10`)**: Phổ biến nhất (`popular`), Giá thấp đến cao (`price_asc`), Giá cao đến thấp (`price_desc`), Đánh giá cao nhất (`rating_desc`), Ngày khởi hành gần nhất (`departure_asc`), Mới nhất (`newest`).
  - Mọi thay đổi bộ lọc/sắp xếp/trang (`page`, `limit <= 50`) được đồng bộ lên URL để hỗ trợ bookmark, chia sẻ liên kết và nút Back/Forward của trình duyệt.
- **Postconditions**: Trả về danh sách tour khớp điều kiện kèm `total_count`, `active_filters` và gợi ý xóa bộ lọc nếu `total_count == 0` (`TC-01`).
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-01` (Mục 5).

### Phân hệ 08: Departure Scheduling (`BM-08` — Module `inventory` — `FR-14` — `PAGE-04`, `PAGE-25`, `PAGE-26`)
- **Mục tiêu**: Quản lý nhiều lịch khởi hành cho mỗi tour (`tour_departures`) với ngày đi, ngày về, số khách tối thiểu/tối đa, giá theo ngày khởi hành, thời điểm khóa đặt chỗ (`booking_cutoff_at`) và trạng thái lịch (`OPEN`, `SOLD_OUT`, `CLOSED`, `CANCELLED_BY_WEATHER_OR_SAFETY`, `COMPLETED`).
- **Preconditions**: Tour đã tồn tại; người tạo lịch là `ADMIN` hoặc `PARTNER` sở hữu tour đó.
- **Business Rules**:
  - `end_date >= start_date`; `min_capacity >= 1`; `max_capacity >= min_capacity`.
  - Khi chỉnh sửa `max_capacity` của một lịch khởi hành đang có khách đặt, hệ thống bắt buộc kiểm tra `new_max_capacity >= confirmed_seats + active_hold_seats`.
- **Postconditions**: Lịch khởi hành hợp lệ được hiển thị trên trang chi tiết tour kèm số chỗ còn lại tham khảo `available_seats = max_capacity - confirmed_seats - active_hold_seats`.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một lịch khởi hành đang có `confirmed_seats = 8` và `active_hold_seats = 2`, **When** Admin cố gắng giảm `max_capacity` xuống `9`, **Then** hệ thống từ chối với lỗi `409 Conflict (CAPACITY_BELOW_COMMITTED_SEATS)` và giữ nguyên `max_capacity` cũ.

### Phân hệ 09: Atomic Inventory & Hold Expiry Engine (`BM-09` — Module `inventory` — `FR-17` — `PAGE-10`, `PAGE-11`)
- **Mục tiêu**: Đảm bảo giữ chỗ nguyên tử có TTL (`15 phút`) trong PostgreSQL, chống oversell tuyệt đối dưới tải đồng thời cao và tự động thu hồi chỗ khi hết hạn.
- **Preconditions**: Lịch khởi hành ở trạng thái `OPEN`, chưa quá `booking_cutoff_at` và số ghế yêu cầu $N \le \text{max\_capacity} - (\text{confirmed\_seats} + \text{active\_hold\_seats})$.
- **Business Rules**:
  - Thực thi hoàn toàn theo bất biến `INV-03`, `INV-05`, `INV-06`.
  - Worker thu hồi hold hết hạn quét các bản ghi `inventory_holds` có `status = 'ACTIVE' AND expires_at <= NOW()`, khóa dòng theo thứ tự cố định (`tour_departures` -> `inventory_holds` -> `bookings`) để tránh deadlock, chuyển `status = 'EXPIRED'` và hoàn trả `active_hold_seats` đúng 1 lần (idempotent).
- **Postconditions**: Tạo bản ghi `inventory_holds` (`ACTIVE`) hoặc thu hồi chỗ hết hạn an toàn.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-02`, `TC-03`, `TC-08` (Mục 5).

### Phân hệ 10: Booking Engine & Order State Machine (`BM-10` — Module `booking` — `FR-16`, `FR-18`, `FR-19`, `FR-20`, `FR-24` — `PAGE-10`, `PAGE-12`)
- **Mục tiêu**: Xử lý quy trình đặt tour đầu-cuối: kiểm tra điều kiện hành khách & người giám hộ (`FR-18`), tính giá VND tại máy chủ & đóng băng snapshot (`FR-19`), khởi tạo đơn hàng cùng giữ chỗ nguyên tử (`FR-16`), quản lý máy trạng thái đơn (`FR-20`) và cấp mã xác nhận/QR vé điện tử khi hoàn tất (`FR-24`).
- **Preconditions**: Khách hàng đã đăng nhập (`CUSTOMER`), chọn lịch khởi hành, gói dịch vụ và cung cấp danh sách hành khách hợp lệ.
- **Business Rules**:
  - Áp dụng nghiêm ngặt `INV-01`, `INV-03`, `INV-04`, `INV-05`, `INV-08`.
  - Mã đơn hàng hiển thị cho khách (`booking_code`, ví dụ `HT-20261129-8F3K9A`) được sinh ngẫu nhiên có entropy cao, không dùng ID tự tăng tuần tự làm cơ chế xác thực.
  - Máy trạng thái đơn hàng (`BookingStatus`): `PENDING_PAYMENT`, `PENDING_CONFIRMATION`, `CONFIRMED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`, `EXPIRED`, `EXCEPTION_RECONCILE`. Mọi bước chuyển trạng thái đều ghi vào `booking_status_history` kèm `actor_id`, `reason`, `created_at`.
- **Postconditions**: Đơn hàng được tạo kèm `price_snapshot_jsonb` và `policy_snapshot_jsonb` bất biến; vé điện tử/QR chỉ được kích hoạt khi `booking.status == 'CONFIRMED'`.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-03`, `TC-13`, `TC-15`, `TC-16` (Mục 5).

### Phân hệ 11: Payment & Webhook Reconciliation (`BM-11` — Module `payment` — `FR-21`, `FR-22` — `PAGE-11`, `PAGE-12`)
- **Mục tiêu**: Hỗ trợ thanh toán toàn bộ hoặc đặt cọc qua QR chuyển khoản / cổng thanh toán trực tuyến (Sandbox), xác minh chữ ký webhook HMAC, chống xử lý lặp và đối soát thanh toán muộn/lệch tiền.
- **Preconditions**: Đơn hàng ở trạng thái `PENDING_PAYMENT` và `inventory_hold` còn hiệu lực (`ACTIVE`, `expires_at > NOW()`).
- **Business Rules**:
  - Trang redirect sau thanh toán chỉ hiển thị trạng thái *"Đang chờ xác minh giao dịch từ hệ thống"*, tuyệt đối không dựa vào query params trên URL redirect của trình duyệt để chuyển đơn sang `CONFIRMED` (`Rule 04-booking-payments.md`).
  - Chỉ xác nhận đơn hàng (`CONFIRMED`) khi nhận được Webhook hợp lệ từ cổng thanh toán (chữ ký HMAC đúng trên raw body, `provider_event_id` chưa xử lý, `currency == 'VND'`, `amount_vnd == expected_amount_vnd`, và `inventory_hold.status == 'ACTIVE'`).
  - Nếu hold đã `EXPIRED` hoặc số tiền không khớp, chuyển đơn sang `EXCEPTION_RECONCILE` (`INV-06`).
- **Postconditions**: Cập nhật `payments`, `transactions`, `bookings`, `inventory_holds`, `tour_departures` trong cùng 1 ACID transaction và đẩy sự kiện thông báo vào `outbox_events`.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-05`, `TC-06`, `TC-07`, `TC-08` (Mục 5).

### Phân hệ 12 & 13: Cancellation & Refund Workflow (`BM-12`, `BM-13` — Module `booking` + `payment` — `FR-23`, Section 13 — `PAGE-14`, `PAGE-26`)
- **Mục tiêu**: Xử lý yêu cầu hủy tour từ phía khách hàng hoặc hủy tour do điều kiện thời tiết/an toàn, tính toán số tiền hoàn theo `policy_snapshot_jsonb`, phê duyệt hoàn tiền theo quyền và giải phóng tồn chỗ chính xác.
- **Preconditions**: Đơn hàng tồn tại ở trạng thái cho phép hủy (`PENDING_PAYMENT`, `PENDING_CONFIRMATION`, `CONFIRMED`, hoặc `EXCEPTION_RECONCILE`).
- **Business Rules**:
  - **Nếu đơn chưa thu tiền (`PENDING_PAYMENT`)**: Khách hủy đơn sẽ chuyển ngay đơn sang `CANCELLED`, chuyển `inventory_holds` sang `RELEASED` và giảm `active_hold_seats` ngay lập tức.
  - **Nếu đơn đã thu tiền (`CONFIRMED` hoặc `EXCEPTION_RECONCILE`)**:
    - Hệ thống đọc `policy_snapshot_jsonb` của đơn hàng và tính khoảng cách thời gian từ thời điểm yêu cầu hủy đến `departure.start_date` để xác định tỷ lệ hoàn tiền theo chính sách đã cam kết lúc đặt (`TC-09`).
    - Nếu lý do hủy là `CANCELLED_BY_WEATHER_OR_SAFETY` do Admin kích hoạt (`TC-14`), tỷ lệ hoàn mặc định là `100%` `paid_amount_vnd` (hoặc khách chọn đổi lịch khởi hành).
    - Tạo bản ghi `refunds` ở trạng thái `REQUESTED` -> `UNDER_REVIEW` -> `STAFF`/`ADMIN` duyệt (`APPROVED`) -> thực hiện hoàn qua cổng/ngân hàng và lưu `provider_refund_ref` (`PROCESSED`).
    - Kiểm tra bất biến `INV-07`: Tổng tiền hoàn lũy kế không bao giờ vượt quá `paid_amount_vnd` (`TC-10`).
    - Giải phóng `confirmed_seats = confirmed_seats - N` đúng 1 lần khi đơn `CONFIRMED` chính thức chuyển sang `CANCELLED`.
- **Postconditions**: Cập nhật trạng thái đơn, hoàn trả ghế về pool tồn chỗ (nếu lịch chưa đóng/chưa khởi hành), ghi nhận bản ghi `refunds`, `audit_logs` và `outbox_events`.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-09`, `TC-10`, `TC-14` (Mục 5).

### Phân hệ 14: Promotion & Voucher Engine (`BM-14` — Module `booking` — `FR-38` — `PAGE-10`, `PAGE-26`)
- **Mục tiêu**: Quản lý và áp dụng mã giảm giá (`coupons`) theo tỷ lệ phần trăm (`PERCENTAGE`) hoặc số tiền VND cố định (`FIXED_VND`).
- **Preconditions**: Mã giảm giá tồn tại, `is_active = true`, nằm trong khoảng `[starts_at, expires_at]`.
- **Business Rules**:
  - Kiểm tra giá trị đơn tối thiểu (`min_order_amount_vnd`), mức giảm tối đa (`max_discount_amount_vnd`), tổng số lượt sử dụng toàn hệ thống (`used_count < max_total_uses`) và số lượt sử dụng trên mỗi khách hàng (`user_used_count < max_uses_per_user`).
  - Khi tạo giữ chỗ/đơn hàng có gắn mã giảm giá, lượt sử dụng được khóa nguyên tử trong cùng transaction để không vượt `max_total_uses`. Nếu đơn bị `EXPIRED` hoặc hủy trước khi thanh toán, lượt dùng coupon được giải phóng lại.
- **Postconditions**: Khoản giảm giá VND được tính chính xác tại server và ghi vào `price_snapshot_jsonb` + `coupon_usages`.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-04` (Mục 5).

### Phân hệ 15: Customer Portal (`BM-15` — Module `booking` + `identity` + `content` — `FR-26`, `FR-27`, `FR-28` — `PAGE-13`..`PAGE-16`)
- **Mục tiêu**: Cung cấp không gian cá nhân cho khách hàng quản lý danh sách đơn đặt tour (`/my-bookings`), chi tiết đơn & tải vé QR (`/my-bookings/[id]`), danh sách tour yêu thích (`/favorites`) và hồ sơ cá nhân (`/profile`).
- **Preconditions**: Khách hàng đã đăng nhập (`CUSTOMER`+).
- **Business Rules**:
  - Mọi truy vấn chi tiết đơn hàng bắt buộc kiểm tra `booking.user_id == session.user_id`.
  - Danh sách yêu thích (`favorites`) có ràng buộc `UNIQUE(user_id, tour_id)`, thao tác thêm/xóa là idempotent.
- **Postconditions**: Hiển thị đúng dữ liệu thuộc sở hữu của khách hàng kèm trạng thái đơn thời gian thực.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** `Customer A` đã đăng nhập và cố truy cập `/my-bookings/{booking_id_cua_Customer_B}`, **When** server xử lý request, **Then** server từ chối truy cập với mã `403 Forbidden` (hoặc `404 Not Found`) và không trả về bất kỳ thông tin nào của `Customer B`.

### Phân hệ 16: Admin Portal (`BM-16` — Module `catalog` + `booking` + `partner` — `FR-32`..`FR-38` — `PAGE-26`)
- **Mục tiêu**: Cung cấp trung tâm quản trị vận hành toàn diện tại `/admin`: Dashboard thống kê thực (`FR-32`), quản lý & kiểm duyệt Tour (`FR-33`), Điểm đến & Danh mục (`FR-34`), Đơn hàng & Hoàn tiền (`FR-35`), Khách hàng (`FR-36`), Đối tác (`FR-37`), Mã khuyến mãi (`FR-38`).
- **Preconditions**: Người dùng có vai trò `ADMIN`, `SUPER_ADMIN` (hoặc `STAFF` theo phân quyền con) và đã xác thực MFA.
- **Business Rules**:
  - Toàn bộ số liệu trên Dashboard (tổng doanh thu VND thực thu, tổng tiền hoàn, số đơn theo trạng thái, tỷ lệ lấp đầy chỗ của lịch khởi hành) được tổng hợp trực tiếp từ bảng dữ liệu thật trong PostgreSQL, không hardcode số liệu giả.
  - Mọi thao tác phê duyệt tour, hủy lịch khởi hành do thời tiết, xử lý đơn `EXCEPTION_RECONCILE`, duyệt hoàn tiền đều bắt buộc nhập lý do (`reason`) và ghi vào `audit_logs`.
- **Postconditions**: Dữ liệu nghiệp vụ được cập nhật nhất quán, xóa cache tag liên quan của trang công khai và lưu vết kiểm toán đầy đủ.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-10`, `TC-12`, `TC-14`, `TC-16` (Mục 5).

### Phân hệ 17: Partner Marketplace Portal (`BM-17` — Module `partner` — `FR-37`, `FR-42` — `PAGE-25`)
- **Mục tiêu**: Cung cấp cổng đối tác (`/partner`) cho phép doanh nghiệp lữ hành cập nhật hồ sơ pháp lý & chứng nhận an toàn, đăng tour chờ Admin duyệt, quản lý lịch khởi hành/sức chứa/đơn hàng thuộc phạm vi tenant của mình, phản hồi đánh giá và theo dõi kỳ đối soát hoa hồng (`partner_settlements`).
- **Preconditions**: Người dùng có vai trò `PARTNER` gắn với `partner_id` xác định.
- **Business Rules**:
  - Cô lập dữ liệu Multi-Tenant nghiêm ngặt tại tầng Repository/Use-Case (`WHERE partner_id = :actor_partner_id`).
  - Khi `PARTNER` tạo tour mới hoặc chỉnh sửa thông tin điều kiện an toàn/độ tuổi của tour đang mở, tour tự động chuyển sang trạng thái `PENDING_REVIEW` chờ `ADMIN` thẩm định trước khi hiển thị công khai.
  - Công thức đối soát kỳ thanh toán đối tác (`partner_settlements`):
    $$\text{NetPayable}_{\text{VND}} = \text{GrossCompletedRevenue}_{\text{VND}} - \text{PlatformCommission}_{\text{VND}} - \text{PartnerBearableRefunds}_{\text{VND}}$$
- **Postconditions**: Đảm bảo đối tác vận hành độc lập trong phạm vi tenant mà không thể đọc hoặc sửa dữ liệu của đối tác khác (`TC-11`).
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-11` (Mục 5).

### Phân hệ 18: Content Management System (CMS) & SEO (`BM-18` — Module `content` — `FR-02`, `FR-07`, `FR-39`, `NFR-03` — `PAGE-01`, `PAGE-19`..`PAGE-24`, `PAGE-26`)
- **Mục tiêu**: Quản lý Hero Banner, câu chuyện nổi bật trang chủ, Cẩm nang du lịch (`/blog`, `/blog/[slug]`), Giới thiệu (`/about`), Liên hệ (`/contact`), Câu hỏi thường gặp (`/faq`), Chính sách (`/policies`) và cấu hình SEO (title, meta description, canonical, Open Graph, `sitemap.xml`, `robots.txt`).
- **Preconditions**: Quyền `ADMIN`/`SUPER_ADMIN` khi tạo/sửa nội dung; công khai cho `GUEST`+ khi đọc các bài viết đã `PUBLISHED`.
- **Business Rules**:
  - Nội dung Rich Text / Markdown từ CMS bắt buộc được làm sạch (HTML Sanitization bằng allowlist thẻ an toàn, loại bỏ hoàn toàn `<script>`, `onload`, `onerror`, `javascript:` URLs) trước khi lưu và khi hiển thị để chống Stored XSS (`Rule 03-security-privacy.md`).
  - Các route riêng tư (`/checkout`, `/payment`, `/booking-confirmation`, `/my-bookings`, `/profile`, `/favorites`, `/partner`, `/admin`) bắt buộc gắn thẻ `X-Robots-Tag: noindex, nofollow` và bị loại khỏi `sitemap.xml`.
- **Postconditions**: Nội dung hiển thị chuẩn SEO, an toàn trước XSS và đồng bộ với cache công khai.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một Admin nhập nội dung bài viết blog có chứa chuỗi `<img src=x onerror=alert(1)>` hoặc `<script>fetch(...)</script>`, **When** lưu và hiển thị bài viết tại `/blog/[slug]`, **Then** bộ lọc sanitizer loại bỏ toàn bộ mã độc thực thi, trang hiển thị văn bản an toàn và không kích hoạt bất kỳ script nào.

### Phân hệ 19: Transactional Outbox Notifications (`BM-19` — Module `support` — `FR-30` — Toàn hệ thống)
- **Mục tiêu**: Phát thông báo In-app (`/api/v1/me/notifications`) và gửi Email giao dịch (xác nhận giữ chỗ, thanh toán thành công + vé QR, cảnh báo thay đổi lịch/thời tiết, thông báo hoàn tiền) một cách bền vững sau khi DB transaction đã `COMMIT`.
- **Preconditions**: Một sự kiện nghiệp vụ quan trọng vừa được `COMMIT` thành công cùng bản ghi trong bảng `outbox_events`.
- **Business Rules**:
  - Không gọi trực tiếp SMTP/Email API đồng bộ bên trong DB transaction đặt tour hoặc xử lý webhook.
  - Outbox Worker đọc các bản ghi `outbox_events` có `status = 'PENDING' AND next_attempt_at <= NOW()`, gửi qua Email Adapter với khóa chống trùng lặp `deduplication_key` (ví dụ `BOOKING_CONFIRMED:{booking_id}`), áp dụng cơ chế thử lại **Exponential Backoff + Full Jitter** tối đa `5 lần`; nếu vẫn lỗi thì chuyển sang `DEAD_LETTER` và phát cảnh báo vận hành.
- **Postconditions**: Khách hàng nhận đúng 1 thông báo/email cho mỗi sự kiện nghiệp vụ mà không làm chậm giao dịch chính.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một đơn đặt tour vừa được xác nhận thanh toán thành công qua webhook, **When** transaction DB `COMMIT`, **Then** một bản ghi `outbox_events` (`event_type = 'BOOKING_CONFIRMED'`) được tạo nguyên tử cùng lúc và Outbox Worker gửi email vé điện tử đúng 1 lần ngay cả khi worker bị khởi động lại giữa chừng.

### Phân hệ 20: Verified Reviews & Ratings (`BM-20` — Module `content` — `FR-29` — `PAGE-04`, `PAGE-14`, `PAGE-25`, `PAGE-26`)
- **Mục tiêu**: Cho phép khách hàng đã thực sự tham gia và hoàn thành tour gửi đánh giá 1–5 sao, nhận xét và hình ảnh thực tế; cho phép đối tác phản hồi và Admin kiểm duyệt.
- **Preconditions**: Khách hàng có đơn hàng thuộc tour đó ở trạng thái `booking.status == 'COMPLETED'` và chưa từng đánh giá cho `booking_id` đó (`UNIQUE(booking_id)`).
- **Business Rules**:
  - Chặn hoàn toàn việc gửi đánh giá nếu người dùng chưa đặt tour hoặc đơn hàng mới ở trạng thái `PENDING_PAYMENT`/`CONFIRMED`/`CANCELLED` (`Rule 01-product-scope.md`).
  - Hình ảnh tải lên kèm đánh giá phải kiểm tra magic bytes (chỉ nhận `image/jpeg`, `image/png`, `image/webp`, `image/avif`), giới hạn dung lượng `<= 5 MB/ảnh`, đổi tên tệp sang UUID ngẫu nhiên và loại bỏ metadata EXIF nhạy cảm (như tọa độ GPS nhà riêng).
  - Điểm đánh giá trung bình (`rating_avg`) và tổng số đánh giá (`review_count`) của tour chỉ tính từ các bản ghi `reviews` đã xác thực và ở trạng thái `PUBLISHED`.
- **Postconditions**: Lưu đánh giá xác thực, cập nhật điểm trung bình của tour và thông báo cho Partner/Admin.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một khách hàng có đơn đặt tour ở trạng thái `CONFIRMED` nhưng chuyến đi chưa diễn ra (`status != 'COMPLETED'`), **When** gửi request `POST /api/v1/tours/{slug}/reviews`, **Then** server từ chối với mã lỗi `403 Forbidden (REVIEW_REQUIRES_COMPLETED_BOOKING)`.

### Phân hệ 21: Customer Support & Ticket Operations (`BM-21` — Module `support` — `FR-31` — `PAGE-21`, `PAGE-23`, `PAGE-26`)
- **Mục tiêu**: Tiếp nhận yêu cầu tư vấn/hỗ trợ từ trang Liên hệ (`/contact`) hoặc từ chi tiết đơn hàng (`/my-bookings/[id]`), tạo mã phiếu hỗ trợ (`support_tickets`) và cho phép `STAFF`/`ADMIN` phân công, phản hồi, theo dõi trạng thái (`OPEN`, `IN_PROGRESS`, `WAITING_CUSTOMER`, `RESOLVED`, `CLOSED`).
- **Preconditions**: Người dùng gửi biểu mẫu hợp lệ; áp dụng rate limit chống spam.
- **Business Rules**: Phiếu hỗ trợ gắn với `booking_id` (nếu có) giúp nhân viên tra cứu nhanh trạng thái giữ chỗ/thanh toán/hoàn tiền của đơn liên quan.
- **Postconditions**: Tạo bản ghi `support_tickets`, gửi xác nhận đã tiếp nhận qua `outbox_events`.
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một khách hàng gặp sự cố thanh toán muộn gửi yêu cầu hỗ trợ kèm `booking_code`, **When** `STAFF` mở ticket trên `/admin`, **Then** hệ thống hiển thị đầy đủ lịch sử trạng thái đơn, trạng thái giữ chỗ và các giao dịch webhook liên quan để nhân viên xử lý đối soát.

### Phân hệ 22: Reporting & Financial Export (`BM-22` — Module `booking` + `payment` + `partner` — `FR-32`, `FR-40` — `PAGE-25`, `PAGE-26`)
- **Mục tiêu**: Cung cấp báo cáo doanh thu, lượng đơn đặt tour, tỷ lệ lấp đầy lịch khởi hành, tổng tiền hoàn, công nợ đối soát đối tác theo khoảng thời gian và xuất tệp CSV/Excel theo quyền.
- **Preconditions**: Người dùng là `ADMIN`/`SUPER_ADMIN` (toàn hệ thống) hoặc `PARTNER` (chỉ dữ liệu thuộc `actor.partner_id`).
- **Business Rules**:
  - Mọi số liệu tiền tệ trong báo cáo xuất ra là số nguyên **VND** khớp 100% với sổ cái giao dịch (`transactions`, `bookings`, `refunds`).
  - Chống lỗ hổng **CSV Formula Injection**: Khi xuất CSV/Excel, mọi trường chuỗi do người dùng nhập bắt đầu bằng `=`, `+`, `-`, `@`, `\t`, `\r` đều phải được escape an toàn.
  - Giới hạn phạm vi thời gian truy vấn mỗi lần xuất báo cáo (tối đa `366 ngày` hoặc phân trang/stream) để không gây nghẽn bộ nhớ và kết nối DB.
- **Postconditions**: Trả về dữ liệu biểu đồ/bảng thống kê hoặc file báo cáo chuẩn xác và ghi nhận thao tác xuất dữ liệu vào `audit_logs` (`REPORT_EXPORTED`).
- **Acceptance Criteria (`Given/When/Then`)**:
  - **Given** một `ADMIN` đã xác thực MFA chọn xuất báo cáo doanh thu tháng 11/2026 ra CSV, **When** gọi `GET /api/v1/admin/reports/export?from=2026-11-01&to=2026-11-30`, **Then** hệ thống trả về tệp CSV chứa các dòng giao dịch khớp chính xác với tổng `paid_amount_vnd` và `refunded_amount_vnd` trong DB, đã escape ký tự công thức nguy hiểm, và ghi 1 bản ghi `REPORT_EXPORTED` vào `audit_logs`.

### Phân hệ 23: Immutable Audit Logging (`BM-23` — Module `identity` Cross-Cutting — `FR-41` — `PAGE-26`)
- **Mục tiêu**: Lưu vết kiểm toán bất biến cho toàn bộ thao tác nhạy cảm: đăng nhập/MFA, thay đổi quyền hạn, duyệt/hủy tour, thay đổi giá/sức chứa, xác nhận/hủy đơn, xử lý `EXCEPTION_RECONCILE`, duyệt hoàn tiền, xuất báo cáo, yêu cầu xóa dữ liệu cá nhân và các lần truy cập trái phép (`401`/`403`).
- **Preconditions**: Kích hoạt tự động ở tầng Application/Use-Case cho mọi sự kiện thuộc danh mục kiểm toán.
- **Business Rules**:
  - Mỗi bản ghi `audit_logs` chứa: `id`, `correlation_id`, `actor_user_id`, `actor_role`, `actor_ip_hash` (hoặc IP đã kiểm soát quyền đọc), `action`, `target_entity_type`, `target_entity_id`, `before_state_jsonb` (đã redact secret/PII nhạy cảm), `after_state_jsonb`, `reason`, `created_at` (UTC).
  - Bảng `audit_logs` là **Append-Only**: Không có bất kỳ API hay chức năng nào trên giao diện cho phép `UPDATE` hoặc `DELETE` bản ghi trong `audit_logs`.
- **Postconditions**: Bản ghi kiểm toán được lưu bền vững trong cùng DB transaction với thao tác nghiệp vụ.
- **Acceptance Criteria (`Given/When/Then`)**: Xem chi tiết tại `TC-11`, `TC-12` (Mục 5).

---

## 5. Đặc tả `Given/When/Then` cho 16 Kịch bản Kiểm thử Bắt buộc (`TC-01`..`TC-16`)

Bảng dưới đây đặc tả chi tiết tiêu chí nghiệm thu `Given/When/Then` cho toàn bộ **16 kịch bản bắt buộc trong Mục 18 `SRS.docx`**, làm cơ sở trực tiếp cho `TASK-0502` (QA Test Plan) và `TASK-0801` (Integration & Concurrency Test Suite):

| Mã TC | Tên Kịch bản (SRS Sec 18) |FR Liên quan | Đặc tả Tiêu chí Nghiệm thu (`Given / When / Then`) & Kỳ vọng Hệ thống |
| :---: | :--- | :---: | :--- |
| **`TC-01`** | **Khách tìm kiếm tour không tồn tại** | `FR-03`, `FR-08`, `FR-09`, `NFR-07` | **Given** hệ thống có danh mục tour đang hoạt động nhưng không có tour nào khớp từ khóa `"Sao Hỏa Retreat"` hoặc bộ lọc giá `< 10.000 VND`,<br/>**When** người dùng gửi truy vấn tìm kiếm tại `/tours` hoặc `/search` (`GET /api/v1/tours?q=Sao+Hoa+Retreat`),<br/>**Then** server trả về HTTP `200 OK` với `items: []`, `total: 0` (không báo lỗi `500` hay `404`), giao diện hiển thị trạng thái **Empty State** rõ ràng kèm danh sách bộ lọc đang bật và nút *"Đặt lại bộ lọc"* hoạt động ngay. |
| **`TC-02`** | **Lịch khởi hành hết chỗ (`Sold Out`)** | `FR-14`, `FR-17` | **Given** lịch khởi hành `DEP-01` có `max_capacity = 10`, `confirmed_seats = 8`, `active_hold_seats = 2` (số chỗ còn lại `= 0`),<br/>**When** khách hàng xem trang chi tiết tour hoặc gửi yêu cầu giữ `1` chỗ (`POST /api/v1/bookings/holds`),<br/>**Then** giao diện hiển thị nhãn `Hết chỗ (Sold Out)` và vô hiệu hóa nút đặt cho lịch đó; nếu gọi thẳng API thì server từ chối với HTTP `409 Conflict` (`error_code = 'DEPARTURE_SOLD_OUT'`), không tạo bản ghi `inventory_holds` hay `bookings`, và giữ nguyên `confirmed_seats + active_hold_seats == 10`. |
| **`TC-03`** | **Hai khách đặt cùng một chỗ cuối cùng tại cùng thời điểm (`Last-Seat Race`)** | `FR-14`, `FR-16`, `FR-17` | **Given** lịch khởi hành `DEP-02` có `max_capacity = 10`, `confirmed_seats = 9`, `active_hold_seats = 0` (chỉ còn đúng `1` chỗ trống duy nhất),<br/>**When** `Customer A` và `Customer B` gửi đồng thời 2 request `POST /api/v1/bookings/holds` (mỗi người đặt `1` chỗ) tại cùng một thời điểm,<br/>**Then** PostgreSQL tuần tự hóa cập nhật dòng `DEP-02`: đúng **1 request** thành công nhận HTTP `201 Created` (`active_hold_seats` tăng lên `1`), và **1 request** còn lại nhận HTTP `409 Conflict (DEPARTURE_SOLD_OUT)`; tuyệt đối không xảy ra overbooking (`confirmed_seats + active_hold_seats == 10 <= max_capacity`). |
| **`TC-04`** | **Mã giảm giá không hợp lệ, hết hạn hoặc hết lượt dùng** | `FR-19`, `FR-38` | **Given** mã giảm giá `HEAL50` đã hết hạn (`expires_at < NOW()`), hoặc đã đạt `used_count == max_total_uses`, hoặc tổng đơn chưa đạt `min_order_amount_vnd`,<br/>**When** khách hàng áp dụng mã `HEAL50` tại bước báo giá hoặc tạo đơn (`/checkout`),<br/>**Then** server từ chối mã giảm giá với HTTP `422 Unprocessable Entity` kèm mã lỗi cụ thể (`COUPON_EXPIRED` / `COUPON_USAGE_LIMIT_REACHED` / `COUPON_MIN_ORDER_NOT_MET`), giữ nguyên giá gốc của đơn và không làm mất dữ liệu hành khách đã nhập trên form. |
| **`TC-05`** | **Thanh toán thất bại (`Payment Failure & Safe Retry`)** | `FR-20`, `FR-21`, `FR-22` | **Given** đơn hàng `BK-05` đang ở trạng thái `PENDING_PAYMENT` với `inventory_hold` còn hiệu lực (`expires_at > NOW()`) và phiên thanh toán lần 1 bị cổng thanh toán trả về trạng thái `FAILED` (do khách hủy hoặc thẻ không đủ số dư),<br/>**When** hệ thống nhận kết quả `FAILED`,<br/>**Then** bản ghi `payments` lần 1 chuyển sang `FAILED`, nhưng đơn hàng `BK-05` vẫn giữ trạng thái `PENDING_PAYMENT` và `inventory_hold` vẫn `ACTIVE` trong thời gian TTL còn lại để khách có thể bấm *"Thử thanh toán lại"* an toàn mà không bị mất chỗ giữ hoặc bị trừ chỗ 2 lần. |
| **`TC-06`** | **Webhook thanh toán bị gửi lặp nhiều lần (`Duplicate Webhook Idempotency`)** | `FR-22`, `NFR-02` | **Given** cổng thanh toán gửi webhook xác nhận thành công có `provider_event_id = 'EVT-999'` và chữ ký HMAC hợp lệ cho đơn hàng `BK-06` (`2.500.000 VND`),<br/>**When** cổng thanh toán gửi lặp lại chính webhook `EVT-999` đó thêm 3 lần nữa do timeout mạng,<br/>**Then** lần đầu tiên hệ thống chuyển `BK-06` sang `CONFIRMED`, chuyển `active_hold_seats` sang `confirmed_seats` đúng 1 lần và ghi `paid_amount_vnd = 2500000`; cả 3 lần gọi lặp tiếp theo đều bị chặn bởi `UNIQUE(provider_name, provider_event_id)`, trả về ngay HTTP `200 OK` mà không cộng dồn `confirmed_seats`, không nhân đôi `paid_amount_vnd` và không gửi thêm email trùng lặp. |
| **`TC-07`** | **Số tiền hoặc tiền tệ trong Webhook không khớp đơn hàng (`Amount Mismatch`)** | `FR-19`, `FR-22` | **Given** đơn hàng `BK-07` có số tiền cần thanh toán theo snapshot là `3.200.000 VND`,<br/>**When** hệ thống nhận được webhook có chữ ký HMAC hợp lệ nhưng `amount = 320.000 VND` (hoặc `currency != 'VND'`),<br/>**Then** hệ thống **từ chối** chuyển đơn sang `CONFIRMED`, không chuyển ghế sang `confirmed_seats`, ghi nhận trạng thái đơn là `EXCEPTION_RECONCILE` kèm lý do `PAYMENT_AMOUNT_MISMATCH`, tạo bản ghi `audit_logs` và phát cảnh báo khẩn qua `outbox_events` cho bộ phận đối soát. |
| **`TC-08`** | **Đơn hết hạn giữ chỗ & Thanh toán muộn (`Hold Expiry & Late Webhook Reconciliation`)** | `FR-17`, `FR-20`, `FR-22` | **Given** đơn hàng `BK-08` giữ `2` chỗ với `expires_at = 10:15:00Z`; đến `10:15:05Z` khách vẫn chưa thanh toán nên Expiry Worker đã chuyển hold sang `EXPIRED`, đơn sang `EXPIRED` và trả lại `2` chỗ về pool (và khách khác đã đặt hết số chỗ này),<br/>**When** đến `10:18:00Z` cổng thanh toán bất ngờ gửi webhook `SUCCEEDED` muộn cho đơn `BK-08`,<br/>**Then** hệ thống ghi nhận khoản tiền thực thu vào sổ cái nhưng **tuyệt đối không tự động cộng `confirmed_seats`** (để bảo toàn bất biến `confirmed_seats + active_hold_seats <= max_capacity`), chuyển đơn `BK-08` sang trạng thái `EXCEPTION_RECONCILE` và thông báo ngay cho `STAFF`/`ADMIN` để thực hiện hoàn tiền `100%` hoặc hỗ trợ khách đổi lịch khởi hành khác. |
| **`TC-09`** | **Khách gửi yêu cầu hủy tour theo Snapshot chính sách** | `FR-20`, `FR-23` | **Given** đơn hàng `BK-09` ở trạng thái `CONFIRMED` với `paid_amount_vnd = 4.000.000 VND` và `policy_snapshot_jsonb` quy định hủy trước `5 ngày` được hoàn `50%` (`2.000.000 VND`),<br/>**When** khách hàng gửi yêu cầu hủy đơn tại thời điểm cách ngày khởi hành `5 ngày` (`POST /api/v1/bookings/{id}/cancel`),<br/>**Then** hệ thống tính số tiền hoàn dự kiến dựa trên `policy_snapshot_jsonb` là `2.000.000 VND`, tạo yêu cầu hoàn tiền `refunds` ở trạng thái `REQUESTED`, ghi lịch sử trạng thái đơn và thông báo cho nhân viên thẩm định duyệt hoàn. |
| **`TC-10`** | **Hoàn tiền một phần hoặc nhiều lần không vượt số tiền đã thu (`Refund Cap`)** | `FR-23`, `FR-35` | **Given** đơn hàng `BK-10` có `paid_amount_vnd = 5.000.000 VND` và đã được duyệt hoàn tiền đợt 1 là `3.000.000 VND` (số dư tối đa còn có thể hoàn `= 2.000.000 VND`),<br/>**When** nhân viên hoặc quản trị viên gửi lệnh duyệt hoàn tiền đợt 2 với số tiền `2.500.000 VND`,<br/>**Then** server chặn thao tác trong DB transaction với HTTP `422 Unprocessable Entity (REFUND_EXCEEDS_PAID_AMOUNT)`, không phát lệnh hoàn tiền vượt trần và bảo toàn bất biến `SUM(approved_refunds) <= paid_amount_vnd`. |
| **`TC-11`** | **Đối tác truy cập hoặc chỉnh sửa dữ liệu của đối tác khác (`Cross-Tenant IDOR`)** | `FR-37`, `FR-41`, `FR-42` | **Given** `Partner A` (`partner_id = 'P-AAA'`) đang đăng nhập hợp lệ và biết ID của tour, lịch khởi hành hoặc đơn hàng thuộc về `Partner B` (`partner_id = 'P-BBB'`),<br/>**When** `Partner A` gửi request đọc hoặc chỉnh sửa tài nguyên của `Partner B` qua `/api/v1/partner/tours/{tour_of_B}` hoặc `/api/v1/partner/bookings/{booking_of_B}`,<br/>**Then** server chặn ngay tại tầng kiểm tra tenant với HTTP `403 Forbidden` (hoặc `404 Not Found`), không tiết lộ hay thay đổi bất kỳ dữ liệu nào của `Partner B` và ghi sự kiện vi phạm `TENANT_ACCESS_VIOLATION` vào `audit_logs`. |
| **`TC-12`** | **Người dùng truy cập trái phép khu vực quản trị `/admin`** | `FR-41`, `NFR-02` | **Given** một người dùng thuộc vai trò `GUEST`, `CUSTOMER` hoặc `PARTNER` (hoặc một `ADMIN` chưa hoàn tất bước xác thực MFA),<br/>**When** cố truy cập trang `/admin` hoặc gọi bất kỳ endpoint `/api/v1/admin/*`,<br/>**Then** hệ thống từ chối ngay tại middleware server với HTTP `401 Unauthorized` (nếu chưa đăng nhập) hoặc `403 Forbidden` (nếu sai vai trò / thiếu MFA), chuyển hướng an toàn trên UI và ghi bản ghi `UNAUTHORIZED_ADMIN_ACCESS_ATTEMPT` vào `audit_logs`. |
| **`TC-13`** | **Mất kết nối mạng hoặc bấm đúp khi đặt tour (`Double Submit & Network Retry`)** | `FR-16`, `FR-17`, `NFR-07` | **Given** khách hàng điền xong form đặt tour tại `/checkout` và bấm nút *"Đặt tour"* liên tiếp 3 lần (hoặc mạng chập chờn khiến client tự động retry) với cùng `Idempotency-Key` và cùng payload,<br/>**Then** trên UI nút bấm chuyển sang trạng thái loading/disabled ngay từ lần nhấn đầu tiên và dữ liệu form được bảo toàn nếu mất mạng; tại server chỉ có đúng **1 đơn hàng** và **1 bản ghi giữ chỗ** được tạo trong DB, các request trùng lặp nhận lại đúng kết quả của đơn đầu tiên mà không tạo đơn thứ 2 hay trừ tồn chỗ 2 lần. |
| **`TC-14`** | **Tour bị tạm dừng hoặc hủy do điều kiện tổ chức / thời tiết không bảo đảm** | `FR-23`, `FR-30`, `FR-33`, Sec 13 | **Given** lịch khởi hành `DEP-14` có 5 đơn hàng `CONFIRMED` nhưng khu vực điểm đến có cảnh báo bão lũ/sạt lở không đảm bảo an toàn,<br/>**When** `ADMIN` thực hiện lệnh hủy lịch khởi hành do thời tiết (`POST /api/v1/admin/departures/{id}/cancel-safety` kèm lý do),<br/>**Then** hệ thống chuyển `DEP-14.status = 'CANCELLED_BY_WEATHER_OR_SAFETY'`, khóa ngay việc đặt chỗ mới, tự động đẩy thông báo khẩn qua `outbox_events` tới toàn bộ khách của 5 đơn hàng và khởi tạo quy trình hoàn tiền `100%` (hoặc hỗ trợ đổi lịch miễn phí) theo đúng chính sách an toàn Mục 13 SRS. |
| **`TC-15`** | **Khách không đáp ứng điều kiện tham gia / độ tuổi / thiếu xác nhận giám hộ** | `FR-11`, `FR-16`, `FR-18`, Sec 13 | **Given** tour Trekking quy định `min_age = 12`, `max_age = 60` và yêu cầu khách từ `12–17 tuổi` phải có người giám hộ đi kèm (`require_guardian_consent = true`),<br/>**When** khách gửi yêu cầu đặt tour cho hành khách `9 tuổi` (dưới tuổi tối thiểu) HOẶC đặt cho hành khách `15 tuổi` đi một mình mà không có người lớn đi kèm và chưa xác nhận giám hộ,<br/>**Then** server chặn yêu cầu ngay tại bước kiểm tra điều kiện với HTTP `422 Unprocessable Entity` (`INELIGIBLE_GUEST_AGE` hoặc `GUARDIAN_CONSENT_REQUIRED`), nêu rõ lý do an toàn và không tạo giữ chỗ. |
| **`TC-16`** | **Quản trị viên chỉnh sửa giá hoặc chính sách sau khi khách đã đặt (`Snapshot Immutability`)** | `FR-19`, `FR-33`, Sec 15 | **Given** khách hàng đã tạo thành công đơn hàng `BK-16` với giá `2.000.000 VND/khách` và chính sách hủy hoàn `100%` trước 7 ngày,<br/>**When** sau đó `ADMIN` cập nhật giá cơ bản của tour đó lên `2.800.000 VND/khách` và đổi chính sách thành không hoàn tiền,<br/>**Then** các đơn đặt mới áp dụng giá và chính sách mới, nhưng đơn hàng `BK-16` đã đặt trước đó vẫn giữ nguyên 100% tổng tiền `2.000.000 VND` và quyền hoàn `100%` trước 7 ngày từ `price_snapshot_jsonb` và `policy_snapshot_jsonb`. |

---

## 6. Đặc tả 8 Yêu cầu Phi chức năng (`NFR-01`..`NFR-08`)

| Mã NFR | Lĩnh vực | Chỉ tiêu Định lượng & Quy tắc Nghiệm thu Bắt buộc |
| :---: | :--- | :--- |
| **`NFR-01`** | **Hiệu suất & Chịu tải (Performance & Capacity)** | - **Core Web Vitals (p75 mục tiêu)**: `LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`.<br/>- **Mục tiêu thiết kế tải (Staging Benchmark)**: Chịu tải `1.000 CCU` hoạt động đồng thời (`~70–100 RPS`) và thử thách đỉnh `2.000 CCU Spike` (`~140–200 RPS`) với `p95 Read/Search <= 300ms`, `p95 Internal Booking Hold <= 800ms`, tỷ lệ lỗi `5xx/timeout < 0.5%`, `0` overbooking và `0` giao dịch trùng lặp. |
| **`NFR-02`** | **Bảo mật (Security — OWASP ASVS L2)** | - Áp dụng OWASP ASVS Level 2 làm mục tiêu kiểm chứng.<br/>- Deny-by-default RBAC + Ownership + Multi-Tenant Isolation tại server; bắt buộc MFA cho `ADMIN`/`SUPER_ADMIN`.<br/>- Mật khẩu băm Argon2id; Cookie `HttpOnly; Secure; SameSite=Lax`; chống CSRF; Rate Limiting theo tầng.<br/>- Parameterized SQL 100%; HTML Sanitization chống XSS; CSP chặt chẽ (không dùng Tailwind Play CDN lúc runtime), HSTS, `X-Frame-Options: DENY`, CORS allowlist.<br/>- Xác minh chữ ký Webhook HMAC trên raw body; không lưu PAN/CVV; không lộ secret hoặc stack trace. |
| **`NFR-03`** | **Tối ưu Công cụ Tìm kiếm (SEO)** | - Kiến trúc đa trang thực thụ (26 routes) hỗ trợ SSR/ISR, deep-linking, refresh và Back/Forward.<br/>- Metadata động (`title`, `description`, `canonical`, Open Graph), `sitemap.xml`, `robots.txt`.<br/>- Structured Data (`JSON-LD` cho `TouristTrip`, `BreadcrumbList`, `FAQPage`) chỉ phản ánh dữ liệu thật từ DB.<br/>- Chặn lập chỉ mục (`noindex, nofollow`) toàn bộ các trang `/checkout`, `/payment`, `/booking-confirmation`, `/my-bookings`, `/profile`, `/favorites`, `/partner`, `/admin`. |
| **`NFR-04`** | **Khả năng Tiếp cận (Accessibility — WCAG 2.2 AA)** | - Độ tương phản chữ/nền `>= 4.5:1` (văn bản thường) và `>= 3:1` (văn bản lớn/UI component), đặc biệt trên bề mặt kính mờ (`Glassmorphism`).<br/>- Điều hướng bàn phím 100% (`Tab`, `Shift+Tab`, `Enter`, `Escape`), hiển thị rõ vòng `:focus-visible`, bẫy tiêu điểm (Focus Trap) trong Modal/Drawer.<br/>- Mọi ô nhập liệu có `<label>` hiển thị, liên kết thông báo lỗi qua `aria-describedby` và `aria-invalid`, vùng thông báo động dùng `aria-live`.<br/>- Tôn trọng `@media (prefers-reduced-motion: reduce)` và responsive không tràn ngang ở `360px`, `390px`, `768px`, `1024px`, `1440px`. |
| **`NFR-05`** | **Khả năng Mở rộng (Scalability)** | - Kiến trúc Modular Monolith 8 modules không lưu trạng thái phiên trên bộ nhớ cục bộ của process (Stateless Application Tier), cho phép nhân bản ngang (Horizontal Scaling) kết hợp PgBouncer connection pooling.<br/>- Sẵn sàng mở rộng sang Marketplace (Phase 3) và Hệ sinh thái du lịch (Phase 4) qua Adapter Interfaces & Feature Flags. |
| **`NFR-06`** | **Khả năng Bảo trì (Maintainability)** | - TypeScript `strict: true`, kiểm tra schema runtime tại biên bằng Zod.<br/>- Chuẩn hóa phản hồi lỗi theo **RFC 7807 Problem Details for HTTP APIs** kèm `correlation_id`.<br/>- Phân tách rõ 5 lớp (Presentation, Application/Security Boundary, Use-Case, Domain, Persistence/Adapters). |
| **`NFR-07`** | **Độ Tin cậy & Phục hồi (Reliability & DR)** | - Đầy đủ trạng thái giao diện: `loading`, `empty`, `error`, `offline/retry`, `sold-out`, `hold-expired`, `403`, `404`, `500`, `success`; bảo toàn dữ liệu form khi lỗi mạng.<br/>- Mục tiêu đề xuất vận hành: `SLO Availability 99.9%/tháng` cho luồng chính, `RPO <= 15 phút`, `RTO <= 60 phút` được kiểm chứng qua diễn tập Backup & Restore Drill. |
| **`NFR-08`** | **Quyền Riêng tư & Tuân thủ Dữ liệu (Privacy Compliance)** | - Thu thập dữ liệu tối thiểu (Data Minimization), tách biệt consent tiếp thị, hỗ trợ khách hàng xuất và yêu cầu xóa/ẩn danh tài khoản, redact hoàn toàn PII/token khỏi log và hệ thống giám sát. |

---

## 7. Kiểm kê Dữ liệu Cá nhân (PII Inventory), Quản lý Consent & Quy trình Xóa Tài khoản (`FR-26`, `NFR-08`)

### 7.1. Bảng Kiểm kê Dữ liệu Cá nhân (PII Data Inventory — Skill `privacy-compliance`)

| Nhóm Dữ liệu | Trường Dữ liệu Cụ thể (Bảng.Cột) | Mục đích Thu thập | Phân loại Nhạy cảm | Quyền Truy cập (Need-to-Know) | Thời hạn Lưu trữ (Retention) | Phương thức Xóa / Ẩn danh hóa khi Xóa Tài khoản |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| **1. Định danh Tài khoản** | `users.email`, `profiles.full_name`, `profiles.phone_number`, `profiles.avatar_url` | Xác thực tài khoản, gửi vé điện tử, liên hệ khẩn cấp khi đi tour. | **PII Cấp 2 (Medium)** | Chủ tài khoản, `STAFF`/`ADMIN` (khi hỗ trợ đơn). | Trong suốt thời gian tài khoản hoạt động + `30 ngày` ân hạn sau khi yêu cầu xóa. | Ghi đè `email = 'deleted+<uuid>@anonymized.invalid'`, `full_name = 'Anonymized User'`, `phone_number = NULL`, xóa `avatar_url`. |
| **2. Thông tin Bảo mật** | `users.password_hash`, `users.mfa_secret_encrypted` | Xác thực đăng nhập và MFA. | **Bí mật Xác thực (Critical)** | Chỉ tiến trình Auth tại server (không ai đọc được bản rõ). | Xóa ngay khi thu hồi/xóa tài khoản. | Xóa vĩnh viễn (`NULL` / `DELETE` phiên và khóa MFA). |
| **3. Thông tin Hành khách & Giám hộ** | `booking_guests.full_name`, `date_of_birth`, `gender`, `id_document_number_encrypted` (nếu tour yêu cầu mua bảo hiểm), `guardian_name`, `guardian_phone` | Kiểm tra điều kiện độ tuổi/an toàn (`INV-08`), đăng ký bảo hiểm du lịch và danh sách đoàn với kiểm lâm/biên phòng. | **PII Cấp 3 (High — có trẻ vị thành niên)** | Chủ đơn, `PARTNER` tổ chức chuyến đi đó (chỉ thấy đơn thuộc tour của mình trước/trong chuyến đi), `STAFF`/`ADMIN`. | `90 ngày` sau khi chuyến đi `COMPLETED` đối với số giấy tờ bảo hiểm; thông tin tên trên chứng từ gắn với thời hạn lưu trữ kế toán. | Tự động xóa/mã hóa một chiều `id_document_number` sau `90 ngày` kể từ khi kết thúc tour; ẩn danh thông tin liên hệ khi xóa tài khoản. |
| **4. Ghi chú Sức khỏe / Ăn kiêng** | `booking_guests.dietary_notes`, `medical_safety_declaration` | Đảm bảo an toàn thể lực khi đi trekking/hiking và chuẩn bị suất ăn phù hợp. | **Dữ liệu Nhạy cảm (High)** | Chỉ hướng dẫn viên/`PARTNER` phụ trách chuyến đi và `STAFF`/`ADMIN` duyệt an toàn. | Chỉ lưu đến hết `30 ngày` sau khi tour `COMPLETED`. | Tự động xóa trắng (`NULL`) sau `30 ngày` kể từ ngày kết thúc chuyến đi. |
| **5. Dữ liệu Thanh toán** | `payments.provider_ref`, `transactions.masked_account_info` | Đối soát thanh toán và hoàn tiền. (**Tuyệt đối không lưu PAN, CVV, PIN thẻ**). | **Dữ liệu Tài chính (High)** | Chủ đơn, bộ phận đối soát tài chính (`STAFF`/`ADMIN`). | Lưu trữ tối thiểu `10 năm` theo quy định lưu trữ chứng từ kế toán. | Giữ nguyên số tiền VND, mã giao dịch ngân hàng và mã đơn hàng, nhưng ngắt liên kết định danh trực tiếp tới PII đã ẩn danh. |
| **6. Nhật ký Kiểm toán & Kỹ thuật** | `audit_logs.actor_user_id`, `actor_ip_hash` | Điều tra bảo mật, chống gian lận và kiểm toán vận hành. | **Dữ liệu Vận hành (Restricted)** | Chỉ `SUPER_ADMIN` và `ADMIN` được phân quyền đọc. | `1 năm` trên DB nóng + lưu trữ lạnh theo chính sách bảo mật. | Băm địa chỉ IP bằng keyed-hash (`HMAC-SHA256`); không bao giờ ghi mật khẩu, token, số điện thoại hay giấy tờ tùy thân vào log. |

### 7.2. Phân tách Consent Giao dịch và Consent Tiếp thị (`Transactional vs Marketing Consent`)
1. **Thông báo Giao dịch & An toàn Bắt buộc (Contractual / Vital Interest)**:
   - Bao gồm: Email xác minh tài khoản, đặt lại mật khẩu, xác nhận giữ chỗ/thanh toán kèm mã QR vé, thông báo hủy/đổi lịch do cảnh báo thời tiết nguy hiểm (`TC-14`), thông báo kết quả hoàn tiền.
   - Các thông báo này là một phần không tách rời của hợp đồng dịch vụ và an toàn tính mạng du khách nên vẫn được gửi cho các đơn hàng đang hiệu lực ngay cả khi khách tắt nhận tin khuyến mãi.
2. **Thông báo Tiếp thị & Bản tin (Opt-In Marketing Consent)**:
   - Tại màn hình Đăng ký (`/register`) và Hồ sơ (`/profile`), hộp kiểm *"Nhận thông tin ưu đãi và cẩm nang du lịch chữa lành qua email"* **không được tích sẵn (unchecked by default)**.
   - Mỗi lần khách bật/tắt tùy chọn này, hệ thống lưu lại `marketing_consent` (`boolean`), `marketing_consent_updated_at` (`TIMESTAMPTZ`) và `consent_source` vào cơ sở dữ liệu.

### 7.3. Quy trình Xuất Dữ liệu & Xóa / Ẩn danh Tài khoản (`FR-26`, `NFR-08`)
1. **Quy trình Xuất Dữ liệu Cá nhân (`GET /api/v1/me/privacy-export`)**:
   - Khách hàng đã đăng nhập và xác thực lại mật khẩu có thể tải xuống bản trích xuất JSON chứa: thông tin hồ sơ cá nhân, lịch sử consent, danh sách đơn đặt tour, danh sách đánh giá và phiếu hỗ trợ của chính mình (rate limit `3 lần / 24 giờ`).
2. **Quy trình Yêu cầu Xóa Tài khoản (`POST /api/v1/me/delete-request`)**:
   - **Bước 1 — Xác thực & Kiểm tra Ràng buộc**: Yêu cầu nhập lại mật khẩu hiện tại. Hệ thống kiểm tra xem người dùng có bất kỳ đơn hàng nào đang ở trạng thái `PENDING_PAYMENT`, `PENDING_CONFIRMATION`, `CONFIRMED`, `IN_PROGRESS`, `EXCEPTION_RECONCILE` hoặc yêu cầu hoàn tiền đang xử lý (`REQUESTED`, `UNDER_REVIEW`, `APPROVED`) hay không.
   - **Bước 2 — Chặn nếu còn nghĩa vụ dở dang**: Nếu còn đơn đang hoạt động hoặc hoàn tiền chưa tất toán, hệ thống trả về `409 Conflict (ACTIVE_BOOKINGS_OR_REFUNDS_EXIST)` và hướng dẫn khách hoàn tất hoặc hủy chuyến đi trước khi xóa tài khoản.
   - **Bước 3 — Thu hồi Phiên & Kỳ Ân hạn / Ẩn danh hóa**: Nếu không còn đơn hoạt động, hệ thống lập tức thu hồi toàn bộ phiên đăng nhập (`sessions`), hủy kích hoạt tài khoản (`status = 'PENDING_DELETION'`), xóa hoàn toàn khỏi danh sách gửi tin tiếp thị, và thực hiện ẩn danh hóa PII theo bảng Mục 7.1 đồng thời ghi nhận sự kiện `USER_PRIVACY_ERASURE_COMPLETED` vào `audit_logs`.

---

## 8. Phụ lục Bổ sung v1.1 (2026-12-03) — Nâng cấp Navigation, Bộ lọc Tour 2 Cột, Cộng đồng Trải nghiệm & Hướng dẫn viên

### 8.1. Yêu cầu Chức năng Mở rộng (`FR-43`..`FR-46`)
| Mã FR | Phân hệ | Yêu cầu Nghiệp vụ & Quy tắc Bất biến |
| :---: | :--- | :--- |
| **`FR-43`** | **Navigation, User Dropdown & Global Search** | - Cấu trúc Header thống nhất: `Logo | Trang chủ (/) | Điểm đến (/destinations) | Khám phá tour (/tours) | Trải nghiệm (/experiences) | Hướng dẫn viên (/guides) | Ô tìm kiếm | Tài khoản`. Loại bỏ mục "Khám phá" độc lập khỏi Header nhưng giữ route `/explore` hoạt động cho deep-link.<br/>- Nút tài khoản khi đăng nhập gom gọn thành User Profile Dropdown (`[Avatar/Initials] Tên ⌄`) với menu: Điểm đến yêu thích, Đơn của tôi, Hồ sơ cá nhân, Bài viết của tôi, Bài viết đã lưu, Thông báo, Quản trị (RBAC-only), Cổng đối tác (RBAC-only), đường phân cách, Đăng xuất (màu đỏ — gọi API đăng xuất thực tế + xóa React Query/session private cache).<br/>- Ô tìm kiếm luôn hiển thị với debounce + hủy request cũ (`AbortController`), hỗ trợ tiếng Việt có dấu & không dấu, điều hướng `/search?q=...` trả về 4 nhóm kết quả công khai từ DB: `tours`, `destinations`, `guides`, `communityPosts`. |
| **`FR-44`** | **Khám phá Tour 2 Cột (`/tours`)** | - Bố cục 2 cột trên desktop (sidebar bộ lọc bên trái chiếm ~23–27%, sticky; danh sách tour bên phải) và Filter Drawer / Bottom Sheet trên mobile.<br/>- Lọc hoàn toàn bằng nhấn chọn (checkbox, radio, dropdown, date picker) lấy tùy chọn thật từ PostgreSQL qua `GET /api/v1/tours/filter-options/`: Tỉnh thành, Điểm đến, Nơi khởi hành, Loại trải nghiệm (multi-select), Khoảng giá VND cố định, Thời lượng, Độ khó, Ngày khởi hành, Số người, Độ tuổi, Đánh giá, Chỉ còn chỗ, Hướng dẫn viên, Tour nổi bật.<br/>- Filter chips phía trên danh sách, xóa từng điều kiện/xóa tất cả, đồng bộ URL query params, reset pagination khi đổi bộ lọc, phân trang & sắp xếp 100% ở phía server. |
| **`FR-45`** | **Cộng đồng Trải nghiệm (`/experiences`)** | - Social feed chia sẻ bài viết, câu chuyện và nhiều ảnh (kiểm tra MIME/magic bytes & kích thước tối đa qua `apps.content.services.image_bytes`).<br/>- Người dùng đăng nhập: tạo/sửa/xóa bài của mình, xem `/my-posts`, lưu/bỏ lưu (`/saved-posts`), thích/bỏ thích, bình luận/trả lời/sửa/xóa bình luận của mình, chia sẻ link, báo cáo vi phạm, theo dõi/bỏ theo dõi tác giả.<br/>- **Phân tách tuyệt đối với Review Tour đã xác minh (`reviews`)**: Bài viết cộng đồng không tự động gắn nhãn khách đã hoàn thành tour nếu không có booking `COMPLETED` hợp lệ.<br/>- **Quy trình kiểm duyệt (xem `ADR-010`)**: State machine `DRAFT -> PENDING -> PUBLISHED` kèm `REJECTED`, `HIDDEN`, `DELETED`, lý do kiểm duyệt và `AuditLog`. *Lưu ý*: Chính sách mặc định `PENDING` (duyệt trước) là phương án đề xuất trong `ADR-010`, cần người dùng xác nhận nếu muốn chuyển sang duyệt sau (`PUBLISHED` mặc định). |
| **`FR-46`** | **Hướng dẫn viên & Phân công theo Lịch khởi hành (`/guides`, `/guides/:slug`)** | - Danh sách hướng dẫn viên công khai (`/guides`) với bộ lọc khu vực, chuyên môn, loại tour, ngôn ngữ, đánh giá, tình trạng hoạt động; trang hồ sơ chi tiết (`/guides/:slug`) hiển thị chứng chỉ được phép công khai (`is_public=True`), tour đang đảm nhận, lịch dẫn đoàn sắp tới công khai và đánh giá có căn cứ.<br/>- **Quan hệ phân công chuẩn**: `Tour -> TourDeparture -> DepartureGuide -> GuideProfile` với vai trò `LEAD` (Trưởng đoàn), `PRIMARY` (HDV chính), `ASSISTANT` (HDV hỗ trợ).<br/>- Kiểm tra trùng lịch dẫn đoàn, trạng thái hoạt động (`ACTIVE`), phạm vi đối tác (`partner_id`), chứng chỉ an toàn và chống phân công trùng bằng `select_for_update()` + partial `UniqueConstraint` trong PostgreSQL.<br/>- Trang chi tiết tour `/tours/:slug` hiển thị mục **Người dẫn đoàn** tự động cập nhật khi đổi ngày khởi hành; nếu chưa phân công chỉ hiển thị `"Người dẫn đoàn đang được cập nhật"` (không bao giờ điền HDV ngẫu nhiên/giả). |

### 8.2. Quyền Riêng tư & Phân quyền Mở rộng (Community & Guides)
- **Bảo vệ PII Hướng dẫn viên**: Public API (`/api/v1/guides/`, `/api/v1/guides/{slug}/`, `/api/v1/departures/{id}/guides/`) **chỉ** xuất các trường công khai (`display_name`, `slug`, `title`, `bio`, `avatar_url`, `cover_image_url`, `regions`, `languages`, `years_experience`, `completed_trips_count`, `verification_status`, `specialties`, `certifications` có `is_public=True`). Tuyệt đối không xuất giấy tờ cá nhân, số điện thoại cá nhân, email riêng tư hoặc chứng chỉ nội bộ (`is_public=False`).
- **Phân quyền Cộng đồng & HDV**:
  - `GUEST`: chỉ xem bài viết `PUBLISHED`, hồ sơ HDV `ACTIVE` & `is_public=True`. Mọi thao tác ghi đều trả `401/403`.
  - `CUSTOMER`: chỉ sửa/xóa bài viết và bình luận do chính mình tạo (`author_id == actor.id`); nội dung `PENDING`/`REJECTED`/`HIDDEN`/`DELETED` bị loại khỏi feed công khai (tác giả chỉ thấy bài của mình tại `/my-posts`).
  - `PARTNER`: chỉ quản lý và phân công HDV thuộc phạm vi `partner_id` của chính mình cho lịch khởi hành thuộc tour của mình; truy cập chéo tenant trả `403`/`404`.
  - `ADMIN` / `SUPER_ADMIN` (đã xác thực MFA): toàn quyền kiểm duyệt cộng đồng (duyệt, từ chối, ẩn, khôi phục, xử lý báo cáo) và quản lý/xác minh/phân công HDV toàn hệ thống; mọi thao tác ghi đều lưu `AuditLog`.

