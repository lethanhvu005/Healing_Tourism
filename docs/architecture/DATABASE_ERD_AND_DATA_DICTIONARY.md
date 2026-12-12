# KIẾN TRÚC CƠ SỞ DỮ LIỆU POSTGRESQL, SƠ ĐỒ ERD & TỪ ĐIỂN DỮ LIỆU (DATABASE ARCHITECTURE, ERD & DATA DICTIONARY) — HEALING TOURISM

> **Mã tài liệu**: `DB-HT-0301` | **Phiên bản**: `1.0.0` | **Ngày lập**: `2026-11-29`  
> **Task ID**: `TASK-0301` (Phase 03 — Gate `PG-03`) | **Owner**: `backend-engineer` (`system-database-architect` + `senior-backend-engineer`)  
> **Tham chiếu**: `SRS.docx` Mục 15 (`users`..`audit_logs`), [`BUSINESS_AND_SYSTEM_ANALYSIS.md`](../specs/BUSINESS_AND_SYSTEM_ANALYSIS.md), [`SYSTEM_ARCHITECTURE.md`](./SYSTEM_ARCHITECTURE.md), `.agents/rules/02-architecture-code.md`, `03-security-privacy.md`, `04-booking-payments.md`

---

## MỤC LỤC
1. [Quy chuẩn Thiết kế Cơ sở Dữ liệu PostgreSQL 16 & Bất biến Cấp độ Lưu trữ](#1-quy-chuẩn-thiết-kế-cơ-sở-dữ-liệu-postgresql-16--bất-biến-cấp-độ-lưu-trữ)
2. [Sơ đồ Quan hệ Thực thể Tổng thể (`Mermaid erDiagram — 28+ Normalized Tables`)](#2-sơ-đồ-quan-hệ-thực-thể-tổng-thể-mermaid-erdiagram--28-normalized-tables)
3. [Từ điển Dữ liệu Chi tiết (Data Dictionary) theo 7 Phân nhóm Nghiệp vụ](#3-từ-điển-dữ-liệu-chi-tiết-data-dictionary-theo-7-phân-nhóm-nghiệp-vụ)
4. [Chiến lược Đánh Chỉ mục Hiệu năng Cao (Composite & Partial Indexes)](#4-chiến-lược-đánh-chỉ-mục-hiệu-năng-cao-composite--partial-indexes)
5. [Các Mẫu Câu lệnh SQL Giao dịch Chuẩn (Parameterized Transactional SQL Templates)](#5-các-mẫu-câu-lệnh-sql-giao-dịch-chuẩn-parameterized-transactional-sql-templates)
6. [Kế hoạch Migration theo Mô hình Expand / Contract & Quy trình Rollback An toàn](#6-kế-hoạch-migration-theo-mô-hình-expand--contract--quy-trình-rollback-an-toàn)

---

## 1. Quy chuẩn Thiết kế Cơ sở Dữ liệu PostgreSQL 16 & Bất biến Cấp độ Lưu trữ

1. **Tiền tệ VND Số nguyên Chính xác (`INV-01 — BIGINT VND Only`)**:
   - Toàn bộ các cột lưu trữ giá tiền, phụ phí, giảm giá, tổng thanh toán, số tiền đã thu, tiền hoàn, hoa hồng và đối soát bắt buộc sử dụng kiểu **`BIGINT`** (đơn vị: Đồng Việt Nam `VND`), kèm ràng buộc `CHECK (... >= 0)`.
   - **0 cột tiền tệ** dùng `FLOAT`, `REAL`, hoặc `DOUBLE PRECISION`.
2. **Thời gian UTC & Ngày Khởi hành Địa phương (`INV-02`)**:
   - Mọi dấu thời gian sự kiện (`created_at`, `updated_at`, `expires_at`, `paid_at`, `booking_cutoff_at`, `revoked_at`, `processed_at`) dùng kiểu **`TIMESTAMPTZ`** lưu ở chuẩn **UTC**.
   - Ngày khởi hành, ngày kết thúc chuyến đi và ngày sinh hành khách (`start_date`, `end_date`, `birth_date`, `period_start_date`, `period_end_date`) dùng kiểu **`DATE`** địa phương (`Asia/Ho_Chi_Minh`).
3. **Khóa chính, Định danh & Toàn vẹn Tham chiếu (`Referential Integrity`)**:
   - Sử dụng **`UUID`** (`DEFAULT gen_random_uuid()`) cho khóa chính (`id`) của các bảng thực thể để ngăn chặn tấn công dò quét ID tuần tự (IDOR enumeration).
   - Các mã tra cứu nghiệp vụ hiển thị cho người dùng (`booking_code`, `ticket_code`, `settlement_code`) dùng định dạng có entropy kèm ràng buộc `UNIQUE` (ví dụ: `HT-20261129-8F3K9A`).
   - Toàn bộ khóa ngoại liên quan đến đơn hàng, lịch khởi hành, thanh toán, hoàn tiền và đối tác bắt buộc dùng **`ON DELETE RESTRICT`** để không bao giờ mất lịch sử tài chính.
4. **Ràng buộc Toàn vẹn Giao dịch Cấp độ DB (`INV-03` .. `INV-07`)**:
   - **Chống Overbooking (`INV-03`)**: Ràng buộc `CHECK (confirmed_seats >= 0 AND active_hold_seats >= 0 AND confirmed_seats + active_hold_seats <= max_capacity)` đặt trực tiếp trên bảng `tour_departures`.
   - **Snapshot Bất biến (`INV-04`)**: Hai cột `price_snapshot_jsonb` và `policy_snapshot_jsonb` trên `bookings` được bảo vệ bằng DB trigger không cho phép thay đổi sau khi tạo (`TC-16`).
   - **Chống Xử lý Trùng (`INV-05`)**: `UNIQUE (user_id, operation, idempotency_key)` trên `idempotency_records` và `UNIQUE (provider, provider_event_id)` trên `transactions` (`TC-06`, `TC-13`).
   - **Trần Hoàn tiền (`INV-07`)**: Ràng buộc `CHECK (refunded_amount_vnd >= 0 AND refunded_amount_vnd <= paid_amount_vnd)` trên `bookings` kết hợp trigger kiểm tra trên `refunds` (`TC-10`).
   - **Nhật ký Kiểm toán Bất biến (`FR-41`)**: Trigger `trg_audit_logs_immutable` chặn mọi lệnh `UPDATE` và `DELETE` trên bảng `audit_logs`.

---

## 2. Sơ đồ Quan hệ Thực thể Tổng thể (`Mermaid erDiagram — 28+ Normalized Tables`)

```mermaid
erDiagram
    users ||--o| profiles : "1:1 profile"
    users ||--o{ user_roles : "assigned"
    roles ||--o{ user_roles : "grants"
    roles ||--o{ role_permissions : "contains"
    permissions ||--o{ role_permissions : "mapped_to"
    users ||--o{ user_sessions : "authenticates"
    users ||--o| partners : "owns_tenant"

    partners ||--o{ tours : "organizes"
    destinations ||--o{ tours : "hosts"
    tours ||--|| safety_requirements : "enforces_1:1"
    tours ||--o{ tour_activities : "categorized_by"
    activities ||--o{ tour_activities : "classifies"
    tours ||--o{ tour_images : "displays"
    tours ||--o{ tour_itineraries : "schedules_days"
    tours ||--o{ tour_packages : "offers_tiers"
    tours ||--o{ tour_departures : "opens_dates"

    tour_departures ||--o{ inventory_holds : "locks_seats"
    tour_departures ||--o{ bookings : "books_into"
    tour_packages ||--o{ bookings : "selected_tier"
    users ||--o{ bookings : "places"
    coupons ||--o{ bookings : "discounts"
    coupons ||--o{ coupon_usages : "tracks_redemption"
    users ||--o{ coupon_usages : "redeems"
    bookings ||--o| coupon_usages : "applies_in"
    bookings ||--|| inventory_holds : "backed_by_1:1"
    bookings ||--o{ booking_guests : "includes_passengers"
    bookings ||--o{ booking_status_history : "logs_transitions"
    users ||--o{ idempotency_records : "scopes_idempotency"

    bookings ||--o{ payments : "initiates"
    payments ||--o{ transactions : "records_webhook_events"
    bookings ||--o{ refunds : "requests_refund"
    payments ||--o{ refunds : "refunds_against"
    partners ||--o{ partner_settlements : "settles_period"

    tours ||--o{ reviews : "receives"
    bookings ||--o| reviews : "verifies_completed_1:1"
    users ||--o{ reviews : "authors"
    users ||--o{ favorites : "bookmarks"
    tours ||--o{ favorites : "bookmarked_in"
    users ||--o{ notifications : "receives"
    users ||--o{ support_tickets : "opens"
    bookings ||--o{ support_tickets : "references"
    users ||--o{ audit_logs : "actor"
```

---

## 3. Từ điển Dữ liệu Chi tiết (Data Dictionary) theo 7 Phân nhóm Nghiệp vụ

### Phân nhóm 1: Identity & RBAC (`users`, `profiles`, `roles`, `permissions`, `role_permissions`, `user_roles`, `user_sessions`)

#### Bảng 1: `users` (Tài khoản định danh & MFA)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh duy nhất của người dùng |
| `email` | `VARCHAR(255)` | `NOT NULL UNIQUE CHECK (email = LOWER(BTRIM(email)))` | Email đăng nhập (chuẩn hóa chữ thường) |
| `password_hash` | `TEXT` | `NULL` | Chuỗi băm mật khẩu Argon2id (`NULL` nếu chỉ dùng OAuth) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('PENDING_VERIFICATION','ACTIVE','SUSPENDED','PENDING_DELETION','ANONYMIZED'))` | Trạng thái vòng đời tài khoản |
| `email_verified_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm xác minh email (UTC) |
| `mfa_enabled` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Bắt buộc `TRUE` đối với `ADMIN` và `SUPER_ADMIN` |
| `mfa_secret_enc` | `TEXT` | `NULL` | Khóa bí mật TOTP mã hóa AES-256-GCM |
| `last_login_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm đăng nhập gần nhất (UTC) |
| `deletion_requested_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm yêu cầu xóa tài khoản (`FR-26`, `NFR-08`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo bản ghi (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật bản ghi (UTC) |

#### Bảng 2: `profiles` (Hồ sơ cá nhân & Phân tách Consent — `FR-26`, `NFR-08`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE` | Khóa chính kiêm FK 1:1 tới `users` |
| `full_name` | `VARCHAR(150)` | `NOT NULL` | Họ và tên khách hàng |
| `phone` | `VARCHAR(25)` | `NULL` | Số điện thoại liên hệ |
| `avatar_url` | `TEXT` | `NULL` | Đường dẫn ảnh đại diện |
| `birth_date` | `DATE` | `NULL` | Ngày sinh địa phương |
| `emergency_contact_name` | `VARCHAR(150)` | `NULL` | Họ tên người liên hệ khẩn cấp |
| `emergency_contact_phone` | `VARCHAR(25)` | `NULL` | Số điện thoại liên hệ khẩn cấp |
| `transactional_email_opt_in` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Nhận thông báo giao dịch & cảnh báo an toàn bắt buộc |
| `marketing_consent_accepted` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Consent tiếp thị tách biệt (mặc định `FALSE` — Opt-in) |
| `marketing_consent_updated_at` | `TIMESTAMPTZ` | `NULL` | Dấu thời gian thay đổi consent tiếp thị gần nhất |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật hồ sơ (UTC) |

#### Bảng 3: `roles` (6 Vai trò hệ thống — `FR-41`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh vai trò |
| `code` | `VARCHAR(32)` | `NOT NULL UNIQUE CHECK (code IN ('GUEST','CUSTOMER','PARTNER','STAFF','ADMIN','SUPER_ADMIN'))` | Mã vai trò chuẩn hóa |
| `name` | `VARCHAR(100)` | `NOT NULL` | Tên vai trò hiển thị |
| `description` | `TEXT` | `NULL` | Mô tả phạm vi quyền hạn |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |

#### Bảng 4: `permissions` (Danh mục quyền hạn nguyên tử)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh quyền |
| `code` | `VARCHAR(100)` | `NOT NULL UNIQUE` | Mã quyền (`catalog:approve_publish`, `booking:reconcile_exception`, `refund:approve`...) |
| `module` | `VARCHAR(32)` | `NOT NULL` | Tên module sở hữu (`catalog`, `identity`, `inventory`, `booking`, `payment`, `content`, `support`, `partner`) |
| `description` | `TEXT` | `NULL` | Mô tả chi tiết quyền |

#### Bảng 5: `role_permissions` (Ánh xạ N-N giữa Role và Permission)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `role_id` | `UUID` | `NOT NULL REFERENCES roles(id) ON DELETE CASCADE` | Khóa ngoại tới `roles` |
| `permission_id` | `UUID` | `NOT NULL REFERENCES permissions(id) ON DELETE CASCADE` | Khóa ngoại tới `permissions` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm gán quyền (`PRIMARY KEY (role_id, permission_id)`) |

#### Bảng 6: `user_roles` (Ánh xạ N-N giữa User và Role)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Người dùng được gán vai trò |
| `role_id` | `UUID` | `NOT NULL REFERENCES roles(id) ON DELETE RESTRICT` | Vai trò được gán |
| `assigned_by` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Quản trị viên cấp quyền |
| `assigned_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cấp quyền (`PRIMARY KEY (user_id, role_id)`) |

#### Bảng 7: `user_sessions` (Quản lý phiên đăng nhập & trạng thái MFA)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh phiên |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Chủ sở hữu phiên |
| `token_hash` | `VARCHAR(128)` | `NOT NULL UNIQUE` | Bản băm `SHA-256` của session token |
| `mfa_verified` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Đánh dấu phiên đã vượt qua thử thách TOTP MFA |
| `ip_hash` | `VARCHAR(64)` | `NULL` | Bản băm HMAC địa chỉ IP |
| `user_agent` | `VARCHAR(255)` | `NULL` | Thông tin trình duyệt/thiết bị |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Thời điểm hết hạn phiên (UTC) |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm thu hồi phiên tức thời |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm khởi tạo phiên (UTC) |

---

### Phân nhóm 2: Partner & Safety (`partners`, `safety_requirements`)

#### Bảng 8: `partners` (Đơn vị tổ chức / Đối tác lữ hành Multi-Tenant — `FR-37`, `FR-42`, `TC-11`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh Tenant của đối tác (`partner_id`) |
| `owner_user_id` | `UUID` | `NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT` | Tài khoản đại diện pháp lý của đối tác |
| `company_name` | `VARCHAR(200)` | `NOT NULL` | Tên pháp lý doanh nghiệp lữ hành |
| `slug` | `VARCHAR(160)` | `NOT NULL UNIQUE` | Đường dẫn định danh đối tác |
| `tax_code` | `VARCHAR(50)` | `NOT NULL UNIQUE` | Mã số thuế doanh nghiệp |
| `travel_license_no` | `VARCHAR(100)` | `NOT NULL` | Số giấy phép kinh doanh lữ hành |
| `license_document_private_key` | `TEXT` | `NULL` | Khóa đối tượng lưu trên Private Storage (truy cập qua Pre-signed URL) |
| `verification_status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'PENDING' CHECK (verification_status IN ('PENDING','UNDER_REVIEW','VERIFIED','REJECTED','SUSPENDED'))` | Chỉ `VERIFIED` mới được xuất bản tour (`INV-08`) |
| `commission_rate_bps` | `INT` | `NOT NULL DEFAULT 1200 CHECK (commission_rate_bps BETWEEN 0 AND 10000)` | Tỷ lệ hoa hồng nền tảng tính theo basis points (`1200 = 12.00%`) |
| `verified_by` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Admin phê duyệt hồ sơ pháp lý |
| `verified_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm phê duyệt (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 9: `safety_requirements` (Hồ sơ điều kiện tham gia & an toàn 1:1 với Tour — Mục 13 SRS, `TC-14`, `TC-15`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `tour_id` | `UUID` | `PRIMARY KEY REFERENCES tours(id) ON DELETE CASCADE` | Khóa chính kiêm FK 1:1 tới `tours` |
| `fitness_level` | `VARCHAR(32)` | `NOT NULL CHECK (fitness_level IN ('EASY','MODERATE','CHALLENGING','EXTREME'))` | Mức độ vận động thể chất |
| `min_age` | `INT` | `NOT NULL DEFAULT 0 CHECK (min_age >= 0)` | Độ tuổi tối thiểu tại ngày khởi hành (`TC-15`) |
| `max_age` | `INT` | `NOT NULL DEFAULT 80 CHECK (max_age >= min_age AND max_age <= 100)` | Độ tuổi tối đa tại ngày khởi hành (`TC-15`) |
| `require_guardian_consent` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Bắt buộc có người giám hộ hợp pháp đi kèm nếu khách `< 18 tuổi` (`TC-15`) |
| `swimming_required` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Yêu cầu kỹ năng bơi hoặc áo phao bắt buộc |
| `insurance_included` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Tour có bao gồm bảo hiểm du lịch |
| `insurance_coverage_vnd` | `BIGINT` | `NOT NULL DEFAULT 100000000 CHECK (insurance_coverage_vnd >= 0)` | Mức bảo hiểm tối đa/khách bằng số nguyên VND (`BIGINT`) |
| `guide_to_guest_ratio` | `VARCHAR(20)` | `NOT NULL DEFAULT '1:10'` | Tỷ lệ người dẫn đường / số lượng khách |
| `health_contraindications` | `TEXT` | `NOT NULL` | Chống chỉ định sức khỏe (bệnh tim mạch, huyết áp, sợ độ cao...) |
| `weather_cancellation_policy` | `TEXT` | `NOT NULL` | Chính sách hủy/đổi lịch & hoàn 100% khi thời tiết nguy hiểm (`TC-14`) |
| `medical_disclaimer` | `TEXT` | `NOT NULL` | Tuyên bố miễn trừ: Không phải dịch vụ điều trị bệnh lý y khoa (`INV-08`) |
| `verified_by_admin_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Admin đã thẩm định hồ sơ an toàn |
| `verified_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm thẩm định an toàn (UTC) |

---

### Phân nhóm 3: Catalog & Taxonomy (`destinations`, `activities`, `tours`, `tour_activities`, `tour_images`, `tour_itineraries`, `tour_packages`)

#### Bảng 10: `destinations` (Điểm đến & Tọa độ bản đồ đã xác minh — `FR-06`, `FR-12`, `FR-34`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh điểm đến |
| `name` | `VARCHAR(150)` | `NOT NULL` | Tên điểm đến (Đà Lạt, Tây Bắc, Ninh Bình, Quảng Bình...) |
| `slug` | `VARCHAR(160)` | `NOT NULL UNIQUE` | Đường dẫn chuẩn SEO (`/destinations/[slug]`) |
| `province` | `VARCHAR(100)` | `NOT NULL` | Tỉnh / Thành phố tại Việt Nam |
| `region` | `VARCHAR(50)` | `NOT NULL CHECK (region IN ('NORTH','CENTRAL','HIGHLANDS','SOUTH'))` | Vùng miền địa lý |
| `latitude` | `NUMERIC(9,6)` | `NOT NULL CHECK (latitude BETWEEN 8.0 AND 24.0)` | Vĩ độ địa lý trong lãnh thổ Việt Nam |
| `longitude` | `NUMERIC(9,6)` | `NOT NULL CHECK (longitude BETWEEN 102.0 AND 110.0)` | Kinh độ địa lý trong lãnh thổ Việt Nam |
| `is_safety_verified_poi` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Chỉ hiển thị trên bản đồ tương tác khi `TRUE` (`FR-12`) |
| `best_season` | `VARCHAR(120)` | `NULL` | Thời điểm lý tưởng trong năm |
| `hero_image_url` | `TEXT` | `NOT NULL` | Đường dẫn ảnh đại diện (AVIF/WebP nội bộ) |
| `summary` | `TEXT` | `NOT NULL` | Tóm tắt điểm đến |
| `description_html` | `TEXT` | `NOT NULL` | Nội dung chi tiết đã qua allowlist sanitizer |
| `is_featured` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Hiển thị nổi bật tại Trang chủ (`FR-06`) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'PUBLISHED' CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED'))` | Trạng thái hiển thị |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 11: `activities` (13 Danh mục trải nghiệm cốt lõi — `FR-04`, `FR-34`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh danh mục trải nghiệm |
| `code` | `VARCHAR(50)` | `NOT NULL UNIQUE` | Mã danh mục (`HEALING_TOURISM`, `HIKING`, `TREKKING`, `CAMPING`, `GLAMPING`...) |
| `name` | `VARCHAR(120)` | `NOT NULL` | Tên danh mục hiển thị |
| `slug` | `VARCHAR(120)` | `NOT NULL UNIQUE` | Đường dẫn chuẩn SEO (`/activities/[slug]`) |
| `icon_name` | `VARCHAR(60)` | `NOT NULL` | Tên icon trong Design System |
| `risk_tier` | `VARCHAR(20)` | `NOT NULL CHECK (risk_tier IN ('LOW','MODERATE','HIGH'))` | Phân nhóm mức độ rủi ro vận hành |
| `summary` | `TEXT` | `NOT NULL` | Mô tả ngắn danh mục |
| `hero_image_url` | `TEXT` | `NOT NULL` | Ảnh đại diện danh mục (AVIF/WebP nội bộ) |
| `sort_order` | `INT` | `NOT NULL DEFAULT 0` | Thứ tự hiển thị |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'PUBLISHED' CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED'))` | Trạng thái hiển thị |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |

#### Bảng 12: `tours` (Danh mục Tour cốt lõi — `FR-05`, `FR-08`..`11`, `FR-33`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh tour |
| `partner_id` | `UUID` | `NOT NULL REFERENCES partners(id) ON DELETE RESTRICT` | Đối tác tổ chức (`Tenant Owner`) |
| `destination_id` | `UUID` | `NOT NULL REFERENCES destinations(id) ON DELETE RESTRICT` | Điểm đến chính của tour |
| `code` | `VARCHAR(40)` | `NOT NULL UNIQUE` | Mã tour nghiệp vụ (`HT-DL-001`) |
| `title` | `VARCHAR(220)` | `NOT NULL` | Tên tour hiển thị |
| `slug` | `VARCHAR(240)` | `NOT NULL UNIQUE` | Đường dẫn chuẩn SEO (`/tours/[slug]`) |
| `subtitle` | `VARCHAR(300)` | `NULL` | Thông điệp trải nghiệm ngắn |
| `duration_days` | `INT` | `NOT NULL CHECK (duration_days >= 1)` | Số ngày |
| `duration_nights` | `INT` | `NOT NULL CHECK (duration_nights >= 0)` | Số đêm |
| `base_price_vnd` | `BIGINT` | `NOT NULL CHECK (base_price_vnd >= 0)` | Giá khởi điểm tham chiếu bằng số nguyên VND (`BIGINT`) |
| `deposit_allowed` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Cho phép thanh toán đặt cọc |
| `deposit_percent` | `INT` | `NOT NULL DEFAULT 100 CHECK (deposit_percent BETWEEN 10 AND 100)` | Tỷ lệ % đặt cọc (số nguyên `10..100`) |
| `min_group_size` | `INT` | `NOT NULL DEFAULT 1 CHECK (min_group_size >= 1)` | Số khách tối thiểu mỗi đoàn |
| `max_group_size` | `INT` | `NOT NULL CHECK (max_group_size >= min_group_size)` | Số khách tối đa chuẩn mỗi đoàn |
| `cancellation_policy_jsonb` | `JSONB` | `NOT NULL` | Cấu hình bậc hoàn hủy hiện hành của tour (sẽ được copy vào snapshot khi đặt) |
| `inclusions_jsonb` | `JSONB` | `NOT NULL DEFAULT '[]'` | Danh sách hạng mục dịch vụ bao gồm |
| `exclusions_jsonb` | `JSONB` | `NOT NULL DEFAULT '[]'` | Danh sách hạng mục không bao gồm |
| `overview_html` | `TEXT` | `NOT NULL` | Bài giới thiệu chi tiết đã qua allowlist sanitizer |
| `is_featured` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Hiển thị trong khối Tour nổi bật (`FR-05`) |
| `verified_rating_avg` | `NUMERIC(3,2)` | `NOT NULL DEFAULT 0.00 CHECK (verified_rating_avg BETWEEN 0 AND 5)` | Điểm trung bình từ các đánh giá đã xác thực (`FR-29`) |
| `verified_review_count` | `INT` | `NOT NULL DEFAULT 0 CHECK (verified_review_count >= 0)` | Tổng số đánh giá đã xác thực |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PENDING_REVIEW','PUBLISHED','SUSPENDED_SAFETY','ARCHIVED'))` | Trạng thái vòng đời tour |
| `published_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm xuất bản (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 13: `tour_activities` (Bảng nối N-N giữa Tour và Danh mục trải nghiệm)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE CASCADE` | Khóa ngoại tới `tours` |
| `activity_id` | `UUID` | `NOT NULL REFERENCES activities(id) ON DELETE RESTRICT` | Khóa ngoại tới `activities` |
| `is_primary` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Đánh dấu danh mục trải nghiệm chính (`PRIMARY KEY (tour_id, activity_id)`) |

#### Bảng 14: `tour_images` (Bộ sưu tập hình ảnh Tour — `FR-11`, `NFR-01`, `NFR-04`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh hình ảnh |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE CASCADE` | Tour sở hữu ảnh |
| `image_url` | `TEXT` | `NOT NULL` | Đường dẫn ảnh nội bộ định dạng WebP/AVIF |
| `alt_text` | `VARCHAR(255)` | `NOT NULL CHECK (LENGTH(BTRIM(alt_text)) > 0)` | Mô tả ảnh bắt buộc đạt chuẩn WCAG 2.2 AA |
| `width` | `INT` | `NOT NULL CHECK (width > 0)` | Chiều rộng cố định chống CLS |
| `height` | `INT` | `NOT NULL CHECK (height > 0)` | Chiều cao cố định chống CLS |
| `is_cover` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Ảnh bìa chính của tour |
| `sort_order` | `INT` | `NOT NULL DEFAULT 0` | Thứ tự hiển thị trong gallery |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tải lên (UTC) |

#### Bảng 15: `tour_itineraries` (Lịch trình chi tiết từng ngày — `FR-11`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh ngày lịch trình |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE CASCADE` | Tour tương ứng (`UNIQUE (tour_id, day_number)`) |
| `day_number` | `INT` | `NOT NULL CHECK (day_number >= 1)` | Thứ tự ngày (`Ngày 1`, `Ngày 2`...) |
| `title` | `VARCHAR(200)` | `NOT NULL` | Tiêu đề hoạt động trong ngày |
| `description_html` | `TEXT` | `NOT NULL` | Nội dung chi tiết đã qua allowlist sanitizer |
| `meals_included` | `VARCHAR(100)` | `NULL` | Các bữa ăn bao gồm (`Sáng, Trưa, Tối`) |
| `accommodation_info` | `VARCHAR(200)` | `NULL` | Thông tin nơi nghỉ đêm (Homestay / Lều Glamping) |
| `safety_notes` | `TEXT` | `NULL` | Lưu ý an toàn địa hình/thời tiết riêng cho ngày này |

#### Bảng 16: `tour_packages` (Gói dịch vụ & Bảng giá VND theo đối tượng — `FR-15`, `FR-19`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh gói dịch vụ |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE CASCADE` | Tour sở hữu gói (`UNIQUE (tour_id, code)`) |
| `code` | `VARCHAR(50)` | `NOT NULL` | Mã gói (`STANDARD`, `GLAMPING_VIP`, `PRIVATE_RETREAT`) |
| `name` | `VARCHAR(150)` | `NOT NULL` | Tên gói hiển thị |
| `adult_price_vnd` | `BIGINT` | `NOT NULL CHECK (adult_price_vnd >= 0)` | Đơn giá người lớn bằng số nguyên VND (`BIGINT`) |
| `child_price_vnd` | `BIGINT` | `NOT NULL CHECK (child_price_vnd >= 0)` | Đơn giá trẻ em bằng số nguyên VND (`BIGINT`) |
| `infant_price_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (infant_price_vnd >= 0)` | Đơn giá trẻ sơ sinh bằng số nguyên VND (`BIGINT`) |
| `single_supplement_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (single_supplement_vnd >= 0)` | Phụ thu phòng/lều đơn mỗi khách (`BIGINT VND`) |
| `benefits_jsonb` | `JSONB` | `NOT NULL DEFAULT '[]'` | Danh sách quyền lợi của gói |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Trạng thái mở bán gói |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

---

### Phân nhóm 4: Inventory & Departures (`tour_departures`, `inventory_holds`)

#### Bảng 17: `tour_departures` (Lịch khởi hành & Kiểm soát tồn chỗ nguyên tử — `FR-14`, `FR-17`, `TC-02`, `TC-03`, `TC-14`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh lịch khởi hành |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE RESTRICT` | Tour tương ứng |
| `start_date` | `DATE` | `NOT NULL` | Ngày khởi hành địa phương (`DATE`) |
| `end_date` | `DATE` | `NOT NULL CHECK (end_date >= start_date)` | Ngày kết thúc địa phương (`DATE`) |
| `booking_cutoff_at` | `TIMESTAMPTZ` | `NOT NULL` | Thời điểm khóa sổ nhận đặt chỗ (UTC) |
| `min_capacity` | `INT` | `NOT NULL DEFAULT 1 CHECK (min_capacity >= 1)` | Số khách tối thiểu để đoàn khởi hành |
| `max_capacity` | `INT` | `NOT NULL CHECK (max_capacity >= min_capacity)` | Tổng sức chứa tối đa của lịch khởi hành |
| `confirmed_seats` | `INT` | `NOT NULL DEFAULT 0 CHECK (confirmed_seats >= 0)` | Số chỗ đã xác nhận thanh toán thành công |
| `active_hold_seats` | `INT` | `NOT NULL DEFAULT 0 CHECK (active_hold_seats >= 0)` | Số chỗ đang giữ tạm thời có TTL (`ACTIVE`) |
| `price_modifier_vnd` | `BIGINT` | `NOT NULL DEFAULT 0` | Điều chỉnh tăng/giảm giá theo ngày lễ/mùa (`BIGINT VND`) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'OPEN' CHECK (status IN ('SCHEDULED','OPEN','SOLD_OUT','CLOSED','IN_PROGRESS','COMPLETED','CANCELLED_WEATHER','SUSPENDED_SAFETY'))` | Trạng thái lịch khởi hành |
| `cancellation_reason` | `TEXT` | `NULL` | Lý do hủy lịch (nếu hủy do thời tiết/an toàn `TC-14`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |
| **Table Constraint** | `CHECK` | `CONSTRAINT chk_departure_capacity_no_oversell CHECK (confirmed_seats + active_hold_seats <= max_capacity)` | **Ràng buộc chống Overbooking cấp độ DB (`INV-03`)** |

#### Bảng 18: `inventory_holds` (Giữ chỗ tạm thời có TTL 15 phút — `FR-17`, `TC-03`, `TC-08`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bản ghi giữ chỗ |
| `departure_id` | `UUID` | `NOT NULL REFERENCES tour_departures(id) ON DELETE RESTRICT` | Lịch khởi hành được giữ chỗ |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Khách hàng giữ chỗ |
| `seat_count` | `INT` | `NOT NULL CHECK (seat_count >= 1)` | Số lượng ghế được khóa trong `active_hold_seats` |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','CONVERTED','EXPIRED','RELEASED'))` | Trạng thái vòng đời của giữ chỗ |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Thời hạn hết hiệu lực (`NOW() + INTERVAL '15 minutes'`) |
| `converted_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm chuyển thành `CONFIRMED` |
| `released_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm giải phóng ghế về pool (`EXPIRED` hoặc `RELEASED`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo giữ chỗ (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

---

### Phân nhóm 5: Booking, Promotions & Idempotency (`coupons`, `coupon_usages`, `bookings`, `booking_guests`, `booking_status_history`, `idempotency_records`)

#### Bảng 19: `coupons` (Mã giảm giá & Khuyến mãi — `FR-38`, `TC-04`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh mã giảm giá |
| `code` | `VARCHAR(40)` | `NOT NULL UNIQUE CHECK (code = UPPER(BTRIM(code)))` | Mã voucher viết hoa (`HEALING200K`) |
| `title` | `VARCHAR(160)` | `NOT NULL` | Tên chương trình khuyến mãi |
| `discount_type` | `VARCHAR(20)` | `NOT NULL CHECK (discount_type IN ('FIXED_VND','PERCENTAGE'))` | Giảm theo số tiền VND hoặc tỷ lệ % |
| `discount_value` | `BIGINT` | `NOT NULL CHECK (discount_value > 0)` | Giá trị giảm (`VND` hoặc `%` từ `1..100`) |
| `max_discount_vnd` | `BIGINT` | `NULL CHECK (max_discount_vnd IS NULL OR max_discount_vnd >= 0)` | Trần giảm tối đa bằng VND (`BIGINT`) |
| `min_order_amount_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (min_order_amount_vnd >= 0)` | Giá trị đơn tối thiểu được áp dụng (`BIGINT VND`) |
| `max_uses` | `INT` | `NOT NULL CHECK (max_uses >= 1)` | Tổng số lượt dùng tối đa toàn hệ thống |
| `used_count` | `INT` | `NOT NULL DEFAULT 0 CHECK (used_count >= 0 AND used_count <= max_uses)` | Số lượt đang được giữ/đã dùng (`<= max_uses`) |
| `max_uses_per_user` | `INT` | `NOT NULL DEFAULT 1 CHECK (max_uses_per_user >= 1)` | Giới hạn lượt dùng trên mỗi tài khoản khách hàng |
| `starts_at` | `TIMESTAMPTZ` | `NOT NULL` | Thời điểm bắt đầu hiệu lực (UTC) |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL CHECK (expires_at > starts_at)` | Thời điểm hết hạn (UTC) |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Cờ bật/tắt nhanh bởi Admin |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 20: `coupon_usages` (Theo dõi lượt sử dụng Voucher theo khách hàng & đơn hàng — `FR-38`, `TC-04`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh lượt áp dụng mã giảm giá |
| `coupon_id` | `UUID` | `NOT NULL REFERENCES coupons(id) ON DELETE RESTRICT` | Mã giảm giá được áp dụng |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Khách hàng sử dụng mã |
| `booking_id` | `UUID` | `NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE RESTRICT` | Đơn hàng áp dụng mã (1 đơn tối đa 1 coupon) |
| `discount_amount_vnd` | `BIGINT` | `NOT NULL CHECK (discount_amount_vnd > 0)` | Số tiền VND thực tế được giảm (`BIGINT`) |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'RESERVED' CHECK (status IN ('RESERVED','COMMITTED','RELEASED'))` | `RELEASED` nếu đơn hết hạn hold hoặc hủy trước khi thanh toán |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm áp dụng (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 21: `bookings` (Đơn đặt tour & Snapshot giá/chính sách bất biến — `FR-16`..`20`, `FR-24`, `TC-16`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh đơn đặt tour |
| `booking_code` | `VARCHAR(32)` | `NOT NULL UNIQUE` | Mã đơn hiển thị (`HT-20261129-8F3K9A`) |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Khách hàng chủ đơn (`Ownership Check`) |
| `partner_id` | `UUID` | `NOT NULL REFERENCES partners(id) ON DELETE RESTRICT` | Đối tác vận hành tour (`Tenant Isolation Check`) |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE RESTRICT` | Tour đã đặt |
| `departure_id` | `UUID` | `NOT NULL REFERENCES tour_departures(id) ON DELETE RESTRICT` | Lịch khởi hành đã chọn |
| `package_id` | `UUID` | `NOT NULL REFERENCES tour_packages(id) ON DELETE RESTRICT` | Gói dịch vụ đã chọn |
| `hold_id` | `UUID` | `NOT NULL UNIQUE REFERENCES inventory_holds(id) ON DELETE RESTRICT` | Liên kết 1:1 tới lượt giữ chỗ nguyên tử |
| `coupon_id` | `UUID` | `NULL REFERENCES coupons(id) ON DELETE RESTRICT` | Mã giảm giá đã áp dụng |
| `guest_count` | `INT` | `NOT NULL CHECK (guest_count >= 1)` | Tổng số hành khách |
| `seat_count` | `INT` | `NOT NULL CHECK (seat_count >= 1)` | Tổng số ghế chiếm dụng trong pool tồn chỗ |
| `subtotal_amount_vnd` | `BIGINT` | `NOT NULL CHECK (subtotal_amount_vnd >= 0)` | Tổng tiền trước giảm giá (`BIGINT VND`) |
| `discount_amount_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (discount_amount_vnd >= 0)` | Số tiền được giảm (`BIGINT VND`) |
| `total_amount_vnd` | `BIGINT` | `NOT NULL CHECK (total_amount_vnd >= 0 AND total_amount_vnd = subtotal_amount_vnd - discount_amount_vnd)` | Tổng số tiền đơn hàng sau giảm giá (`BIGINT VND`) |
| `due_now_amount_vnd` | `BIGINT` | `NOT NULL CHECK (due_now_amount_vnd >= 0 AND due_now_amount_vnd <= total_amount_vnd)` | Số tiền cần thanh toán ngay (cọc hoặc 100% — `BIGINT VND`) |
| `paid_amount_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (paid_amount_vnd >= 0)` | Tổng số tiền thực tế đã thu (`BIGINT VND`) |
| `refunded_amount_vnd` | `BIGINT` | `NOT NULL DEFAULT 0 CHECK (refunded_amount_vnd >= 0 AND refunded_amount_vnd <= paid_amount_vnd)` | **Tổng tiền hoàn lũy kế (`<= paid_amount_vnd`, `INV-07`, `TC-10`)** |
| `payment_plan` | `VARCHAR(20)` | `NOT NULL DEFAULT 'FULL' CHECK (payment_plan IN ('FULL','DEPOSIT'))` | Phương án thanh toán toàn bộ hoặc đặt cọc |
| `price_snapshot_jsonb` | `JSONB` | `NOT NULL` | **Snapshot giá chi tiết bất biến tại thời điểm đặt (`INV-04`, `TC-16`)** |
| `policy_snapshot_jsonb` | `JSONB` | `NOT NULL` | **Snapshot điều kiện tham gia & chính sách hoàn hủy bất biến (`TC-09`, `TC-16`)** |
| `contact_full_name` | `VARCHAR(150)` | `NOT NULL` | Họ tên người liên hệ đơn hàng |
| `contact_email` | `VARCHAR(255)` | `NOT NULL` | Email nhận xác nhận và vé QR |
| `contact_phone` | `VARCHAR(25)` | `NOT NULL` | Số điện thoại liên hệ |
| `health_declaration_accepted` | `BOOLEAN` | `NOT NULL CHECK (health_declaration_accepted = TRUE)` | Cam kết đủ điều kiện sức khỏe/an toàn (`TC-15`) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'PENDING_PAYMENT' CHECK (status IN ('PENDING_PAYMENT','PENDING_CONFIRMATION','CONFIRMED','IN_PROGRESS','COMPLETED','CANCELLED','EXPIRED','EXCEPTION_RECONCILE'))` | Máy trạng thái đơn hàng (`FR-20`) |
| `qr_verification_token` | `VARCHAR(128)` | `NULL UNIQUE` | Mã xác thực vé QR chỉ sinh khi `status = 'CONFIRMED'` (`FR-24`) |
| `confirmed_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm xác nhận đơn thành công (UTC) |
| `cancelled_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm hủy đơn (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo đơn (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 22: `booking_guests` (Danh sách hành khách & Thông tin người giám hộ — `FR-18`, `TC-15`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh hành khách |
| `booking_id` | `UUID` | `NOT NULL REFERENCES bookings(id) ON DELETE CASCADE` | Đơn hàng sở hữu |
| `guest_type` | `VARCHAR(20)` | `NOT NULL CHECK (guest_type IN ('ADULT','CHILD','INFANT'))` | Phân loại khách |
| `full_name` | `VARCHAR(150)` | `NOT NULL` | Họ và tên hành khách |
| `birth_date` | `DATE` | `NOT NULL` | Ngày sinh địa phương (`DATE`) |
| `age_at_departure` | `INT` | `NOT NULL CHECK (age_at_departure >= 0)` | Tuổi tính tại ngày khởi hành `departure.start_date` (`TC-15`) |
| `gender` | `VARCHAR(20)` | `NULL` | Giới tính |
| `single_room_requested` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Có yêu cầu phòng/lều đơn |
| `dietary_notes` | `VARCHAR(300)` | `NULL` | Ghi chú ăn chay/dị ứng thực phẩm (tự động xóa sau 30 ngày kết thúc tour) |
| `guardian_name` | `VARCHAR(150)` | `NULL` | Họ tên người giám hộ hợp pháp (bắt buộc nếu `< 18 tuổi`) |
| `guardian_phone` | `VARCHAR(25)` | `NULL` | Số điện thoại người giám hộ |
| `guardian_relationship` | `VARCHAR(60)` | `NULL` | Quan hệ giám hộ (`Cha/Mẹ/Người giám hộ hợp pháp`) |
| `guardian_consent_accepted` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Xác nhận đồng ý của người giám hộ |
| **Table Constraint** | `CHECK` | `CONSTRAINT chk_minor_guardian_info CHECK (age_at_departure >= 18 OR (guardian_name IS NOT NULL AND guardian_phone IS NOT NULL AND guardian_consent_accepted = TRUE))` | **Bắt buộc thông tin giám hộ cho hành khách dưới 18 tuổi (`TC-15`)** |

#### Bảng 23: `booking_status_history` (Lịch sử chuyển trạng thái đơn hàng — `FR-20`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bản ghi lịch sử |
| `booking_id` | `UUID` | `NOT NULL REFERENCES bookings(id) ON DELETE CASCADE` | Đơn hàng tương ứng |
| `from_status` | `VARCHAR(32)` | `NULL` | Trạng thái trước đó (`NULL` khi mới khởi tạo) |
| `to_status` | `VARCHAR(32)` | `NOT NULL` | Trạng thái mới |
| `changed_by_user_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Người hoặc tiến trình thực hiện (`NULL` nếu do Webhook/Worker) |
| `reason` | `TEXT` | `NULL` | Lý do chuyển trạng thái |
| `correlation_id` | `VARCHAR(64)` | `NOT NULL` | Mã truy vết request/webhook |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm chuyển trạng thái (UTC) |

#### Bảng 24: `idempotency_records` (Kiểm soát Idempotency-Key & Request Fingerprint — `INV-05`, `TC-13`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bản ghi idempotency |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Người dùng thực hiện request |
| `operation` | `VARCHAR(64)` | `NOT NULL` | Mã thao tác (`CREATE_BOOKING_HOLD`, `CREATE_PAYMENT_INTENT`, `CANCEL_BOOKING`) |
| `idempotency_key` | `VARCHAR(128)` | `NOT NULL` | Giá trị header `Idempotency-Key` |
| `request_fingerprint` | `VARCHAR(64)` | `NOT NULL` | Bản băm `SHA-256` của canonical request body |
| `response_status_code` | `INT` | `NOT NULL` | Mã HTTP status đã trả về (`200`, `201`, `409`...) |
| `response_body_jsonb` | `JSONB` | `NOT NULL` | Nội dung JSON phản hồi đã đóng băng để replay |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Thời điểm hết hạn khóa (`NOW() + INTERVAL '24 hours'`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm ghi nhận (`UNIQUE (user_id, operation, idempotency_key)`) |

---

### Phân nhóm 6: Payment, Refund & Settlement (`payments`, `transactions`, `refunds`, `partner_settlements`)

#### Bảng 25: `payments` (Phiên thanh toán của đơn hàng — `FR-21`, `FR-22`, `TC-05`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh phiên thanh toán |
| `booking_id` | `UUID` | `NOT NULL REFERENCES bookings(id) ON DELETE RESTRICT` | Đơn hàng liên kết |
| `provider` | `VARCHAR(32)` | `NOT NULL CHECK (provider IN ('PAYOS_SANDBOX','VNPAY_SANDBOX','BANK_QR_SANDBOX'))` | Cổng thanh toán Sandbox |
| `provider_intent_ref` | `VARCHAR(128)` | `NOT NULL UNIQUE` | Mã tham chiếu phiên thanh toán tại cổng |
| `amount_vnd` | `BIGINT` | `NOT NULL CHECK (amount_vnd > 0)` | Số tiền VND yêu cầu thanh toán (`BIGINT`) |
| `currency` | `CHAR(3)` | `NOT NULL DEFAULT 'VND' CHECK (currency = 'VND')` | Đơn vị tiền tệ bắt buộc là `VND` |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'INITIATED' CHECK (status IN ('INITIATED','AUTHORIZED','SUCCEEDED','FAILED','EXPIRED','AMOUNT_MISMATCH','LATE_SUCCEEDED_RECONCILE'))` | Máy trạng thái thanh toán độc lập |
| `paid_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm cổng xác nhận thu tiền (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo phiên (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 26: `transactions` (Sổ cái sự kiện Webhook thanh toán bất biến — `FR-22`, `TC-06`, `TC-07`, `TC-08`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bút toán sổ cái |
| `payment_id` | `UUID` | `NOT NULL REFERENCES payments(id) ON DELETE RESTRICT` | Phiên thanh toán liên quan |
| `booking_id` | `UUID` | `NOT NULL REFERENCES bookings(id) ON DELETE RESTRICT` | Đơn hàng liên quan |
| `provider` | `VARCHAR(32)` | `NOT NULL` | Tên cổng thanh toán |
| `provider_event_id` | `VARCHAR(128)` | `NOT NULL` | Mã sự kiện duy nhất từ cổng thanh toán |
| `event_type` | `VARCHAR(64)` | `NOT NULL` | Loại sự kiện (`payment.succeeded`, `payment.failed`, `refund.processed`) |
| `reported_amount_vnd` | `BIGINT` | `NOT NULL CHECK (reported_amount_vnd >= 0)` | Số tiền báo về trong payload webhook (`BIGINT VND`) |
| `reported_currency` | `VARCHAR(10)` | `NOT NULL` | Loại tiền báo về trong webhook |
| `signature_verified` | `BOOLEAN` | `NOT NULL CHECK (signature_verified = TRUE)` | Chỉ ghi sổ cái khi chữ ký HMAC trên raw body hợp lệ |
| `raw_payload_jsonb` | `JSONB` | `NOT NULL` | Payload đối soát (đã loại bỏ thông tin thẻ/bí mật) |
| `processed_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm ghi sổ cái (UTC) |
| **Table Constraint** | `UNIQUE` | `CONSTRAINT uq_provider_event_id UNIQUE (provider, provider_event_id)` | **Chặn tuyệt đối xử lý lặp Webhook (`INV-05`, `TC-06`)** |

#### Bảng 27: `refunds` (Yêu cầu & Phê duyệt hoàn tiền — `FR-23`, `FR-35`, `TC-09`, `TC-10`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh yêu cầu hoàn tiền |
| `booking_id` | `UUID` | `NOT NULL REFERENCES bookings(id) ON DELETE RESTRICT` | Đơn hàng được hoàn tiền |
| `payment_id` | `UUID` | `NOT NULL REFERENCES payments(id) ON DELETE RESTRICT` | Giao dịch thu tiền gốc |
| `requested_by_user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Người gửi yêu cầu hoàn tiền |
| `approved_by_user_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Nhân viên/Admin phê duyệt |
| `refund_amount_vnd` | `BIGINT` | `NOT NULL CHECK (refund_amount_vnd > 0)` | Số tiền hoàn bằng số nguyên VND (`BIGINT > 0`) |
| `policy_tier_applied` | `VARCHAR(100)` | `NOT NULL` | Bậc chính sách hoàn hủy áp dụng từ `policy_snapshot_jsonb` |
| `reason` | `TEXT` | `NOT NULL` | Lý do hủy/hoàn tiền |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'REQUESTED' CHECK (status IN ('REQUESTED','UNDER_REVIEW','APPROVED','PROCESSED','REJECTED','FAILED_RETRY'))` | Máy trạng thái hoàn tiền độc lập |
| `provider_refund_ref` | `VARCHAR(128)` | `NULL UNIQUE` | Mã tham chiếu giao dịch hoàn tiền từ cổng thanh toán |
| `processed_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm hoàn tất chuyển tiền (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo yêu cầu (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 28: `partner_settlements` (Kỳ đối soát doanh thu & hoa hồng đối tác — `FR-37`, `FR-42`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh kỳ đối soát |
| `settlement_code` | `VARCHAR(40)` | `NOT NULL UNIQUE` | Mã kỳ đối soát (`STL-202611-P01`) |
| `partner_id` | `UUID` | `NOT NULL REFERENCES partners(id) ON DELETE RESTRICT` | Đối tác nhận đối soát (`Tenant Owner`) |
| `period_start_date` | `DATE` | `NOT NULL` | Ngày bắt đầu kỳ đối soát (`DATE`) |
| `period_end_date` | `DATE` | `NOT NULL CHECK (period_end_date >= period_start_date)` | Ngày kết thúc kỳ đối soát (`DATE`) |
| `gross_amount_vnd` | `BIGINT` | `NOT NULL CHECK (gross_amount_vnd >= 0)` | Tổng doanh thu đơn `COMPLETED` trong kỳ (`BIGINT VND`) |
| `refunded_amount_vnd` | `BIGINT` | `NOT NULL CHECK (refunded_amount_vnd >= 0)` | Tổng tiền hoàn trừ vào kỳ (`BIGINT VND`) |
| `commission_amount_vnd` | `BIGINT` | `NOT NULL CHECK (commission_amount_vnd >= 0)` | Hoa hồng nền tảng thu (`BIGINT VND`) |
| `net_payout_amount_vnd` | `BIGINT` | `NOT NULL CHECK (net_payout_amount_vnd >= 0 AND net_payout_amount_vnd = gross_amount_vnd - refunded_amount_vnd - commission_amount_vnd)` | Số tiền thực chi trả cho đối tác (`BIGINT VND`) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PENDING_APPROVAL','APPROVED','PAID'))` | Trạng thái thanh toán đối soát |
| `approved_by` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Admin duyệt đối soát |
| `paid_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm tất toán chuyển khoản (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo bản ghi (UTC) |

---

### Phân nhóm 7: Content, Support, Outbox & Audit (`reviews`, `favorites`, `notifications`, `posts`, `banners`, `support_tickets`, `outbox_events`, `audit_logs`)

#### Bảng 29: `reviews` (Đánh giá & Xếp hạng đã xác thực từ đơn `COMPLETED` — `FR-29`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh đánh giá |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE RESTRICT` | Tour được đánh giá |
| `booking_id` | `UUID` | `NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE RESTRICT` | Đơn hàng `COMPLETED` chứng minh khách đã đi thật (`1:1`) |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Khách hàng gửi đánh giá |
| `rating` | `INT` | `NOT NULL CHECK (rating BETWEEN 1 AND 5)` | Điểm số từ `1` đến `5` sao |
| `title` | `VARCHAR(160)` | `NULL` | Tiêu đề đánh giá |
| `comment_text` | `TEXT` | `NOT NULL` | Nội dung nhận xét đã lọc XSS |
| `image_urls_jsonb` | `JSONB` | `NOT NULL DEFAULT '[]'` | Danh sách ảnh thực tế đã qua kiểm tra Magic Bytes |
| `partner_reply_text` | `TEXT` | `NULL` | Phản hồi từ đối tác tổ chức tour |
| `partner_replied_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm đối tác phản hồi (UTC) |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'PUBLISHED' CHECK (status IN ('PENDING_MODERATION','PUBLISHED','HIDDEN_VIOLATION'))` | Trạng thái kiểm duyệt |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |

#### Bảng 30: `favorites` (Danh sách Tour yêu thích của khách hàng — `FR-28`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Khách hàng lưu yêu thích |
| `tour_id` | `UUID` | `NOT NULL REFERENCES tours(id) ON DELETE CASCADE` | Tour được lưu (`PRIMARY KEY (user_id, tour_id)`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm lưu (UTC) |

#### Bảng 31: `notifications` (Thông báo In-App cho người dùng — `FR-30`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh thông báo |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Người nhận thông báo |
| `type` | `VARCHAR(64)` | `NOT NULL` | Loại thông báo (`BOOKING_CONFIRMED`, `DEPARTURE_WEATHER_ALERT`, `REFUND_PROCESSED`...) |
| `title` | `VARCHAR(200)` | `NOT NULL` | Tiêu đề thông báo |
| `body` | `TEXT` | `NOT NULL` | Nội dung chi tiết |
| `action_url` | `VARCHAR(255)` | `NULL` | Đường dẫn điều hướng nội bộ (`/my-bookings/...`) |
| `read_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm người dùng đọc (`NULL` nếu chưa đọc) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm phát thông báo (UTC) |

#### Bảng 32: `posts` (Cẩm nang du lịch `/blog` & Trang tĩnh CMS `/about`, `/faq`, `/policies` — `FR-07`, `FR-39`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bài viết |
| `author_user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` | Tác giả biên tập |
| `content_type` | `VARCHAR(32)` | `NOT NULL DEFAULT 'BLOG_POST' CHECK (content_type IN ('BLOG_POST','STATIC_PAGE','FAQ_ITEM','POLICY_DOC'))` | Phân loại nội dung CMS |
| `title` | `VARCHAR(220)` | `NOT NULL` | Tiêu đề bài viết / trang |
| `slug` | `VARCHAR(240)` | `NOT NULL UNIQUE` | Đường dẫn chuẩn SEO (`/blog/[slug]`) |
| `excerpt` | `TEXT` | `NULL` | Tóm tắt hiển thị trên thẻ bài viết và meta description |
| `content_html` | `TEXT` | `NOT NULL` | Nội dung HTML đã làm sạch qua allowlist sanitizer |
| `cover_image_url` | `TEXT` | `NULL` | Ảnh bìa bài viết |
| `seo_title` | `VARCHAR(160)` | `NULL` | Tiêu đề SEO tùy chỉnh |
| `seo_description` | `VARCHAR(300)` | `NULL` | Mô tả SEO tùy chỉnh |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED','ARCHIVED'))` | Trạng thái xuất bản |
| `published_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm xuất bản (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 33: `banners` (Hero Banner & Chiến dịch truyền thông — `FR-01`, `FR-02`, `FR-39`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh banner |
| `placement` | `VARCHAR(50)` | `NOT NULL CHECK (placement IN ('HOME_HERO','EXPLORE_TOP','PROMO_RIBBON'))` | Vị trí hiển thị |
| `title` | `VARCHAR(200)` | `NOT NULL` | Tiêu đề chính |
| `subtitle` | `VARCHAR(300)` | `NULL` | Tiêu đề phụ |
| `image_url` | `TEXT` | `NOT NULL` | Đường dẫn ảnh nền chất lượng cao |
| `cta_label` | `VARCHAR(80)` | `NOT NULL` | Nhãn nút hành động |
| `cta_href` | `VARCHAR(255)` | `NOT NULL` | Đường dẫn đích hợp lệ (không có nút rỗng) |
| `sort_order` | `INT` | `NOT NULL DEFAULT 0` | Thứ tự ưu tiên |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Trạng thái kích hoạt |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |

#### Bảng 34: `support_tickets` (Phiếu hỗ trợ khách hàng — `FR-31`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh phiếu hỗ trợ |
| `ticket_code` | `VARCHAR(32)` | `NOT NULL UNIQUE` | Mã phiếu hỗ trợ (`SUP-20261129-001`) |
| `user_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Người gửi (`NULL` nếu khách vãng lai gửi từ `/contact`) |
| `booking_id` | `UUID` | `NULL REFERENCES bookings(id) ON DELETE SET NULL` | Đơn hàng liên quan (nếu có) |
| `assigned_staff_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Nhân viên `STAFF` phụ trách |
| `requester_name` | `VARCHAR(150)` | `NOT NULL` | Họ tên người liên hệ |
| `requester_email` | `VARCHAR(255)` | `NOT NULL` | Email nhận phản hồi |
| `category` | `VARCHAR(50)` | `NOT NULL CHECK (category IN ('BOOKING_INQUIRY','PAYMENT_RECONCILE','CANCELLATION_REFUND','SAFETY_CONCERN','PARTNER_SUPPORT','OTHER'))` | Phân loại yêu cầu |
| `subject` | `VARCHAR(220)` | `NOT NULL` | Tiêu đề yêu cầu |
| `message_body` | `TEXT` | `NOT NULL` | Nội dung chi tiết |
| `status` | `VARCHAR(32)` | `NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','IN_PROGRESS','WAITING_CUSTOMER','RESOLVED','CLOSED'))` | Trạng thái xử lý |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm tạo (UTC) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm cập nhật (UTC) |

#### Bảng 35: `outbox_events` (Hàng đợi Transactional Outbox bền vững — `FR-30`, Rule `04`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh sự kiện outbox |
| `aggregate_type` | `VARCHAR(50)` | `NOT NULL` | Thực thể phát sinh (`BOOKING`, `PAYMENT`, `REFUND`, `DEPARTURE`) |
| `aggregate_id` | `UUID` | `NOT NULL` | ID của thực thể phát sinh |
| `event_type` | `VARCHAR(80)` | `NOT NULL` | Loại sự kiện (`BOOKING_CONFIRMED_EMAIL`, `HOLD_EXPIRED`, `STAFF_ALERT_RECONCILE`, `WEATHER_CANCEL_NOTICE`) |
| `dedup_key` | `VARCHAR(128)` | `NOT NULL UNIQUE` | Khóa chống gửi trùng (`CONFIRM:booking_id`, `WEATHER:departure_id:booking_id`) |
| `payload_jsonb` | `JSONB` | `NOT NULL` | Dữ liệu phục vụ worker gửi thông báo |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','PROCESSING','SENT','DEAD_LETTER'))` | Trạng thái xử lý của worker |
| `retry_count` | `INT` | `NOT NULL DEFAULT 0 CHECK (retry_count >= 0)` | Số lần thử lại (tối đa `5`) |
| `next_attempt_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm thử lại tiếp theo (Exponential Backoff + Full Jitter) |
| `last_error` | `TEXT` | `NULL` | Thông báo lỗi gần nhất nếu gửi thất bại |
| `sent_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm gửi thành công (UTC) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm ghi nhận cùng DB transaction (UTC) |

#### Bảng 36: `audit_logs` (Nhật ký kiểm toán bất biến Append-Only — `FR-41`, `TC-11`, `TC-12`)
| Tên cột | Kiểu dữ liệu | Ràng buộc (Constraints) | Mô tả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh bản ghi kiểm toán |
| `actor_user_id` | `UUID` | `NULL REFERENCES users(id) ON DELETE SET NULL` | Người thực hiện thao tác |
| `actor_role` | `VARCHAR(32)` | `NULL` | Vai trò tại thời điểm thực hiện |
| `tenant_partner_id` | `UUID` | `NULL` | Tenant đối tác liên quan (nếu có) |
| `action` | `VARCHAR(100)` | `NOT NULL` | Mã hành động (`AUTH_LOGIN`, `AUTHZ_DENIED`, `TENANT_VIOLATION`, `TOUR_APPROVED`, `REFUND_APPROVED`...) |
| `target_entity` | `VARCHAR(64)` | `NOT NULL` | Tên bảng/tài nguyên bị tác động |
| `target_id` | `VARCHAR(128)` | `NOT NULL` | ID tài nguyên bị tác động |
| `metadata_jsonb` | `JSONB` | `NOT NULL DEFAULT '{}'` | Dữ liệu trước/sau thay đổi (đã redact hoàn toàn secret, mật khẩu, token) |
| `ip_hash` | `VARCHAR(64)` | `NULL` | Bản băm HMAC địa chỉ IP |
| `correlation_id` | `VARCHAR(64)` | `NOT NULL` | Mã truy vết request xuyên suốt |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Thời điểm ghi nhận (UTC — Bảng chỉ cho phép `INSERT`) |

---

## 4. Chiến lược Đánh Chỉ mục Hiệu năng Cao (Composite & Partial Indexes)

Các chỉ mục dưới đây được thiết kế bám sát mẫu truy vấn thực tế (`WHERE`, `JOIN`, `ORDER BY`) để đảm bảo `p95 Read <= 300ms` và `p95 Booking Hold <= 800ms` tại tải `1.000 CCU` (`2.000 Spike`):

```sql
-- 1. Tìm kiếm & Lọc danh sách Tour công khai theo điểm đến, khoảng giá VND, số ngày
CREATE INDEX idx_tours_catalog_filter
  ON tours (status, destination_id, base_price_vnd, duration_days)
  WHERE status = 'PUBLISHED';

-- 2. Sắp xếp Tour nổi bật & điểm đánh giá cao nhất trên Trang chủ / Danh sách
CREATE INDEX idx_tours_featured_rating
  ON tours (is_featured, verified_rating_avg DESC, created_at DESC)
  WHERE status = 'PUBLISHED';

-- 3. Truy vấn nhanh các lịch khởi hành còn mở bán theo ngày đi
CREATE INDEX idx_departures_open_schedule
  ON tour_departures (tour_id, start_date ASC, status)
  WHERE status = 'OPEN';

-- 4. Partial Index cho Hold Expiry Worker quét các lượt giữ chỗ quá hạn TTL 15 phút
CREATE INDEX idx_inventory_holds_active_expiry
  ON inventory_holds (expires_at ASC, departure_id)
  WHERE status = 'ACTIVE';

-- 5. Truy vấn danh sách đơn hàng của Customer (/my-bookings)
CREATE INDEX idx_bookings_customer_history
  ON bookings (user_id, created_at DESC);

-- 6. Cô lập dữ liệu Multi-Tenant cho Partner (/partner/bookings & /partner/tours)
CREATE INDEX idx_tours_partner_tenant
  ON tours (partner_id, status, updated_at DESC);

CREATE INDEX idx_bookings_partner_tenant
  ON bookings (partner_id, status, created_at DESC);

-- 7. Hàng đợi đơn ngoại lệ EXCEPTION_RECONCILE cho Staff/Admin xử lý ưu tiên
CREATE INDEX idx_bookings_exception_reconcile
  ON bookings (created_at ASC)
  WHERE status = 'EXCEPTION_RECONCILE';

-- 8. Partial Index cho Transactional Outbox Worker
CREATE INDEX idx_outbox_pending_poll
  ON outbox_events (next_attempt_at ASC)
  WHERE status = 'PENDING';

-- 9. Tra cứu nhật ký kiểm toán theo thực thể, người thực hiện và Correlation ID
CREATE INDEX idx_audit_logs_target_time
  ON audit_logs (target_entity, target_id, created_at DESC);

CREATE INDEX idx_audit_logs_correlation
  ON audit_logs (correlation_id);
```

---

## 5. Các Mẫu Câu lệnh SQL Giao dịch Chuẩn (Parameterized Transactional SQL Templates)

### 5.1. Mẫu Giao dịch (a): Giữ chỗ Nguyên tử & Tạo Đơn Snapshot (`Atomic Hold Creation` — `TC-02`, `TC-03`, `TC-13`, `TC-16`)

```sql
BEGIN;

-- Bước 1: Kiểm tra và ghi nhận khóa Idempotency theo (user_id, operation, idempotency_key)
INSERT INTO idempotency_records (
  user_id, operation, idempotency_key, request_fingerprint,
  response_status_code, response_body_jsonb, expires_at
) VALUES ($1, 'CREATE_BOOKING_HOLD', $2, $3, 0, '{}'::jsonb, NOW() + INTERVAL '24 hours')
ON CONFLICT (user_id, operation, idempotency_key) DO NOTHING
RETURNING id;
-- (Nếu trả về 0 dòng: tầng Use-Case SELECT bản ghi cũ, đối chiếu request_fingerprint để replay hoặc trả về 422)

-- Bước 2: Cập nhật nguyên tử có điều kiện trên tour_departures (Chốt chặn chống Last-Seat Race TC-03)
UPDATE tour_departures
SET active_hold_seats = active_hold_seats + $4,
    status = CASE
      WHEN (confirmed_seats + active_hold_seats + $4) = max_capacity THEN 'SOLD_OUT'
      ELSE 'OPEN'
    END,
    updated_at = NOW()
WHERE id = $5
  AND status = 'OPEN'
  AND booking_cutoff_at > NOW()
  AND (confirmed_seats + active_hold_seats + $4) <= max_capacity
RETURNING id, max_capacity, confirmed_seats, active_hold_seats;
-- (Nếu trả về 0 dòng -> ROLLBACK ngay lập tức và trả về HTTP 409 SOLD_OUT)

-- Bước 3: Tạo bản ghi giữ chỗ có TTL 15 phút
INSERT INTO inventory_holds (
  id, departure_id, user_id, seat_count, status, expires_at
) VALUES (
  $6, $5, $1, $4, 'ACTIVE', NOW() + INTERVAL '15 minutes'
);

-- Bước 4: Tạo đơn hàng với Snapshot giá VND (BIGINT) và chính sách hoàn hủy bất biến (TC-16)
INSERT INTO bookings (
  id, booking_code, user_id, partner_id, tour_id, departure_id, package_id, hold_id,
  coupon_id, guest_count, seat_count, subtotal_amount_vnd, discount_amount_vnd,
  total_amount_vnd, due_now_amount_vnd, payment_plan,
  price_snapshot_jsonb, policy_snapshot_jsonb,
  contact_full_name, contact_email, contact_phone, health_declaration_accepted, status
) VALUES (
  $7, $8, $1, $9, $10, $5, $11, $6,
  $12, $13, $4, $14, $15,
  $16, $17, $18,
  $19::jsonb, $20::jsonb,
  $21, $22, $23, TRUE, 'PENDING_PAYMENT'
);

COMMIT;
```

### 5.2. Mẫu Giao dịch (b): Thu hồi Giữ chỗ Hết hạn Idempotent (`Hold Expiry Release Worker` — `TC-08`)

```sql
BEGIN;

WITH due_holds AS (
  SELECT id, departure_id, seat_count
  FROM inventory_holds
  WHERE status = 'ACTIVE'
    AND expires_at <= NOW()
  ORDER BY departure_id, id
  LIMIT 100
  FOR UPDATE SKIP LOCKED
),
updated_holds AS (
  UPDATE inventory_holds ih
  SET status = 'EXPIRED',
      released_at = NOW(),
      updated_at = NOW()
  FROM due_holds dh
  WHERE ih.id = dh.id
  RETURNING ih.id, ih.departure_id, ih.seat_count
),
released_per_departure AS (
  SELECT departure_id, SUM(seat_count)::INT AS total_released_seats
  FROM updated_holds
  GROUP BY departure_id
),
updated_departures AS (
  UPDATE tour_departures td
  SET active_hold_seats = td.active_hold_seats - rpd.total_released_seats,
      status = CASE
        WHEN td.status = 'SOLD_OUT'
             AND (td.confirmed_seats + td.active_hold_seats - rpd.total_released_seats) < td.max_capacity
             AND td.booking_cutoff_at > NOW()
        THEN 'OPEN'
        ELSE td.status
      END,
      updated_at = NOW()
  FROM released_per_departure rpd
  WHERE td.id = rpd.departure_id
)
UPDATE bookings b
SET status = 'EXPIRED',
    updated_at = NOW()
FROM updated_holds uh
WHERE b.hold_id = uh.id
  AND b.status = 'PENDING_PAYMENT';

COMMIT;
```

### 5.3. Mẫu Giao dịch (c): Xử lý Webhook Thanh toán & Đối soát Thanh toán Muộn (`Webhook Conversion vs Late Payment EXCEPTION_RECONCILE` — `TC-06`, `TC-07`, `TC-08`)

```sql
BEGIN;

-- Bước 1: Chèn sự kiện Webhook với ràng buộc UNIQUE(provider, provider_event_id) chống xử lý lặp (TC-06)
INSERT INTO transactions (
  payment_id, booking_id, provider, provider_event_id, event_type,
  reported_amount_vnd, reported_currency, signature_verified, raw_payload_jsonb
) VALUES ($1, $2, $3, $4, $5, $6, $7, TRUE, $8::jsonb)
ON CONFLICT (provider, provider_event_id) DO NOTHING
RETURNING id;
-- (Nếu trả về 0 dòng -> ROLLBACK và trả về 200 OK idempotent replay)

-- Bước 2: Khóa dòng theo thứ tự cố định: tour_departures -> inventory_holds -> bookings
SELECT id, max_capacity, confirmed_seats, active_hold_seats
FROM tour_departures WHERE id = $9 FOR UPDATE;

SELECT id, status, seat_count, expires_at
FROM inventory_holds WHERE id = $10 FOR UPDATE;

SELECT id, status, due_now_amount_vnd, paid_amount_vnd
FROM bookings WHERE id = $2 FOR UPDATE;

-- Nhánh A: Nếu inventory_holds.status = 'ACTIVE' VÀ reported_currency = 'VND' VÀ reported_amount_vnd = due_now_amount_vnd
UPDATE inventory_holds
SET status = 'CONVERTED', converted_at = NOW(), updated_at = NOW()
WHERE id = $10 AND status = 'ACTIVE';

UPDATE tour_departures
SET active_hold_seats = active_hold_seats - $11,
    confirmed_seats = confirmed_seats + $11,
    updated_at = NOW()
WHERE id = $9;

UPDATE bookings
SET status = 'CONFIRMED',
    paid_amount_vnd = paid_amount_vnd + $6,
    qr_verification_token = $12,
    confirmed_at = NOW(),
    updated_at = NOW()
WHERE id = $2;

-- Nhánh B (Thay thế Nhánh A nếu Hold đã EXPIRED hoặc lệch số tiền - TC-07, TC-08):
-- TUYỆT ĐỐI KHÔNG CỘNG confirmed_seats!
-- UPDATE bookings
-- SET status = 'EXCEPTION_RECONCILE',
--     paid_amount_vnd = paid_amount_vnd + $6,
--     updated_at = NOW()
-- WHERE id = $2;

COMMIT;
```

### 5.4. Mẫu Giao dịch (d) & Trigger Bảo vệ Trần Hoàn tiền & Nhật ký Kiểm toán (`TC-10`, `FR-41`)

```sql
-- 1. Trigger bảo vệ bảng audit_logs chỉ cho phép INSERT (Append-Only)
CREATE OR REPLACE FUNCTION fn_prevent_audit_log_mutation()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'ABORT: Table audit_logs is immutable and append-only.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_logs_immutable
BEFORE UPDATE OR DELETE ON audit_logs
FOR EACH ROW EXECUTE FUNCTION fn_prevent_audit_log_mutation();

-- 2. Trigger bảo vệ bất biến Snapshot giá & chính sách trên bảng bookings (TC-16)
CREATE OR REPLACE FUNCTION fn_prevent_booking_snapshot_mutation()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.price_snapshot_jsonb IS DISTINCT FROM OLD.price_snapshot_jsonb
     OR NEW.policy_snapshot_jsonb IS DISTINCT FROM OLD.policy_snapshot_jsonb THEN
    RAISE EXCEPTION 'ABORT: Booking price_snapshot_jsonb and policy_snapshot_jsonb are immutable.';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_bookings_snapshot_immutable
BEFORE UPDATE ON bookings
FOR EACH ROW EXECUTE FUNCTION fn_prevent_booking_snapshot_mutation();

-- 3. Giao dịch duyệt hoàn tiền có kiểm tra trần hoàn tiền lũy kế <= paid_amount_vnd (TC-10)
BEGIN;

SELECT id, paid_amount_vnd, refunded_amount_vnd
FROM bookings
WHERE id = $1
FOR UPDATE;

-- Cập nhật cộng dồn refunded_amount_vnd có điều kiện bảo vệ trần hoàn tiền
UPDATE bookings
SET refunded_amount_vnd = refunded_amount_vnd + $2,
    updated_at = NOW()
WHERE id = $1
  AND (refunded_amount_vnd + $2) <= paid_amount_vnd
RETURNING id, paid_amount_vnd, refunded_amount_vnd;
-- (Nếu trả về 0 dòng -> ROLLBACK và trả về HTTP 422 REFUND_EXCEEDS_PAID_AMOUNT)

UPDATE refunds
SET status = 'APPROVED',
    approved_by_user_id = $3,
    updated_at = NOW()
WHERE id = $4 AND booking_id = $1 AND status IN ('REQUESTED', 'UNDER_REVIEW');

COMMIT;
```

---

## 6. Kế hoạch Migration theo Mô hình Expand / Contract & Quy trình Rollback An toàn

Tuân thủ skill `database-migration` và Rule `02-architecture-code.md`:

1. **Nguyên tắc Cấm Destructive Migration Tự động**:
   - Không bao giờ chạy `DROP TABLE`, `DROP COLUMN`, `TRUNCATE` hoặc thu hẹp kiểu dữ liệu trực tiếp trong pipeline tự động.
   - Mọi bản migration phải được kiểm tra dry-run trên cơ sở dữ liệu Staging có dữ liệu tổng hợp trước khi áp dụng.
2. **Quy trình 4 Bước Expand / Contract**:
   - **Bước 1 — Expand (Mở rộng tương thích ngược)**: Thêm bảng mới hoặc cột mới cho phép `NULL` (hoặc có `DEFAULT` không khóa bảng). Với chỉ mục mới trên bảng đang vận hành, bắt buộc dùng `CREATE INDEX CONCURRENTLY`.
   - **Bước 2 — Dual-Write & Backfill theo Lô (`Bounded Batches`)**: Cập nhật ứng dụng ghi song song; chạy script backfill theo từng lô `1.000 dòng/giao dịch` để không gây giữ lock dài hoặc nghẽn WAL.
   - **Bước 3 — Validate & Switch Reads**: Chạy truy vấn đối chiếu toàn vẹn dữ liệu (`COUNT(*)`, tổng `SUM(paid_amount_vnd)`), sau đó chuyển luồng đọc của ứng dụng sang cấu trúc mới.
   - **Bước 4 — Contract (Thu gọn sau khi đã ổn định)**: Chỉ gỡ bỏ cột/bảng cũ ở phiên bản phát hành kế tiếp sau khi đã có bản sao lưu đầy đủ và được phê duyệt rõ ràng.
3. **Kế hoạch Rollback & Kiểm chứng Toàn vẹn Sau Migration**:
   - Mỗi thư mục migration đi kèm một kịch bản `down.sql` hoàn tác an toàn cho bước Expand (ví dụ: xóa chỉ mục/bảng mới chưa nhận dữ liệu tài chính hoặc chuyển cờ đọc về cột cũ).
   - Sau mọi đợt migration hoặc khôi phục dữ liệu, hệ thống tự động chạy 3 truy vấn kiểm chứng bất biến:
     1. `SELECT COUNT(*) FROM tour_departures WHERE confirmed_seats < 0 OR active_hold_seats < 0 OR (confirmed_seats + active_hold_seats) > max_capacity;` (Kỳ vọng: `0`).
     2. `SELECT COUNT(*) FROM bookings WHERE refunded_amount_vnd > paid_amount_vnd OR total_amount_vnd != (subtotal_amount_vnd - discount_amount_vnd);` (Kỳ vọng: `0`).
     3. `SELECT COUNT(*) FROM reviews r JOIN bookings b ON r.booking_id = b.id WHERE b.status != 'COMPLETED';` (Kỳ vọng: `0`).


---

## Phần Bổ Sung: Bảng Cơ Sở Dữ Liệu Cho Hướng Dẫn Viên & Cộng Đồng Trải Nghiệm (2026-12-03)

| Bảng (`db_table`) | App | Vai trò & Ràng buộc chính |
| :--- | :--- | :--- |
| `guide_specialties` | `partner` | Danh mục chuyên môn hướng dẫn viên (`slug` unique). |
| `guide_profiles` | `partner` | Hồ sơ người dẫn đoàn (`slug` unique, FK `partner`, `user` OneToOne nullable cho HDV tự quản lý, `verification_status` mặc định `UNVERIFIED`, tách riêng thông tin riêng tư không lộ qua API công khai). |
| `guide_images` | `partner` | Ảnh gốc do HDV tự tải lên (`AVATAR`, `COVER`, `GALLERY`; unique partial constraint cho `AVATAR`/`COVER`, kiểm tra MIME/size qua `image_bytes`). |
| `guide_certifications` | `partner` | Chứng chỉ hướng dẫn viên (`is_public` mặc định `False`, chỉ công khai chứng chỉ được phép). |
| `guide_reviews` | `partner` | Đánh giá hướng dẫn viên gắn `booking` hoàn thành (`rating` 1..5, `status` kiểm duyệt). |
| `departure_guides` | `inventory` | Phân công hướng dẫn viên theo lịch khởi hành (`Tour → TourDeparture → DepartureGuide → GuideProfile`), partial unique constraint `uq_active_departure_guide` (`status='ASSIGNED'`), kiểm tra trùng ngày khởi hành trong transaction `select_for_update()`. |
| `community_posts` | `content` | Bài viết cộng đồng (`DRAFT → PENDING → PUBLISHED / REJECTED / HIDDEN / DELETED`), gắn tùy chọn `destination` / `tour`, tách biệt hoàn toàn với `reviews` xác minh booking. |
| `community_post_images` | `content` | Ảnh đính kèm bài viết (tối đa 6 ảnh/bài, kiểm tra MIME/size thực tế). |
| `community_comments` | `content` | Bình luận & trả lời bình luận (`parent` self-FK, owner-only edit/delete). |
| `community_comment_images` | `content` | Ảnh đính kèm bình luận/trả lời (tối đa 4 ảnh/bình luận, kiểm tra MIME/magic bytes/size, ẩn khi bài cha chưa xuất bản). |
| `community_reactions` | `content` | Lượt thích bài viết (`uq_community_reaction_post_user`). |
| `community_bookmarks` | `content` | Lưu bài viết (`uq_community_bookmark_post_user`). |
| `community_reports` | `content` | Báo cáo vi phạm bài viết/bình luận kèm trạng thái xử lý kiểm duyệt. |
| `user_follows` | `content` | Theo dõi giữa người dùng (`uq_user_follow`, chặn tự theo dõi). |
