# ĐẶC TẢ HỢP ĐỒNG API RESTFUL (`/api/v1/*`) — HEALING TOURISM

> **Mã tài liệu**: `API-HT-0501` | **Phiên bản**: `1.0.0` | **Ngày lập**: `2026-11-29`  
> **Task ID**: `TASK-0501` (Phase 05 — Gate `PG-05`) | **Owner**: `backend-engineer` (`senior-backend-engineer` + `system-database-architect`)  
> **Tham chiếu**: `SRS.docx` Mục 14.3, `FR-01`..`FR-42`, `PAGE-01`..`PAGE-26`, `TC-01`..`TC-16`, [`BUSINESS_AND_SYSTEM_ANALYSIS.md`](../specs/BUSINESS_AND_SYSTEM_ANALYSIS.md), [`SYSTEM_ARCHITECTURE.md`](../architecture/SYSTEM_ARCHITECTURE.md), [`DATABASE_ERD_AND_DATA_DICTIONARY.md`](../architecture/DATABASE_ERD_AND_DATA_DICTIONARY.md)

---

## MỤC LỤC
1. [Quy ước Chuẩn Thiết kế RESTful API `/api/v1/*`](#1-quy-ước-chuẩn-thiết-kế-restful-api-apiv1)
2. [Mô hình Lỗi Thống nhất theo Chuẩn RFC 7807 Problem Details](#2-mô-hình-lỗi-thống-nhất-theo-chuẩn-rfc-7807-problem-details)
3. [Cơ chế Idempotency-Key & Request Fingerprint (`SHA-256`)](#3-cơ-chế-idempotency-key--request-fingerprint-sha-256)
4. [Đặc tả Chi tiết Endpoints của 8 Domain Modules](#4-đặc-tả-chi-tiết-endpoints-của-8-domain-modules)
5. [Đặc tả Hợp đồng Webhook Thanh toán (`HMAC-SHA256` & `EXCEPTION_RECONCILE`)](#5-đặc-tả-hợp-đồng-webhook-thanh-toán-hmac-sha256--exception_reconcile)
6. [Ma trận Truy vết 42 Yêu cầu Chức năng (`FR-01`..`FR-42`) & 26 Trang (`PAGE-01`..`PAGE-26`) tới API Endpoints](#6-ma-trận-truy-vết-42-yêu-cầu-chức-năng-fr-01fr-42--26-trang-page-01page-26-tới-api-endpoints)

---

## 1. Quy ước Chuẩn Thiết kế RESTful API `/api/v1/*`

### 1.1. Base URL, Content-Type & Quy ước Kiểu dữ liệu (`INV-01`, `INV-02`)
- **Base Path**: `/api/v1`
- **Content-Type**: `application/json; charset=utf-8` (trừ endpoint Webhook đọc Raw Bytes để xác minh chữ ký và endpoint xuất báo cáo CSV/Excel trả về `text/csv` hoặc `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`).
- **Tiền tệ (`VND Integer Only`)**:
  - Mọi trường tiền tệ kết thúc bằng hậu tố `Vnd` (`basePriceVnd`, `adultUnitPriceVnd`, `subtotalAmountVnd`, `discountAmountVnd`, `totalAmountVnd`, `dueNowAmountVnd`, `paidAmountVnd`, `refundAmountVnd`).
  - Kiểu dữ liệu JSON bắt buộc là **số nguyên không âm (`integer`)**, đơn vị `1 VND`. Tuyệt đối không dùng số thập phân dấu phẩy động (`float`) và không nhận giá từ client gửi lên.
- **Thời gian & Ngày tháng**:
  - Dấu thời gian sự kiện (`createdAt`, `updatedAt`, `holdExpiresAt`, `bookingCutoffAt`, `paidAt`) theo chuẩn **ISO 8601 UTC** (`YYYY-MM-DDTHH:mm:ssZ`).
  - Ngày khởi hành, ngày kết thúc và ngày sinh (`startDate`, `endDate`, `birthDate`) theo chuẩn ngày địa phương **`YYYY-MM-DD`**.

### 1.2. Chuẩn Headers Bảo mật, Truy vết & Rate Limiting
| Tên Header | Chiều | Bắt buộc | Mô tả & Quy tắc Xử lý tại Server |
| :--- | :---: | :---: | :--- |
| `Cookie: ht_session=<token>` | Request | Cho route bảo vệ | Cookie phiên đăng nhập `HttpOnly; Secure; SameSite=Lax; Path=/`. |
| `X-CSRF-Token` | Request | Cho `POST/PATCH/PUT/DELETE` | Token chống CSRF bắt buộc đối với mọi thao tác thay đổi dữ liệu sử dụng phiên cookie. |
| `X-Request-Id` / `X-Correlation-Id` | Cả hai | Tự động sinh nếu thiếu | UUID v4 dùng để truy vết xuyên suốt giữa Client, API Gateway, Application Logs và `audit_logs`. |
| `Idempotency-Key` | Request | Cho các mutation quan trọng | UUID v4 bắt buộc trên `/bookings/holds`, `/payments/intents`, `/bookings/{id}/cancel`, `/admin/refunds/{id}/approve`. |
| `X-RateLimit-Limit` | Response | Luôn trả về | Tổng số request tối đa cho phép trong cửa sổ thời gian hiện tại (theo 5 Tiers). |
| `X-RateLimit-Remaining` | Response | Luôn trả về | Số request còn lại trong cửa sổ hiện tại. |
| `X-RateLimit-Reset` | Response | Luôn trả về | Thời điểm reset cửa sổ giới hạn (Unix epoch seconds). |
| `Retry-After` | Response | Khi HTTP `429` | Số giây client phải chờ trước khi gửi lại request. |

### 1.3. Chuẩn Phân trang Có Giới hạn (`Bounded Pagination` — `Offset` & `Cursor`)
- **Tham số Query**:
  - `page`: Số trang hiện tại (mặc định `1`, nguyên dương `>= 1`).
  - `pageSize`: Số bản ghi mỗi trang (mặc định `12`, giới hạn cứng **`pageSize <= 50`** cho tất cả API công khai và **`pageSize <= 100`** cho API quản trị `/admin` để chống Unbounded List DoS).
  - `cursor` (tùy chọn cho danh sách thông báo/nhật ký kiểm toán lớn): Con trỏ bản ghi cuối cùng.
- **Cấu trúc Envelope Danh sách Chuẩn**:
  ```json
  {
    "data": [],
    "meta": {
      "page": 1,
      "pageSize": 12,
      "totalItems": 48,
      "totalPages": 4,
      "hasNextPage": true,
      "hasPreviousPage": false,
      "activeFilters": {
        "destination": "da-lat",
        "minPriceVnd": 1500000
      },
      "correlationId": "c8f2b910-4d3e-4a1b-9c01-7e5a21b90012"
    }
  }
  ```

---

## 2. Mô hình Lỗi Thống nhất theo Chuẩn RFC 7807 Problem Details

Mọi phản hồi lỗi (`4xx`, `5xx`) sử dụng header `Content-Type: application/problem+json` theo chuẩn **RFC 7807**. Server tuyệt đối không trả về stack trace, đường dẫn file nội bộ hoặc câu lỗi SQL/Django ORM thô.

### 2.1. Cấu trúc JSON Phản hồi Lỗi Chuẩn
```json
{
  "type": "https://healingtourism.vn/problems/sold-out",
  "title": "Lịch khởi hành đã hết chỗ",
  "status": 409,
  "detail": "Lịch khởi hành ngày 2026-12-20 chỉ còn 0 chỗ trống, không thể giữ 2 chỗ.",
  "instance": "/api/v1/bookings/holds",
  "errorCode": "SOLD_OUT",
  "correlationId": "c8f2b910-4d3e-4a1b-9c01-7e5a21b90012",
  "timestamp": "2026-11-29T14:52:00Z",
  "fieldErrors": []
}
```

### 2.2. Danh mục Mã lỗi Nghiệp vụ Chuẩn hóa (`Standard Business Error Codes`)

| HTTP Status | Mã `errorCode` Chuẩn (và Alias tương thích) | Ý nghĩa Nghiệp vụ & Kịch bản Kiểm thử Liên quan |
| :---: | :--- | :--- |
| `400` | `VALIDATION_ERROR` | Dữ liệu đầu vào không hợp lệ theo schema Zod (trả kèm mảng `fieldErrors: [{ field, message, code }]`). |
| `401` | `UNAUTHENTICATED` | Người dùng chưa đăng nhập hoặc phiên đăng nhập đã hết hạn / bị thu hồi (`TC-12`). |
| `401` | `INVALID_WEBHOOK_SIGNATURE` | Chữ ký HMAC-SHA256 của Webhook sai hoặc timestamp lệch quá `300 giây`. |
| `403` | `FORBIDDEN_ROLE` | Vai trò hiện tại không được cấp quyền thực hiện thao tác (`TC-12`). |
| `403` | `MFA_REQUIRED` | Tài khoản `ADMIN`/`SUPER_ADMIN` chưa hoàn tất bước xác thực TOTP MFA trong phiên (`TC-12`). |
| `403` | `TENANT_ACCESS_DENIED` (`TENANT_FORBIDDEN`) | Đối tác (`PARTNER`) cố truy cập hoặc chỉnh sửa tour/lịch/đơn hàng thuộc đối tác khác (`TC-11`). |
| `403` | `OWNERSHIP_ACCESS_DENIED` | Khách hàng (`CUSTOMER`) cố xem hoặc hủy đơn đặt tour của khách hàng khác. |
| `404` | `RESOURCE_NOT_FOUND` | Không tìm thấy tài nguyên theo slug hoặc ID. |
| `409` | `SOLD_OUT` (`DEPARTURE_SOLD_OUT`) | Lịch khởi hành không còn đủ số chỗ trống (`confirmed_seats + active_hold_seats + N > max_capacity`) (`TC-02`, `TC-03`). |
| `409` | `HOLD_EXPIRED` | Lượt giữ chỗ (`inventory_holds`) đã quá hạn TTL `15 phút` trước khi khởi tạo thanh toán (`TC-08`). |
| `409` | `DEPARTURE_UNAVAILABLE` | Lịch khởi hành đã quá `booking_cutoff_at` hoặc đã bị đóng/hủy do thời tiết & an toàn (`TC-14`). |
| `409` | `CAPACITY_BELOW_COMMITTED_SEATS` | Không thể giảm `max_capacity` xuống thấp hơn tổng số ghế đã `CONFIRMED` + `ACTIVE HOLD`. |
| `409` | `DUPLICATE_REVIEW` | Đơn hàng `COMPLETED` này đã gửi đánh giá trước đó (`FR-29`). |
| `409` | `ACTIVE_BOOKINGS_OR_REFUNDS_EXIST` | Không thể xóa tài khoản khi vẫn còn đơn đặt tour đang hoạt động hoặc hoàn tiền chưa tất toán (`FR-26`). |
| `422` | `IDEMPOTENCY_PAYLOAD_MISMATCH` | Tái sử dụng cùng một `Idempotency-Key` nhưng thay đổi nội dung payload (`INV-05`, `TC-13`). |
| `422` | `INELIGIBLE_GUEST_AGE` | Hành khách có độ tuổi tại ngày khởi hành nằm ngoài khoảng `[min_age, max_age]` của tour (`INV-08`, `TC-15`). |
| `422` | `MISSING_GUARDIAN_CONSENT` (`GUARDIAN_CONSENT_REQUIRED`) | Hành khách dưới `18 tuổi` thiếu người lớn đi kèm hoặc thiếu thông tin/xác nhận của người giám hộ hợp pháp (`TC-15`). |
| `422` | `HEALTH_DECLARATION_REQUIRED` | Khách chưa tích xác nhận đủ điều kiện sức khỏe và cam kết tuân thủ an toàn của đoàn (`TC-15`). |
| `422` | `COUPON_INVALID` (`COUPON_INVALID_OR_EXPIRED`) | Mã giảm giá không tồn tại, đã hết hạn, hết tổng lượt dùng hoặc đơn chưa đạt giá trị tối thiểu (`TC-04`). |
| `422` | `REFUND_CAP_EXCEEDED` (`REFUND_EXCEEDS_PAID_AMOUNT`) | Số tiền duyệt hoàn làm tổng tiền hoàn lũy kế vượt quá `paid_amount_vnd` của đơn hàng (`INV-07`, `TC-10`). |
| `422` | `REVIEW_REQUIRES_COMPLETED_BOOKING` | Chỉ khách hàng có đơn ở trạng thái `COMPLETED` mới được gửi đánh giá xác thực (`FR-29`). |
| `429` | `RATE_LIMIT_EXCEEDED` | Vượt quá giới hạn tần suất gọi API theo phân tầng Rate Limiting. |
| `500` | `INTERNAL_SERVER_ERROR` | Lỗi hệ thống nội bộ đã được ẩn chi tiết kỹ thuật và gắn `correlationId` để đội vận hành tra cứu. |

---

## 3. Cơ chế Idempotency-Key & Request Fingerprint (`SHA-256`)

1. **Phạm vi bắt buộc**:
   - `POST /api/v1/bookings/holds`
   - `POST /api/v1/payments/intents`
   - `POST /api/v1/me/bookings/{bookingId}/cancel`
   - `POST /api/v1/admin/refunds/{refundId}/approve`
2. **Thuật toán tính Request Fingerprint**:
   $$\text{request\_fingerprint} = \text{HEX}\left(\text{SHA256}\left(\text{HTTP\_METHOD} \parallel \text{":"} \parallel \text{PATH} \parallel \text{":"} \parallel \text{CanonicalJSON}(\text{body})\right)\right)$$
3. **Quy tắc xử lý tại Server (`INV-05`, `TC-13`)**:
   - Khóa duy nhất trong bảng `idempotency_records`: `(user_id, operation, idempotency_key)` với TTL `24 giờ`.
   - **Nếu khóa chưa tồn tại**: Thực thi giao dịch, lưu `response_status_code` và `response_body_jsonb` vào `idempotency_records` trong cùng transaction với thao tác nghiệp vụ.
   - **Nếu khóa đã tồn tại và `request_fingerprint` khớp 100%**: Trả về ngay `response_status_code` và `response_body_jsonb` đã lưu kèm header `X-Idempotent-Replay: true` mà không tạo đơn hay trừ tồn chỗ lần 2.
   - **Nếu khóa đã tồn tại nhưng `request_fingerprint` khác**: Từ chối ngay lập tức với HTTP `422 Unprocessable Entity` (`errorCode: "IDEMPOTENCY_PAYLOAD_MISMATCH"`).

---

## 4. Đặc tả Chi tiết Endpoints của 8 Domain Modules

### 4.1. Module 1: `catalog` — Khám phá Tour, Điểm đến, Danh mục & Bản đồ (`FR-01`..`FR-15`, `FR-33`, `FR-34`)

#### `GET /api/v1/tours` (và `/api/v1/tours/search`) — Tìm kiếm, Bộ lọc đồng bộ URL & Sắp xếp 6 tiêu chí (`FR-03`, `FR-08`, `FR-09`, `FR-10`, `TC-01`)
- **Auth / Role**: Public (`GUEST`+)
- **Query Schema (Zod)**:
  - `q`: `string` (`max 120 chars`, tùy chọn — tìm theo tên tour, điểm đến, mã tour)
  - `destination`: `string` (slug điểm đến, ví dụ `da-lat`, `tay-bac`)
  - `activity`: `string` (slug thuộc 13 danh mục trải nghiệm, ví dụ `healing-tourism`, `trekking`)
  - `startDateFrom`, `startDateTo`: `YYYY-MM-DD`
  - `minPriceVnd`, `maxPriceVnd`: `integer >= 0`
  - `durationDays`: `integer >= 1`
  - `fitnessLevel`: `'EASY' | 'MODERATE' | 'CHALLENGING' | 'EXTREME'`
  - `minSeats`: `integer >= 1` (chỉ lọc các tour có lịch khởi hành `OPEN` còn `>= minSeats`)
  - `childFriendly`: `boolean` (`true` nếu `safety_requirements.min_age < 12`)
  - `minRating`: `number` (`1..5`)
  - `featured`: `boolean` (`FR-05`)
  - `sort`: `'popular' | 'price_asc' | 'price_desc' | 'rating_desc' | 'departure_asc' | 'newest'` (6 chế độ sắp xếp theo `FR-10`)
  - `page`: `integer >= 1` (default `1`), `pageSize`: `integer 1..50` (default `12`)
- **Response (`200 OK`)**:
  ```json
  {
    "data": [
      {
        "id": "b10c92a4-3210-4f88-901a-44e12c880001",
        "code": "HT-DL-001",
        "title": "Hành Trình Chữa Lành Rừng Thông & Săn Mây Cầu Đất",
        "slug": "hanh-trinh-chua-lanh-rung-thong-san-may-cau-dat",
        "subtitle": "Thiền rừng, tắm nắng sớm và cắm trại Glamping tiện nghi tại Đà Lạt",
        "destination": { "name": "Đà Lạt", "slug": "da-lat", "province": "Lâm Đồng" },
        "primaryActivity": { "name": "Healing Tourism", "slug": "healing-tourism" },
        "durationDays": 3,
        "durationNights": 2,
        "basePriceVnd": 3200000,
        "verifiedRatingAvg": 4.9,
        "verifiedReviewCount": 28,
        "isDemoData": false,
        "safetySummary": {
          "fitnessLevel": "EASY",
          "minAge": 6,
          "maxAge": 70,
          "requireGuardianConsent": true,
          "organizerVerified": true
        },
        "nextOpenDeparture": {
          "departureId": "6a2f5b10-9104-4e82-841c-912c70e5a001",
          "startDate": "2026-12-15",
          "remainingSeats": 6
        },
        "coverImage": {
          "url": "/images/tours/dalat-pine-healing.webp",
          "altText": "Đồi thông Đà Lạt trong sương sớm bình minh",
          "width": 1200,
          "height": 800
        }
      }
    ],
    "meta": {
      "page": 1,
      "pageSize": 12,
      "totalItems": 1,
      "totalPages": 1,
      "hasNextPage": false,
      "suggestedFilterResets": []
    }
  }
  ```
- **Hành vi khi không có kết quả (`TC-01`)**: Luôn trả về HTTP `200 OK` với `"data": []`, `"totalItems": 0` và `"suggestedFilterResets": ["minPriceVnd", "startDateFrom", "q"]` để UI hiển thị Empty State và nút đặt lại bộ lọc.

#### `GET /api/v1/tours/{slug}` — Chi tiết Tour, Lịch trình, Gói dịch vụ & Điều kiện An toàn (`FR-11`, `FR-14`, `FR-15`, Mục 13 SRS)
- **Auth / Role**: Public (`GUEST`+)
- **Response (`200 OK`)**: Trả về toàn bộ thông tin chi tiết của tour `PUBLISHED`, bao gồm:
  - `partner`: `{ id, companyName, travelLicenseNo, verificationStatus: "VERIFIED" }`
  - `safetyRequirements`: `{ fitnessLevel, minAge, maxAge, requireGuardianConsent, swimmingRequired, insuranceIncluded, insuranceCoverageVnd, guideToGuestRatio, healthContraindications, weatherCancellationPolicy, medicalDisclaimer }`
  - `itineraries[]`: Lịch trình từng ngày (`dayNumber`, `title`, `descriptionHtml`, `mealsIncluded`, `accommodationInfo`, `safetyNotes`)
  - `packages[]`: Các gói dịch vụ với `adultPriceVnd`, `childPriceVnd`, `infantPriceVnd`, `singleSupplementVnd` (`integer VND`)
  - `departures[]`: Lịch khởi hành kèm `remainingSeats = maxCapacity - confirmedSeats - activeHoldSeats`, `status` (`OPEN`, `SOLD_OUT`), `bookingCutoffAt`
  - `cancellationPolicy`: Các bậc hoàn tiền theo số ngày trước ngày khởi hành.
- **Status Codes**: `200 OK`, `404 RESOURCE_NOT_FOUND`.

#### Các Endpoints Khác của Module `catalog`:
- `GET /api/v1/tours/{slug}/related` (`FR-13`, Public): Trả về tối đa `4` tour liên quan cùng điểm đến hoặc cùng danh mục trải nghiệm.
- `GET /api/v1/destinations` & `GET /api/v1/destinations/{slug}` (`FR-06`, Public): Danh sách và chi tiết điểm đến.
- `GET /api/v1/destinations/{slug}/map-pois` (`FR-12`, Public): Chỉ trả về danh sách tọa độ điểm dừng chân có `is_safety_verified_poi = true` để hiển thị trên bản đồ Leaflet/OpenStreetMap.
- `GET /api/v1/activities` & `GET /api/v1/activities/{slug}` (`FR-04`, Public): Danh sách 13 loại hình trải nghiệm và các tour thuộc loại hình đó.

---

### 4.2. Module 2: `identity` — Xác thực, MFA, Hồ sơ Cá nhân, Quyền riêng tư & RBAC (`FR-25`, `FR-26`, `FR-36`, `FR-41`, `NFR-02`, `NFR-08`)

| Method & Path | FR / Page | Auth / Role | Request Body Schema (Zod) | Response & Status Codes |
| :--- | :---: | :---: | :--- | :--- |
| `POST /api/v1/auth/register` | `FR-25` (`PAGE-18`) | `GUEST` (Tier 1 Rate Limit) | `{ email, password (min 8), fullName, phone?, termsAccepted: true, marketingConsentAccepted: boolean (default false) }` | `201 Created`: Tạo tài khoản `CUSTOMER`, gửi email xác minh qua `outbox_events`. `400`, `409 EMAIL_ALREADY_REGISTERED`, `429`. |
| `POST /api/v1/auth/login` | `FR-25` (`PAGE-17`) | `GUEST` (Tier 1 Rate Limit) | `{ email, password }` | `200 OK`: Set cookie `ht_session` (`HttpOnly; Secure; SameSite=Lax`). Nếu role là `ADMIN`/`SUPER_ADMIN` trả về `{ mfaRequired: true }`. Nếu sai thông tin trả về `401 INVALID_CREDENTIALS` (thông báo đồng nhất chống dò tài khoản). |
| `POST /api/v1/auth/mfa/verify` | `FR-41`, `NFR-02` | Session đang chờ MFA | `{ totpCode: string (6 digits) }` | `200 OK`: Nâng cấp phiên trong DB lên `mfa_verified = true` và xoay vòng session token. `401 INVALID_MFA_CODE`, `429`. |
| `POST /api/v1/auth/logout` | `FR-25` | Authenticated | `{}` (+ `X-CSRF-Token`) | `200 OK`: Đánh dấu `user_sessions.revoked_at = NOW()` và xóa cookie. |
| `POST /api/v1/auth/forgot-password` | `FR-25` | `GUEST` (Tier 1 Rate Limit) | `{ email }` | `200 OK`: Luôn trả về `{ message: "Nếu email tồn tại, hướng dẫn đặt lại mật khẩu đã được gửi." }`. |
| `POST /api/v1/auth/reset-password` | `FR-25` | `GUEST` | `{ token, newPassword (min 8) }` | `200 OK`: Cập nhật mật khẩu Argon2id, thu hồi toàn bộ phiên đăng nhập cũ. `400 INVALID_OR_EXPIRED_RESET_TOKEN`. |
| `GET /api/v1/me` | `FR-26` (`PAGE-16`) | `CUSTOMER`+ (Owner) | N/A | `200 OK`: Thông tin hồ sơ cá nhân, liên hệ khẩn cấp, `marketingConsentAccepted`, `marketingConsentUpdatedAt`. |
| `PATCH /api/v1/me` | `FR-26`, `NFR-08` (`PAGE-16`) | `CUSTOMER`+ (Owner) | `{ fullName?, phone?, birthDate?, emergencyContactName?, emergencyContactPhone?, marketingConsentAccepted? }` | `200 OK`: Cập nhật hồ sơ và lưu dấu thời gian thay đổi consent tiếp thị. |
| `GET /api/v1/me/privacy-export` | `FR-26`, `NFR-08` (`PAGE-16`) | `CUSTOMER`+ (Owner) | Query: `passwordConfirm` hoặc header xác thực gần nhất | `200 OK`: Trả về gói JSON toàn bộ dữ liệu cá nhân, lịch sử đơn đặt tour, đánh giá và phiếu hỗ trợ của chủ tài khoản. |
| `POST /api/v1/me/delete-request` | `FR-26`, `NFR-08` (`PAGE-16`) | `CUSTOMER`+ (Owner) | `{ currentPassword: string, reason?: string }` | `200 OK`: Nếu không còn đơn đang hoạt động / hoàn tiền dở dang, thu hồi phiên và chuyển sang quy trình ẩn danh hóa PII. `409 ACTIVE_BOOKINGS_OR_REFUNDS_EXIST`. |

---

### 4.3. Module 3 & 4: `inventory` & `booking` — Báo giá VND, Giữ chỗ Nguyên tử & Quản lý Đơn hàng (`FR-14`, `FR-16`..`FR-20`, `FR-23`, `FR-24`, `FR-27`)

#### 1. `POST /api/v1/bookings/quote` — Tính Giá VND Chính xác tại Máy chủ (`FR-19`, `TC-04`, `TC-15`)
- **Auth / Role**: `GUEST` hoặc `CUSTOMER`+ (Tier 2 Rate Limit)
- **Request Schema**:
  ```json
  {
    "departureId": "6a2f5b10-9104-4e82-841c-912c70e5a001",
    "packageId": "3d8c9a21-5120-4c9a-920b-102e88a1b002",
    "paymentPlan": "FULL",
    "couponCode": "HEALING200K",
    "guests": [
      { "guestType": "ADULT", "birthDate": "1994-05-12", "singleRoomRequested": false },
      { "guestType": "CHILD", "birthDate": "2012-08-20", "singleRoomRequested": false }
    ]
  }
  ```
- **Response (`200 OK`)**:
  ```json
  {
    "data": {
      "currency": "VND",
      "departureId": "6a2f5b10-9104-4e82-841c-912c70e5a001",
      "packageId": "3d8c9a21-5120-4c9a-920b-102e88a1b002",
      "remainingSeatsSnapshot": 4,
      "eligibility": {
        "isEligible": true,
        "requiresGuardianConsent": true,
        "minAge": 6,
        "maxAge": 70
      },
      "pricingBreakdown": {
        "adultCount": 1,
        "adultUnitPriceVnd": 3200000,
        "childCount": 1,
        "childUnitPriceVnd": 2200000,
        "infantCount": 0,
        "infantUnitPriceVnd": 0,
        "singleSupplementTotalVnd": 0,
        "departureModifierTotalVnd": 0,
        "subtotalAmountVnd": 5400000,
        "discountAmountVnd": 200000,
        "totalAmountVnd": 5200000,
        "dueNowAmountVnd": 5200000
      }
    }
  }
  ```
- **Status Codes**: `200 OK`, `404 RESOURCE_NOT_FOUND`, `409 SOLD_OUT`, `422 INELIGIBLE_GUEST_AGE`, `422 COUPON_INVALID`.

#### 2. `POST /api/v1/bookings/holds` — Giữ chỗ Nguyên tử TTL 15 Phút & Tạo Đơn Snapshot Bất biến (`FR-16`..`FR-20`, `TC-02`, `TC-03`, `TC-13`, `TC-15`, `TC-16`)
- **Auth / Role**: `CUSTOMER` (Đã đăng nhập)
- **Required Headers**: `Idempotency-Key: <uuid-v4>`, `X-CSRF-Token: <token>`
- **Request Schema**:
  ```json
  {
    "departureId": "6a2f5b10-9104-4e82-841c-912c70e5a001",
    "packageId": "3d8c9a21-5120-4c9a-920b-102e88a1b002",
    "paymentPlan": "FULL",
    "couponCode": "HEALING200K",
    "contact": {
      "fullName": "Nguyễn Minh An",
      "email": "minhan@example.com",
      "phone": "0901234567"
    },
    "healthDeclarationAccepted": true,
    "policyTermsAccepted": true,
    "guests": [
      {
        "guestType": "ADULT",
        "fullName": "Nguyễn Minh An",
        "birthDate": "1994-05-12",
        "gender": "FEMALE",
        "singleRoomRequested": false,
        "dietaryNotes": "Ăn chay"
      },
      {
        "guestType": "CHILD",
        "fullName": "Nguyễn Bảo Nam",
        "birthDate": "2012-08-20",
        "gender": "MALE",
        "singleRoomRequested": false,
        "guardianName": "Nguyễn Minh An",
        "guardianPhone": "0901234567",
        "guardianRelationship": "Mẹ ruột",
        "guardianConsentAccepted": true
      }
    ]
  }
  ```
- **Response (`201 Created` hoặc `200 OK` khi Idempotent Replay)**:
  ```json
  {
    "data": {
      "bookingId": "f19d0a11-7b3c-4f22-910e-55a2c901d888",
      "bookingCode": "HT-20261129-8F3K9A",
      "holdId": "a72c1099-3e11-4d00-88a1-12b90c33f111",
      "status": "PENDING_PAYMENT",
      "holdStatus": "ACTIVE",
      "holdExpiresAt": "2026-11-29T15:07:00Z",
      "seatCount": 2,
      "currency": "VND",
      "subtotalAmountVnd": 5400000,
      "discountAmountVnd": 200000,
      "totalAmountVnd": 5200000,
      "dueNowAmountVnd": 5200000,
      "priceSnapshot": {
        "capturedAtUtc": "2026-11-29T14:52:00Z",
        "packageCode": "STANDARD",
        "adultUnitPriceVnd": 3200000,
        "childUnitPriceVnd": 2200000,
        "couponCode": "HEALING200K",
        "discountAmountVnd": 200000
      },
      "policySnapshot": {
        "capturedAtUtc": "2026-11-29T14:52:00Z",
        "minAge": 6,
        "maxAge": 70,
        "fitnessLevel": "EASY",
        "cancellationTiers": [
          { "minDaysBeforeDeparture": 7, "refundPercent": 100 },
          { "minDaysBeforeDeparture": 3, "refundPercent": 50 },
          { "minDaysBeforeDeparture": 0, "refundPercent": 0 }
        ],
        "weatherForceMajeureRefundPercent": 100
      }
    }
  }
  ```
- **Status Codes**:
  - `201 Created`: Giữ chỗ nguyên tử và tạo đơn thành công.
  - `200 OK`: Replay kết quả cũ khi trùng `Idempotency-Key` + cùng payload (`TC-13`).
  - `401 UNAUTHENTICATED`: Chưa đăng nhập.
  - `409 SOLD_OUT`: Hết chỗ hoặc thua trong tranh chấp ghế cuối cùng (`TC-02`, `TC-03`).
  - `409 DEPARTURE_UNAVAILABLE`: Quá giờ `booking_cutoff_at` hoặc lịch khởi hành đã đóng/hủy do thời tiết (`TC-14`).
  - `422 IDEMPOTENCY_PAYLOAD_MISMATCH`: Trùng `Idempotency-Key` nhưng khác payload (`TC-13`).
  - `422 INELIGIBLE_GUEST_AGE` / `422 MISSING_GUARDIAN_CONSENT` / `422 HEALTH_DECLARATION_REQUIRED`: Không đạt điều kiện tham gia & an toàn (`TC-15`).
  - `422 COUPON_INVALID`: Mã giảm giá hết hạn hoặc không hợp lệ (`TC-04`).

#### 3. Các Endpoints Quản lý Đơn đặt tour của Khách hàng (`PAGE-12`, `PAGE-13`, `PAGE-14`)
- `GET /api/v1/me/bookings` (`FR-20`, `FR-27`, Role `CUSTOMER`+): Lấy danh sách đơn hàng có `booking.user_id == actor.id` (hỗ trợ lọc theo `status`, phân trang `page`, `pageSize <= 50`).
- `GET /api/v1/me/bookings/{bookingId}` (`FR-20`, `FR-24`, `FR-27`, Role `CUSTOMER` Owner): Lấy chi tiết đơn hàng, `priceSnapshot`, `policySnapshot`, lịch sử chuyển trạng thái và thông tin vé điện tử QR (`qrVerificationToken` chỉ trả về khi `status == 'CONFIRMED'`). Nếu `booking.user_id != actor.id` trả về `403 OWNERSHIP_ACCESS_DENIED`.
- `POST /api/v1/me/bookings/{bookingId}/cancel` (`FR-23`, `TC-09`, Role `CUSTOMER` Owner, Header `Idempotency-Key`):
  - **Body**: `{ "reason": "Thay đổi lịch công tác đột xuất" }`
  - **Hành vi**: Kiểm tra `booking.user_id == actor.id`. Nếu đơn đang `PENDING_PAYMENT`, giải phóng `active_hold_seats` ngay và chuyển đơn sang `CANCELLED`. Nếu đơn đã `CONFIRMED`, đọc `policy_snapshot_jsonb` để tính số tiền hoàn dự kiến `quotedRefundAmountVnd`, giải phóng `confirmed_seats`, chuyển đơn sang `CANCELLED` và tạo bản ghi `refunds` (`status = 'REQUESTED'`) chờ nhân viên duyệt.

---

### 4.4. Module 5: `payment` — Khởi tạo Thanh toán Sandbox & Hoàn tiền (`FR-21`, `FR-22`, `FR-23`, `TC-05`..`TC-10`)

#### `POST /api/v1/payments/intents` — Khởi tạo Phiên Thanh toán QR / Cổng trực tuyến Sandbox (`FR-21`, `TC-05`)
- **Auth / Role**: `CUSTOMER` (Owner của `bookingId`)
- **Required Header**: `Idempotency-Key: <uuid-v4>`
- **Request Schema**:
  ```json
  {
    "bookingId": "f19d0a11-7b3c-4f22-910e-55a2c901d888",
    "provider": "PAYOS_SANDBOX"
  }
  ```
- **Xử lý tại Server**:
  - Kiểm tra `booking.user_id == actor.id`, `booking.status == 'PENDING_PAYMENT'`.
  - Kiểm tra `inventory_hold.status == 'ACTIVE' AND inventory_hold.expires_at > NOW()`. Nếu hold đã hết hạn, trả về `409 HOLD_EXPIRED` (`TC-08`).
  - Lấy số tiền `due_now_amount_vnd` trực tiếp từ bản ghi `bookings` trong PostgreSQL.
- **Response (`201 Created`)**:
  ```json
  {
    "data": {
      "paymentId": "901a4b22-1c88-4e99-b012-77c3e109a444",
      "bookingId": "f19d0a11-7b3c-4f22-910e-55a2c901d888",
      "provider": "PAYOS_SANDBOX",
      "providerIntentRef": "payos_sbx_88990011",
      "amountVnd": 5200000,
      "currency": "VND",
      "status": "INITIATED",
      "checkoutUrl": "https://sandbox.payos.vn/web/88990011",
      "qrPayload": "00020101021238570010A000000727...",
      "holdExpiresAt": "2026-11-29T15:07:00Z",
      "verificationNotice": "Đơn hàng chỉ được xác nhận sau khi hệ thống xác minh chữ ký giao dịch từ cổng thanh toán."
    }
  }
  ```

---

### 4.5. Module 6 & 7: `content` & `support` — CMS, Yêu thích, Đánh giá Xác thực, Thông báo & Hỗ trợ (`FR-01`, `FR-02`, `FR-07`, `FR-28`..`FR-31`, `FR-39`)

| Method & Path | FR / Page | Auth / Role | Mô tả, Ràng buộc Nghiệp vụ & Status Codes |
| :--- | :---: | :---: | :--- |
| `GET /api/v1/cms/home-feed` | `FR-01`, `FR-02`, `FR-05`..`07` (`PAGE-01`) | Public (`GUEST`+) | Trả về Hero banners, 13 danh mục trải nghiệm, điểm đến nổi bật, tour nổi bật, đánh giá thật từ DB (hoặc gắn cờ `isDemoData: true`) và bài viết blog mới. (`200 OK`) |
| `GET /api/v1/posts` & `GET /api/v1/posts/{slug}` | `FR-07`, `FR-39` (`PAGE-19`, `PAGE-20`) | Public (`GUEST`+) | Danh sách và chi tiết bài viết cẩm nang du lịch (`/blog`). (`200 OK`, `404`) |
| `GET /api/v1/cms/pages/{slug}` | `FR-31`, `FR-39` (`PAGE-22`..`24`) | Public (`GUEST`+) | Nội dung trang tĩnh `/about`, `/faq`, `/policies`. (`200 OK`, `404`) |
| `GET /api/v1/me/favorites` | `FR-28` (`PAGE-15`) | `CUSTOMER`+ | Lấy danh sách tour yêu thích của khách hàng. (`200 OK`) |
| `POST /api/v1/me/favorites/{tourId}` | `FR-28` (`PAGE-15`) | `CUSTOMER`+ | Thêm tour vào danh sách yêu thích (idempotent). (`200 OK` / `201 Created`) |
| `DELETE /api/v1/me/favorites/{tourId}` | `FR-28` (`PAGE-15`) | `CUSTOMER`+ | Xóa tour khỏi danh sách yêu thích (idempotent). (`200 OK`) |
| `POST /api/v1/tours/{slug}/reviews` | `FR-29` (`PAGE-04`, `PAGE-14`) | `CUSTOMER` (Tier 4 Rate Limit) | Body: `{ bookingId, rating (1..5), title?, commentText, imageUrls? }`. Server kiểm tra `booking.user_id == actor.id`, `booking.tour_id == tour.id` và `booking.status == 'COMPLETED'`. Nếu chưa hoàn thành trả về `422 REVIEW_REQUIRES_COMPLETED_BOOKING`; nếu đã đánh giá trả về `409 DUPLICATE_REVIEW`. (`201 Created`) |
| `GET /api/v1/me/notifications` | `FR-30` | `CUSTOMER`+ | Danh sách thông báo in-app của người dùng kèm số lượng chưa đọc `unreadCount`. (`200 OK`) |
| `PATCH /api/v1/me/notifications/{id}/read` | `FR-30` | `CUSTOMER`+ (Owner) | Đánh dấu thông báo đã đọc. (`200 OK`) |
| `POST /api/v1/support/tickets` | `FR-31` (`PAGE-21`) | `GUEST` / `CUSTOMER`+ (Tier 4 Rate Limit) | Body: `{ requesterName, requesterEmail, bookingCode?, category, subject, messageBody }`. Tạo phiếu hỗ trợ `support_tickets` và đẩy email xác nhận vào `outbox_events`. (`201 Created`, `429`) |

---

### 4.6. Module 8: `partner` & Khu vực Quản trị `/admin` (`FR-32`..`FR-42`, `PAGE-25`, `PAGE-26`, `TC-10`..`TC-12`, `TC-14`, `TC-16`)

#### A. Endpoints Cổng Đối tác Đa Tenant (`/api/v1/partner/*` — `PAGE-25`, `FR-37`, `FR-42`, `TC-11`)
> **Ràng buộc Multi-Tenant Isolation**: Mọi request tới `/api/v1/partner/*` yêu cầu vai trò `PARTNER` và server bắt buộc kiểm tra `resource.partner_id == actor.partnerId`. Nếu `Partner A` truyền `tourId`, `departureId`, `bookingId` hoặc `reviewId` của `Partner B`, server từ chối ngay với HTTP **`403 TENANT_ACCESS_DENIED`** và ghi `audit_logs` (`TC-11`).

- `GET /api/v1/partner/profile` & `PATCH /api/v1/partner/profile`: Xem và cập nhật hồ sơ pháp lý doanh nghiệp, tải lên giấy phép lữ hành vào Private Storage.
- `GET /api/v1/partner/tours` & `POST /api/v1/partner/tours` & `PATCH /api/v1/partner/tours/{tourId}`: Quản lý tour thuộc phạm vi tenant của đối tác. Khi tạo mới hoặc sửa thông tin an toàn (`safety_requirements`), tour tự động đặt ở trạng thái `PENDING_REVIEW` chờ Admin duyệt.
- `POST /api/v1/partner/tours/{tourId}/departures` & `PATCH /api/v1/partner/departures/{departureId}`: Tạo và cập nhật lịch khởi hành/sức chứa của tour thuộc tenant (chặn giảm `max_capacity < confirmed_seats + active_hold_seats` với `409 CAPACITY_BELOW_COMMITTED_SEATS`).
- `GET /api/v1/partner/bookings` & `GET /api/v1/partner/bookings/{bookingId}`: Xem danh sách đơn đặt tour và danh sách hành khách của các tour thuộc tenant.
- `POST /api/v1/partner/reviews/{reviewId}/reply`: Phản hồi đánh giá của khách hàng trên tour thuộc tenant.
- `GET /api/v1/partner/settlements`: Xem báo cáo doanh thu, hoa hồng và các kỳ đối soát (`partner_settlements`) của tenant.

#### B. Endpoints Khu vực Quản trị (`/api/v1/admin/*` — `PAGE-26`, `FR-32`..`FR-41`, `TC-10`, `TC-12`, `TC-14`, `TC-16`)
> **Ràng buộc Bảo mật Admin**: Mọi endpoint `/api/v1/admin/*` yêu cầu vai trò `ADMIN` hoặc `SUPER_ADMIN` (hoặc `STAFF` trên các endpoint vận hành đơn/ticket được cấp quyền) **VÀ** phiên đăng nhập phải có `mfa_verified == true`. Truy cập không hợp lệ trả về `401 UNAUTHENTICATED` / `403 FORBIDDEN_ROLE` / `403 MFA_REQUIRED` và ghi vào `audit_logs` (`TC-12`).

| Method & Path | FR Liên quan | Role được phép | Mô tả Nghiệp vụ, Ràng buộc Bất biến & Status Codes |
| :--- | :---: | :---: | :--- |
| `GET /api/v1/admin/dashboard/metrics` | `FR-32` | `STAFF`, `ADMIN`, `SUPER_ADMIN` | Trả về số liệu thống kê thời gian thực từ DB: tổng doanh thu VND thực thu, tổng tiền đã hoàn, biểu đồ doanh thu theo tháng, số đơn theo trạng thái, số đơn `EXCEPTION_RECONCILE` đang chờ xử lý. (`200 OK`) |
| `GET /api/v1/admin/tours` & `POST` & `PATCH /{id}` | `FR-33` (`TC-16`) | `ADMIN`, `SUPER_ADMIN` | Quản lý toàn bộ tour, gói dịch vụ, điều kiện an toàn. Khi cập nhật giá hoặc chính sách hoàn hủy, chỉ ảnh hưởng đến các đơn đặt mới; các đơn cũ giữ nguyên `price_snapshot_jsonb` và `policy_snapshot_jsonb` (`TC-16`). (`200`, `201`) |
| `POST /api/v1/admin/tours/{id}/approve` | `FR-33`, Sec 13 | `ADMIN`, `SUPER_ADMIN` | Phê duyệt hồ sơ an toàn và chuyển tour sang `PUBLISHED` (chỉ khi `partner.verification_status == 'VERIFIED'`). (`200 OK`, `422 PARTNER_NOT_VERIFIED`) |
| `POST /api/v1/admin/departures/{id}/cancel-safety` | Sec 13 (`TC-14`) | `ADMIN`, `SUPER_ADMIN` | Body: `{ reason: "Cảnh báo bão lũ cấp độ 3 tại khu vực điểm đến" }`. Chuyển lịch khởi hành sang `CANCELLED_WEATHER`, khóa mở bán mới, phát sự kiện thông báo khẩn qua `outbox_events` và tự động mở luồng hoàn tiền `100%` cho toàn bộ đơn `CONFIRMED` của lịch đó (`TC-14`). (`200 OK`) |
| `GET /api/v1/admin/destinations` & `POST` & `PATCH /{id}` | `FR-34` | `ADMIN`, `SUPER_ADMIN` | Quản lý điểm đến, danh mục trải nghiệm (`activities`) và xác minh tọa độ bản đồ an toàn (`isSafetyVerifiedPoi`). (`200`, `201`) |
| `GET /api/v1/admin/bookings` & `GET /{id}` | `FR-35` | `STAFF`, `ADMIN`, `SUPER_ADMIN` | Tra cứu, lọc đơn đặt tour toàn hệ thống (đặc biệt lọc theo `status=EXCEPTION_RECONCILE`). (`200 OK`) |
| `POST /api/v1/admin/bookings/{id}/reconcile` | `FR-35` (`TC-07`, `TC-08`) | `STAFF`, `ADMIN`, `SUPER_ADMIN` | Body: `{ resolution: "CONFIRM_IF_CAPACITY_AVAILABLE" \| "CANCEL_AND_FULL_REFUND", reason }`. Xử lý đơn ở trạng thái `EXCEPTION_RECONCILE`. Nếu chọn cấp chỗ, server kiểm tra nguyên tử `confirmed_seats + active_hold_seats + seat_count <= max_capacity`; nếu đã hết chỗ trả về `409 SOLD_OUT` và buộc chuyển sang hoàn tiền/đổi lịch. (`200 OK`, `409`) |
| `POST /api/v1/payments/{paymentId}/reconcile/` | `FR-22` (`TC-07`, `TC-08`) | `ADMIN`, `SUPER_ADMIN` + MFA | Gọi VNPay `querydr`, kiểm tra chữ ký/merchant/order/amount rồi đưa kết quả thành payment event idempotent; phản hồi không thành công chỉ tạo bản ghi đối soát, không tự đánh dấu đã thanh toán. (`200 OK`, `409`, `502`) |
| `POST /api/v1/admin/refunds/{refundId}/approve` | `FR-23`, `FR-35` (`TC-10`) | `STAFF`, `ADMIN`, `SUPER_ADMIN` | Header `Idempotency-Key`. Body: `{ approvedAmountVnd: integer, reason: string }`. Kiểm tra nguyên tử trong DB: `booking.refunded_amount_vnd + approvedAmountVnd <= booking.paid_amount_vnd`. Nếu vượt trần trả về `422 REFUND_CAP_EXCEEDED` (`TC-10`). Nếu hợp lệ, thực thi hoàn tiền qua cổng Sandbox, lưu `provider_refund_ref` và ghi `audit_logs`. (`200 OK`, `422`) |
| `GET /api/v1/admin/customers` | `FR-36` | `STAFF`, `ADMIN`, `SUPER_ADMIN` | Danh sách khách hàng và lịch sử giao dịch. (`200 OK`) |
| `GET /api/v1/admin/partners` & `PATCH /{id}/verify` | `FR-37` | `ADMIN`, `SUPER_ADMIN` | Thẩm định hồ sơ pháp lý đối tác (`VERIFIED` / `REJECTED` / `SUSPENDED`) và phê duyệt kỳ đối soát `partner_settlements`. (`200 OK`) |
| `GET /api/v1/admin/coupons` & `POST` & `PATCH /{id}` | `FR-38` (`TC-04`) | `ADMIN`, `SUPER_ADMIN` | Tạo và cập nhật mã khuyến mãi (`FIXED_VND` / `PERCENTAGE`). (`200`, `201`) |
| `GET /api/v1/admin/cms/*` & `POST` & `PATCH` | `FR-39` | `ADMIN`, `SUPER_ADMIN` | Quản lý Banner, bài viết Blog, FAQ, Chính sách (áp dụng allowlist HTML Sanitizer chống Stored XSS). (`200`, `201`) |
| `GET /api/v1/admin/reports/export` | `FR-40` | `ADMIN`, `SUPER_ADMIN` | Query: `type=revenue\|bookings\|refunds\|settlements`, `from=YYYY-MM-DD`, `to=YYYY-MM-DD`, `format=csv\|xlsx`. Xuất báo cáo số nguyên VND khớp sổ cái, escape chống CSV Formula Injection và ghi `audit_logs` (`REPORT_EXPORTED`). (`200 OK`) |
| `GET /api/v1/admin/audit-logs` & `POST /api/v1/admin/roles/assign` | `FR-41` (`TC-12`) | `SUPER_ADMIN` (`ADMIN` chỉ đọc log) | Tra cứu nhật ký kiểm toán bất biến theo `actor`, `action`, `correlationId`, `dateRange`; cấp/thu hồi vai trò `STAFF`/`ADMIN`. (`200 OK`) |

---

## 5. Đặc tả Hợp đồng Webhook Thanh toán (`HMAC-SHA256` & `EXCEPTION_RECONCILE`)

### 5.1. Endpoint & Headers Bắt buộc
- **Endpoint**: `POST /api/v1/webhooks/payment/{provider}` (`provider` $\in$ `payos-sandbox`, `vnpay-sandbox`, `bank-qr-sandbox`)
- **Required Headers**:
  - `X-Webhook-Signature`: Chuỗi hex chữ ký `HMAC-SHA256`
  - `X-Webhook-Timestamp`: Unix epoch timestamp (giây) tại thời điểm cổng thanh toán phát sự kiện
  - `X-Webhook-Event-Id`: Mã định danh sự kiện duy nhất từ cổng thanh toán (`provider_event_id`)

### 5.2. Raw Body Schema & Thuật toán Xác minh Chữ ký HMAC (`NFR-02`, Rule `04`)
- **Payload Raw Body mẫu**:
  ```json
  {
    "eventId": "evt_payos_20261129_000991",
    "eventType": "payment.succeeded",
    "providerIntentRef": "payos_sbx_88990011",
    "bookingCode": "HT-20261129-8F3K9A",
    "amountVnd": 5200000,
    "currency": "VND",
    "bankTransactionRef": "FT26333998877",
    "occurredAt": "2026-11-29T14:54:10Z"
  }
  ```
- **Quy trình Xác minh & Xử lý 4 Nhánh tại Server**:
  1. **Kiểm tra Timestamp chống Replay**: Nếu $|\text{NOW\_EPOCH} - \text{X-Webhook-Timestamp}| > 300 \text{ giây}$, từ chối với HTTP `401 INVALID_WEBHOOK_SIGNATURE`.
  2. **Kiểm tra Chữ ký trên Raw Bytes**:
     $$\text{expected\_sig} = \text{HMAC\_SHA256}\left(\text{WEBHOOK\_SECRET}, \text{X-Webhook-Timestamp} \parallel \text{"."} \parallel \text{raw\_body\_bytes}\right)$$
     So sánh với `X-Webhook-Signature` bằng `crypto.timingSafeEqual`. Nếu không khớp, trả về HTTP `401 INVALID_WEBHOOK_SIGNATURE`.
  3. **Kiểm tra Chống Xử lý Lặp (`TC-06`)**:
     Trong DB transaction, thực hiện `INSERT INTO transactions (..., provider, provider_event_id) ON CONFLICT (provider, provider_event_id) DO NOTHING`. Nếu `0 rows inserted`, trả về ngay HTTP `200 OK`:
     ```json
     { "acknowledged": true, "idempotentReplay": true, "eventId": "evt_payos_20261129_000991" }
     ```
  4. **Xử lý Chuyển trạng thái theo 4 Kịch bản (`TC-05`, `TC-07`, `TC-08`)**:
     - **Nhánh 1 — Thanh toán thất bại (`eventType == 'payment.failed'`, `TC-05`)**: Cập nhật `payments.status = 'FAILED'`, giữ nguyên `bookings.status = 'PENDING_PAYMENT'` và `inventory_holds.status = 'ACTIVE'` để khách thử lại trong thời gian TTL.
     - **Nhánh 2 — Hold còn `ACTIVE` và khớp `100%` số tiền `VND`**: Chuyển `inventory_holds.status = 'CONVERTED'`, giảm `active_hold_seats -= N`, tăng `confirmed_seats += N`, chuyển `bookings.status = 'CONFIRMED'`, cộng `paid_amount_vnd`, sinh `qr_verification_token` và đẩy sự kiện gửi vé điện tử vào `outbox_events`.
     - **Nhánh 3 — Sai lệch số tiền hoặc tiền tệ (`amountVnd != expectedDueNowVnd` hoặc `currency != 'VND'`, `TC-07`)**: Ghi nhận tiền thực thu vào sổ cái, cập nhật `payments.status = 'AMOUNT_MISMATCH'`, chuyển `bookings.status = 'EXCEPTION_RECONCILE'` (không cộng `confirmed_seats`), phát cảnh báo khẩn qua `outbox_events`.
     - **Nhánh 4 — Thanh toán thành công nhưng đến muộn sau khi Hold đã `EXPIRED` (`TC-08`)**: Ghi nhận tiền thực thu vào sổ cái, cập nhật `payments.status = 'LATE_SUCCEEDED_RECONCILE'`, chuyển `bookings.status = 'EXCEPTION_RECONCILE'` (**tuyệt đối không tự động cộng `confirmed_seats` vượt `max_capacity`**), phát cảnh báo khẩn cho `STAFF`/`ADMIN` xử lý hoàn tiền hoặc đổi lịch.

---

## 6. Ma trận Truy vết 42 Yêu cầu Chức năng (`FR-01`..`FR-42`) & 26 Trang (`PAGE-01`..`PAGE-26`) tới API Endpoints

| Mã FR | Tên Yêu cầu (SRS) | Trang Giao diện (`PAGE-01`..`26`) | API Endpoint Phục vụ Chính | Kịch bản Test (`TC`) |
| :---: | :--- | :--- | :--- | :---: |
| `FR-01` | Header & Navigation | `PAGE-01`..`PAGE-24` | `GET /api/v1/cms/home-feed`, `GET /api/v1/me` | `QG-E` |
| `FR-02` | Hero Banner | `PAGE-01` (`/`) | `GET /api/v1/cms/home-feed` | `QG-E` |
| `FR-03` | Công cụ tìm kiếm tour | `PAGE-01` (`/`), `PAGE-09` (`/search`) | `GET /api/v1/tours` (`?q=&destination=&startDateFrom=...`) | `TC-01` |
| `FR-04` | Danh mục trải nghiệm (13 nhóm) | `PAGE-02`, `PAGE-07`, `PAGE-08` | `GET /api/v1/activities`, `GET /api/v1/activities/{slug}` | `QG-C` |
| `FR-05` | Tour nổi bật | `PAGE-01` (`/`), `PAGE-02` (`/explore`) | `GET /api/v1/tours?featured=true` | `QG-C` |
| `FR-06` | Điểm đến nổi bật | `PAGE-01`, `PAGE-05`, `PAGE-06` | `GET /api/v1/destinations`, `GET /api/v1/destinations/{slug}` | `QG-C` |
| `FR-07` | Nội dung bổ sung trang chủ | `PAGE-01` (`/`), `PAGE-22` (`/about`) | `GET /api/v1/cms/home-feed`, `GET /api/v1/cms/pages/about` | `QG-E` |
| `FR-08` | Danh sách tour (Grid/List) | `PAGE-03` (`/tours`), `PAGE-09` | `GET /api/v1/tours` | `TC-01` |
| `FR-09` | Bộ lọc nâng cao đồng bộ URL | `PAGE-03` (`/tours`), `PAGE-09` | `GET /api/v1/tours` (10 bộ lọc query params) | `TC-01` |
| `FR-10` | Sắp xếp tour (6 tiêu chí) | `PAGE-03` (`/tours`), `PAGE-09` | `GET /api/v1/tours?sort=...` | `QG-C` |
| `FR-11` | Chi tiết tour & điều kiện an toàn | `PAGE-04` (`/tours/[slug]`), `PAGE-24` | `GET /api/v1/tours/{slug}` | `TC-15` |
| `FR-12` | Bản đồ điểm đến đã xác minh | `PAGE-02`, `PAGE-04`, `PAGE-06` | `GET /api/v1/destinations/{slug}/map-pois` | `QG-D` |
| `FR-13` | Gợi ý tour liên quan | `PAGE-04` (`/tours/[slug]`) | `GET /api/v1/tours/{slug}/related` | `QG-C` |
| `FR-14` | Quản lý lịch khởi hành | `PAGE-04`, `PAGE-25`, `PAGE-26` | `GET /api/v1/tours/{slug}/departures`, `POST /api/v1/admin/tours/{id}/departures` | `TC-02`, `TC-03` |
| `FR-15` | Quản lý gói dịch vụ | `PAGE-04`, `PAGE-10`, `PAGE-26` | `GET /api/v1/tours/{slug}` (`packages[]`) | `QG-C` |
| `FR-16` | Quy trình đặt tour đầu-cuối | `PAGE-10` (`/checkout`) | `POST /api/v1/bookings/holds` | `TC-03`, `TC-15` |
| `FR-17` | Kiểm soát số chỗ & TTL Hold | `PAGE-10` (`/checkout`), `PAGE-11` | `POST /api/v1/bookings/holds` (`Idempotency-Key`) | `TC-02`, `TC-03`, `TC-08`, `TC-13` |
| `FR-18` | Thông tin khách & người giám hộ | `PAGE-10` (`/checkout`) | `POST /api/v1/bookings/holds` (`guests[]`) | `TC-15` |
| `FR-19` | Tính giá VND server & Snapshot | `PAGE-10` (`/checkout`) | `POST /api/v1/bookings/quote`, `POST /api/v1/bookings/holds` | `TC-04`, `TC-07`, `TC-16` |
| `FR-20` | Máy trạng thái đơn đặt tour | `PAGE-12`, `PAGE-13`, `PAGE-14`, `PAGE-26` | `GET /api/v1/me/bookings/{bookingId}` | `TC-05`, `TC-08`, `TC-09` |
| `FR-21` | Phương thức thanh toán (QR/Cọc) | `PAGE-11` (`/payment`) | `POST /api/v1/payments/intents` | `TC-05` |
| `FR-22` | Xử lý giao dịch & Webhook HMAC | `PAGE-11` (`/payment`), `PAGE-12` | `POST /api/v1/webhooks/payment/{provider}` | `TC-05`, `TC-06`, `TC-07`, `TC-08` |
| `FR-23` | Hủy tour và hoàn tiền | `PAGE-14` (`/my-bookings/[id]`), `PAGE-26` | `POST /api/v1/me/bookings/{bookingId}/cancel`, `POST /api/v1/admin/refunds/{refundId}/approve` | `TC-09`, `TC-10`, `TC-14` |
| `FR-24` | Xác nhận đặt tour & Mã QR | `PAGE-12` (`/booking-confirmation`), `PAGE-14` | `GET /api/v1/bookings/{bookingId}/confirmation/` (owner/staff; server-signed `qrPayload`) và `GET /api/v1/bookings/confirmations/{token}/` (public scanner, không trả PII) | `QG-C` |
| `FR-25` | Authentication | `PAGE-17` (`/login`), `PAGE-18` (`/register`) | `POST /api/v1/auth/register`, `/login`, `/logout`, `/forgot-password`, `/reset-password` | `TC-12` |
| `FR-26` | Hồ sơ cá nhân & Quyền riêng tư | `PAGE-16` (`/profile`) | `GET/PATCH /api/v1/me`, `GET /api/v1/me/privacy-export`, `POST /api/v1/me/delete-request` | `QG-D` |
| `FR-27` | Quản lý đơn đặt tour của khách | `PAGE-13` (`/my-bookings`), `PAGE-14` | `GET /api/v1/me/bookings`, `GET /api/v1/me/bookings/{bookingId}` | `TC-09` |
| `FR-28` | Tour yêu thích | `PAGE-15` (`/favorites`) | `GET /api/v1/me/favorites`, `POST/DELETE /api/v1/me/favorites/{tourId}` | `QG-C` |
| `FR-29` | Review và Rating xác thực | `PAGE-04` (`/tours/[slug]`), `PAGE-14` | `POST /api/v1/tours/{slug}/reviews` | `QG-C` |
| `FR-30` | Thông báo In-app & Email Outbox | `PAGE-13`..`PAGE-16` | `GET /api/v1/me/notifications`, `PATCH /api/v1/me/notifications/{id}/read` | `TC-14` |
| `FR-31` | Chăm sóc khách hàng & Ticket | `PAGE-21` (`/contact`), `PAGE-23` (`/faq`) | `POST /api/v1/support/tickets`, `GET /api/v1/cms/pages/faq` | `QG-C` |
| `FR-32` | Admin Dashboard thống kê thực | `PAGE-26` (`/admin`) | `GET /api/v1/admin/dashboard/metrics` | `TC-12` |
| `FR-33` | Admin Quản lý tour & kiểm duyệt | `PAGE-26` (`/admin`) | `GET/POST/PATCH /api/v1/admin/tours`, `POST /api/v1/admin/tours/{id}/approve`, `POST /api/v1/admin/departures/{id}/cancel-safety` | `TC-14`, `TC-16` |
| `FR-34` | Admin Quản lý điểm đến & danh mục | `PAGE-26` (`/admin`) | `GET/POST/PATCH /api/v1/admin/destinations`, `/api/v1/admin/activities` | `TC-12` |
| `FR-35` | Admin Quản lý đơn & hoàn tiền | `PAGE-26` (`/admin`) | `GET /api/v1/admin/bookings`, `POST /api/v1/admin/bookings/{id}/reconcile`, `POST /api/v1/admin/refunds/{refundId}/approve` | `TC-07`, `TC-08`, `TC-10` |
| `FR-36` | Admin Quản lý khách hàng | `PAGE-26` (`/admin`) | `GET /api/v1/admin/customers` | `TC-12` |
| `FR-37` | Admin Quản lý đối tác & đối soát | `PAGE-26` (`/admin`), `PAGE-25` | `GET /api/v1/admin/partners`, `PATCH /api/v1/admin/partners/{id}/verify` | `TC-11` |
| `FR-38` | Admin Quản lý khuyến mãi (Voucher) | `PAGE-26` (`/admin`), `PAGE-10` | `GET/POST/PATCH /api/v1/admin/coupons` | `TC-04` |
| `FR-39` | CMS Quản lý nội dung & SEO | `PAGE-19`..`PAGE-24`, `PAGE-26` | `GET/POST/PATCH /api/v1/admin/cms/*`, `GET /api/v1/posts`, `GET /api/v1/cms/pages/{slug}` | `QG-D` (XSS) |
| `FR-40` | Báo cáo & xuất dữ liệu CSV/Excel | `PAGE-26` (`/admin`) | `GET /api/v1/admin/reports/export` | `TC-12` |
| `FR-41` | Phân quyền RBAC & Nhật ký Audit | `PAGE-26` (`/admin`) | `GET /api/v1/admin/audit-logs`, `POST /api/v1/admin/roles/assign`, `POST /api/v1/auth/mfa/verify` | `TC-11`, `TC-12` |
| `FR-42` | Partner Portal (Multi-tenant) | `PAGE-25` (`/partner`) | `GET/POST/PATCH /api/v1/partner/profile`, `/tours`, `/departures`, `/bookings`, `/reviews/{id}/reply`, `/settlements` | `TC-11` |


---

## Phần Bổ Sung: API Contract — Bộ Lọc Tour, Tìm Kiếm Toàn Hệ Thống, Hướng Dẫn Viên & Cộng Đồng (2026-12-03)

### 1. Bộ lọc Tour & Tìm kiếm toàn hệ thống
- `GET /api/v1/tours/filter-options/` — Trả về tùy chọn lọc thực từ PostgreSQL (`provinces`, `destinations`, `departureCities`, `activities`, `guides`, `fitnessLevels`, `priceRanges`, `durationOptions`).
- `GET /api/v1/search/?q=...` — Tìm kiếm toàn hệ thống (hỗ trợ tiếng Việt có dấu/không dấu, rate-limited), trả về 4 nhóm dữ liệu công khai: `tours`, `destinations`, `guides`, `communityPosts`.

### 2. Hướng dẫn viên & Phân công theo lịch khởi hành
- `GET /api/v1/guides/` — Danh sách hướng dẫn viên công khai có lọc (`region`, `specialty`, `language`, `tourType`, `minRating`, `activeOnly`, `q`) và phân trang.
- `GET /api/v1/guides/{slug}/` — Hồ sơ chi tiết công khai (chỉ chứng chỉ `is_public=True`, không lộ liên hệ/giấy tờ riêng tư, kèm `upcomingTours`, `completedTours`).
- `GET /api/v1/guides/{slug}/tours/` — Danh sách tour mà hướng dẫn viên đang đảm nhận / đã hoàn thành.
- `GET /api/v1/departures/{id}/guides/` — Danh sách người dẫn đoàn đang được phân công cho lịch khởi hành.
- `GET/POST /api/v1/guides/manage/`, `PATCH/DELETE /api/v1/guides/manage/{id}/`, `POST /api/v1/guides/manage/{id}/account/`, `POST /api/v1/departures/{id}/guides/assign/`, `DELETE /api/v1/departures/{id}/guides/{assignment_id}/` — Quản trị, liên kết tài khoản & phân công hướng dẫn viên (RBAC Admin+MFA / Partner theo tenant, kiểm tra trùng lịch khởi hành).
- `GET/POST/PATCH /api/v1/guides/me/`, `POST /api/v1/guides/me/images/`, `DELETE /api/v1/guides/me/images/{image_id}/`, `GET /api/v1/guides/images/{image_id}/` — Hồ sơ hướng dẫn viên tự quản lý (tạo/cập nhật thông tin dẫn đoàn với trạng thái `UNVERIFIED` trung thực; tải/xóa ảnh chân dung `AVATAR`, ảnh bìa `COVER`, bộ ảnh hoạt động `GALLERY` kiểm tra chặt MIME/kích thước).

### 3. Cộng đồng trải nghiệm & Kiểm duyệt
- `GET/POST /api/v1/community/posts/` — Feed bài viết công khai (`tab=latest|featured|following`, `topic`, `mine=true`, `bookmarked=true`, `q`) & tạo bài viết (hỗ trợ văn bản, chỉ hình ảnh, hoặc kết hợp; tối đa 6 ảnh kiểm tra MIME/size, trạng thái `DRAFT` hoặc `PENDING`).
- `GET/PATCH/DELETE /api/v1/community/posts/{id}/` — Chi tiết / sửa / xóa bài viết (kiểm tra quyền sở hữu; bài `PUBLISHED` sửa nội dung tự quay lại `PENDING`; bài ẩn/chờ duyệt không lộ qua API công khai).
- `GET /api/v1/community/images/{id}/` — Trả ảnh bài viết theo đúng quyền hiển thị của bài viết.
- `GET/POST /api/v1/community/posts/{id}/comments/`, `PATCH/DELETE /api/v1/community/comments/{id}/`, `GET /api/v1/community/comment-images/{id}/` — Bình luận và trả lời bình luận hỗ trợ đính kèm tối đa 4 hình ảnh (chỉ ảnh hoặc ảnh + văn bản, kiểm tra MIME/size).
- `POST/DELETE /api/v1/community/posts/{id}/reactions/` — Thích / bỏ thích (atomic).
- `POST/DELETE /api/v1/community/posts/{id}/bookmarks/` — Lưu / bỏ lưu bài viết (atomic).
- `POST /api/v1/community/posts/{id}/reports/` — Báo cáo bài viết hoặc bình luận vi phạm.
- `POST/DELETE /api/v1/community/users/{user_id}/follow/` — Theo dõi / bỏ theo dõi tác giả.
- `GET /api/v1/community/moderation/posts/`, `POST /api/v1/community/moderation/posts/{id}/action/`, `GET /api/v1/community/moderation/reports/`, `POST /api/v1/community/moderation/reports/{id}/resolve/` — Kiểm duyệt cộng đồng kèm `AuditLog`.
