# Ma trận truy vết Healing Tourism

Cập nhật: 2026-12-03. Nguồn dữ liệu: [traceability.json](traceability.json). Sinh lại bằng `python tests/verify_traceability.py --write`.

**E1 — bằng chứng CI đã xác minh:** SHA `596284640b57cacbda6e7cc056cf9a90e9c1f0c5`, [run](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/47063404692); `pytest` 172, `npm run test` 17, Playwright 34 (33 có dữ liệu + 1 DB trống), QA baseline 10; các lệnh exit 0, không job skipped.

`IMPLEMENTED_SCOPE`/`VERIFIED_SCOPE` chỉ mô tả phạm vi ứng dụng và assertions bên dưới tại E1. Không đồng nghĩa toàn bộ SRS/production đã đạt. `PARTIAL` và `MISSING` là phần còn thiếu. `LOCAL_NEW` thuộc thay đổi #13, chưa dùng E1 để chứng nhận; bằng chứng commit mới ghi ở issue #13.

Test backend dùng PostgreSQL; browser dùng Django thật trừ những test chủ động chặn/tiêm phản hồi để kiểm tra lỗi, XSS hoặc carousel. Vitest là unit/component với mock. Payment provider và email locmem là boundary tổng hợp, không phải giao dịch/email production.

## 42 yêu cầu chức năng

| ID | Yêu cầu | Nhóm bằng chứng | Trạng thái | Giới hạn |
|---|---|---|---|---|
| FR-01 | Header và Navigation | [HOME](#home) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-02 | Hero Banner | [CMS](#cms) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-03 | Công cụ tìm kiếm tour | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-04 | Danh mục trải nghiệm | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-05 | Tour nổi bật | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-06 | Điểm đến nổi bật | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-07 | Nội dung bổ sung trang chủ | [CMS](#cms) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-08 | Danh sách tour (Grid/List) | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-09 | Bộ lọc nâng cao (URL-synced) | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-10 | Sắp xếp tour (6 tiêu chí) | [CATALOG](#catalog) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-11 | Chi tiết tour & điều kiện an toàn | [TOUR](#tour) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-12 | Bản đồ điểm đến đã xác minh | [TOUR](#tour) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-13 | Gợi ý tour liên quan | [TOUR](#tour) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-14 | Quản lý lịch khởi hành | [INVENTORY](#inventory) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-15 | Quản lý gói dịch vụ | [PRICING](#pricing) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-16 | Quy trình đặt tour đầu-cuối | [BOOKING](#booking) | PARTIAL | Checkout/hold đã kiểm chứng; chưa nghiệm thu payment sandbox thật (#7). |
| FR-17 | Kiểm soát số lượng chỗ & TTL Hold | [INVENTORY](#inventory) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-18 | Thông tin khách & người giám hộ | [BOOKING](#booking) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-19 | Tính giá VND tại máy chủ & Snapshot | [PRICING](#pricing) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-20 | Máy trạng thái đơn đặt tour | [PAYMENT](#payment) | PARTIAL | Same-price rescheduling moves booking and hold atomically; price differences still require an adjustment workflow (#7). |
| FR-21 | Phương thức thanh toán (QR/Online/Cọc) | [PAYMENT](#payment) | PARTIAL | User reports rotated merchant credentials on Render; actual checkout/IPN verification is blocked by imported tour safety records. |
| FR-22 | Xử lý giao dịch & Webhook HMAC | [PAYMENT](#payment) | PARTIAL | HMAC và IPN dùng dữ liệu ký tổng hợp trong test, chưa giao dịch sandbox thật. |
| FR-23 | Hủy tour và hoàn tiền | [PAYMENT](#payment) | PARTIAL | Signed refund/query adapters implemented. Post-E1 hardening verifies status/binding, persists request claims and updates ledger; live provider settlement and uncertain-result reconciliation remain open. |
| FR-24 | Xác nhận đặt tour & Mã QR | [PAYMENT](#payment) | PARTIAL | Có trang xác nhận từ server; QR và nghiệm thu xác nhận đầy đủ còn thiếu. |
| FR-25 | Authentication | [ACCOUNT](#account) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-26 | Hồ sơ cá nhân & Quyền riêng tư | [ACCOUNT](#account) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-27 | Quản lý đơn đặt tour của khách | [BOOKING](#booking) | PARTIAL | Danh sách/detail có dữ liệu thật; đổi lịch chưa có. |
| FR-28 | Tour yêu thích | [FAVORITES](#favorites) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-29 | Review và Rating xác thực | [REVIEW](#review) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-30 | Thông báo In-app & Email Outbox | [NOTIFICATIONS](#notifications) | PARTIAL | In-app/outbox/locmem đã kiểm chứng; SMTP production chưa nghiệm thu. |
| FR-31 | Chăm sóc khách hàng & Support Ticket | [SUPPORT](#support) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-32 | Admin Dashboard thống kê thực | [OPERATIONS](#operations) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-33 | Admin Quản lý tour & kiểm duyệt | [CATALOG_ADMIN](#catalog_admin) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-34 | Admin Quản lý điểm đến & danh mục | [CATALOG_ADMIN](#catalog_admin) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-35 | Admin Quản lý đơn hàng & hoàn tiền | [OPERATIONS](#operations) | PARTIAL | Admin execution and exception reconciliation implemented; live refund settlement and reschedule price adjustment still require #7. |
| FR-36 | Admin Quản lý khách hàng | [OPERATIONS](#operations) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-37 | Admin Quản lý đối tác & đối soát | [PARTNER](#partner) | IMPLEMENTED_SCOPE | Portal, approval and settlement workflow covered by PostgreSQL tests and CI; this does not certify actual bank settlement. |
| FR-38 | Admin Quản lý khuyến mãi (Voucher) | [PRICING](#pricing) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-39 | CMS Quản lý nội dung & SEO | [CMS](#cms) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-40 | Báo cáo và xuất dữ liệu CSV/Excel | [OPERATIONS](#operations) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-41 | Phân quyền RBAC và Nhật ký Audit | [ACCESS](#access) | IMPLEMENTED_SCOPE | Phạm vi ứng dụng theo nhóm và test liên kết; không chứng nhận production. |
| FR-42 | Partner Portal (Multi-tenant) | [PARTNER](#partner) | IMPLEMENTED_SCOPE | Mounted /partner portal; CI covers draft lifecycle and cross-tenant isolation. |

## 26 trang

| ID | Trang | Route thực tế | Nhóm | Trạng thái |
|---|---|---|---|---|
| PAGE-01 | Trang chủ | `/` | [HOME](#home) | IMPLEMENTED_SCOPE |
| PAGE-02 | Khám phá | `/explore` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-03 | Danh sách tour | `/tours` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-04 | Chi tiết tour | `/tours/:slug` | [TOUR](#tour) | IMPLEMENTED_SCOPE |
| PAGE-05 | Danh sách điểm đến | `/destinations` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-06 | Chi tiết điểm đến | `/destinations/:slug` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-07 | Danh mục trải nghiệm | `/activities` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-08 | Chi tiết danh mục | `/activities/:slug` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-09 | Tìm kiếm | `/search` | [CATALOG](#catalog) | IMPLEMENTED_SCOPE |
| PAGE-10 | Đặt tour | `/checkout` | [BOOKING](#booking) | IMPLEMENTED_SCOPE |
| PAGE-11 | Thanh toán | `/payment/:bookingId` | [PAYMENT](#payment) | PARTIAL |
| PAGE-12 | Kết quả đặt tour | `/bookings/:bookingId/confirmation` | [PAYMENT](#payment) | PARTIAL |
| PAGE-13 | Đơn đặt tour | `/my-bookings` | [BOOKING](#booking) | IMPLEMENTED_SCOPE |
| PAGE-14 | Chi tiết đơn hàng | `/my-bookings/:bookingId` | [BOOKING](#booking) | PARTIAL |
| PAGE-15 | Danh sách yêu thích | `/favorites` | [FAVORITES](#favorites) | IMPLEMENTED_SCOPE |
| PAGE-16 | Hồ sơ cá nhân | `/profile` | [ACCOUNT](#account) | IMPLEMENTED_SCOPE |
| PAGE-17 | Đăng nhập | `/login` | [ACCOUNT](#account) | IMPLEMENTED_SCOPE |
| PAGE-18 | Đăng ký | `/register` | [ACCOUNT](#account) | IMPLEMENTED_SCOPE |
| PAGE-19 | Cẩm nang du lịch | `/blog` | [CMS](#cms) | IMPLEMENTED_SCOPE |
| PAGE-20 | Chi tiết bài viết | `/blog/:slug` | [CMS](#cms) | IMPLEMENTED_SCOPE |
| PAGE-21 | Liên hệ | `/contact` | [SUPPORT](#support) | IMPLEMENTED_SCOPE |
| PAGE-22 | Giới thiệu | `/about` | [CMS](#cms) | IMPLEMENTED_SCOPE |
| PAGE-23 | Câu hỏi thường gặp | `/faq` | [CMS](#cms) | IMPLEMENTED_SCOPE |
| PAGE-24 | Chính sách | `/policies` | [CMS](#cms) | IMPLEMENTED_SCOPE |
| PAGE-25 | Khu vực đối tác | `/partner` | [PARTNER](#partner) | IMPLEMENTED_SCOPE |
| PAGE-26 | Khu vực quản trị | `/management; /admin/` | [OPERATIONS](#operations) | PARTIAL |

## 8 yêu cầu phi chức năng

| ID | Yêu cầu | Nhóm | Trạng thái | Giới hạn |
|---|---|---|---|---|
| NFR-01 | Hiệu suất (Performance) | [PRODUCTION](#production) | PARTIAL | Chưa có benchmark staging/CWV theo dataset và thiết bị; không công bố 1000 CCU. |
| NFR-02 | Bảo mật (Security) | [ACCESS](#access) | PARTIAL | Có CSRF/MFA/IDOR/CSP tests; chưa ASVS audit đầy đủ, npm audit còn advisory ở dependency cũ. |
| NFR-03 | SEO | [CMS](#cms) | PARTIAL | Metadata/sitemap/robots đã test local/CI; hosting public chưa nghiệm thu. |
| NFR-04 | Accessibility | [HOME](#home) | PARTIAL | Có mobile/keyboard/reduced-motion tests; chưa audit WCAG toàn bộ 26 trang. |
| NFR-05 | Khả năng mở rộng (Scalability) | [PARTNER](#partner) | PARTIAL | Modular monolith là thiết kế; Marketplace/capacity chưa nghiệm thu. |
| NFR-06 | Khả năng bảo trì (Maintainability) | [QUALITY](#quality) | PARTIAL | Schema strict/lint/contract/traceability đang được kiểm tra ở lát cắt #13. |
| NFR-07 | Tính ổn định (Reliability) | [BOOKING](#booking) | PARTIAL | Có network recovery/expiry/retry; SLO, backup/RPO/RTO chưa đo. |
| NFR-08 | Quyền riêng tư (Privacy) | [ACCOUNT](#account) | PARTIAL | Có owner isolation/export/anonymization/consent; triển khai và retention cần #14. |

## 16 tình huống bắt buộc

Không suy ra PASS cả tình huống từ tên test gộp. Các assertions và phần chưa thực hiện được ghi riêng.

| ID | Tình huống | Test thật / assertion | Trạng thái | Giới hạn |
|---|---|---|---|---|
| TC-01 | Không có kết quả tìm kiếm | [backend/tests/test_discovery.py](../../backend/tests/test_discovery.py) · `test_combined_filters_same_departure_and_stable_pages` · [frontend/e2e/discovery.spec.ts](../../frontend/e2e/discovery.spec.ts) | VERIFIED_SCOPE | DB empty results và URL/reset; browser + empty-DB fixture. |
| TC-02 | Lịch hết chỗ | [backend/tests/test_quality_scenarios.py](../../backend/tests/test_quality_scenarios.py) · `test_tc02_sold_out_quote_and_hold_reject_without_extra_inventory` | LOCAL_NEW | Quote/hold 409; một booking/hold, không tăng tồn chỗ. |
| TC-03 | Hai khách giành chỗ cuối | [backend/tests/test_auth_and_booking_holds.py](../../backend/tests/test_auth_and_booking_holds.py) · `test_tc03_last_seat_race_concurrency_zero_overbooking_on_postgres` | VERIFIED_SCOPE | Hai connection PostgreSQL: một 201, một 409, không oversell. |
| TC-04 | Voucher không hợp lệ | [backend/tests/test_pricing_and_vouchers.py](../../backend/tests/test_pricing_and_vouchers.py) · `test_voucher_invalid_conditions_fail_without_reservation` | VERIFIED_SCOPE | Sai điều kiện/hết hạn/hết lượt không tạo reservation. |
| TC-05 | Thanh toán thất bại | [backend/tests/test_payment_refund_lifecycle.py](../../backend/tests/test_payment_refund_lifecycle.py) · `test_failed_then_success_and_reordered_duplicate_do_not_downgrade` | PARTIAL | Adapter nội bộ: FAILED rồi retry; chưa sandbox merchant thật. |
| TC-06 | Webhook lặp | [backend/tests/test_payment_refund_lifecycle.py](../../backend/tests/test_payment_refund_lifecycle.py) · `test_failed_then_success_and_reordered_duplicate_do_not_downgrade` | VERIFIED_SCOPE | Dedup event/outbox, callback đảo thứ tự không hạ trạng thái; provider boundary tổng hợp. |
| TC-07 | Sai số tiền | [backend/tests/test_payment_refund_lifecycle.py](../../backend/tests/test_payment_refund_lifecycle.py) · `test_mismatch_reconciles_and_releases_inventory_without_blocking_expiry` | VERIFIED_SCOPE | Mismatch amount/currency/merchant/order đi đối soát, giải phóng chỗ. |
| TC-08 | Hết hạn giữ chỗ | [backend/tests/test_checkout_recovery_and_worker.py](../../backend/tests/test_checkout_recovery_and_worker.py) · `test_expiry_worker_process_releases_once_and_recovers_after_restart` | VERIFIED_SCOPE | Worker thật giải phóng một lần; late/racing webhook có test_payment_refund_lifecycle. |
| TC-09 | Khách hủy tour | [backend/tests/test_payment_refund_lifecycle.py](../../backend/tests/test_payment_refund_lifecycle.py) · `test_cancel_policy_snapshot_refund_cap_and_no_fake_completion` | VERIFIED_SCOPE | Tính theo snapshot, giải phóng tồn, tạo refund REQUESTED; không gọi đó là đã hoàn tiền. |
| TC-10 | Hoàn một phần/nhiều lần | [backend/tests/test_payment_reschedule_reconcile.py](../../backend/tests/test_payment_reschedule_reconcile.py) · `test_verified_partial_and_full_refund_update_ledger_once` | PARTIAL | Post-E1 local tests: signed partial/full refunds, replay, caps and ledger status. Provider transport is synthetic; live settlement remains #7. |
| TC-11 | Partner truy cập tenant khác | [backend/tests/test_partner_portal.py](../../backend/tests/test_partner_portal.py) · `test_tc11_cross_tenant_isolation_and_audit` · [frontend/e2e/partner.spec.ts](../../frontend/e2e/partner.spec.ts) | VERIFIED_SCOPE | Partner A cannot read or mutate partner B data; portal lifecycle and access denials covered at E1. |
| TC-12 | Truy cập admin trái phép | [backend/tests/test_operations.py](../../backend/tests/test_operations.py) · `test_role_mfa_and_direct_admin_routes` · [frontend/e2e/operations.spec.ts](../../frontend/e2e/operations.spec.ts) | VERIFIED_SCOPE | Direct URL, MFA, staff/customer, export và audit append-only. |
| TC-13 | Mất mạng khi đặt tour | [backend/tests/test_checkout_recovery_and_worker.py](../../backend/tests/test_checkout_recovery_and_worker.py) · `test_concurrent_retries_return_the_same_booking` · [frontend/e2e/checkout-recovery.spec.ts](../../frontend/e2e/checkout-recovery.spec.ts) | VERIFIED_SCOPE | Browser abort response sau server commit; form còn, retry cùng key, không tạo booking thứ hai. |
| TC-14 | Hủy vì thời tiết | [backend/tests/test_quality_scenarios.py](../../backend/tests/test_quality_scenarios.py) · `test_tc14_weather_cancellation_rolls_back_then_closes_sales_and_requests_refund_once` | PARTIAL | Rollback rồi chặn bán, trả tồn, outbox và APPROVED refund một lần; tiền hoàn provider còn #7. |
| TC-15 | Điều kiện/giám hộ | [backend/tests/test_safety_publication.py](../../backend/tests/test_safety_publication.py) · `test_unsafe_tour_blocks_both_quote_and_hold_without_consuming_seats` · [frontend/e2e/safety-publication.spec.ts](../../frontend/e2e/safety-publication.spec.ts) | VERIFIED_SCOPE | Server chặn an toàn/độ tuổi; guardian có assertions riêng trong test_auth_and_booking_holds. |
| TC-16 | Sửa giá sau đặt | [backend/tests/test_pricing_and_vouchers.py](../../backend/tests/test_pricing_and_vouchers.py) · `test_db_pricing_rules_quote_hold_catalog_and_immutable_snapshot` | VERIFIED_SCOPE | Giữ snapshot giá/policy; quote stale phải xác nhận lại. |

## Code, API, UI, test, phase và issue theo nhóm

### HOME

Phase: **MVP**. Issue: [#3](https://github.com/lethanhvu005/Healing_Tourism/issues/3), [#9](https://github.com/lethanhvu005/Healing_Tourism/issues/9), [#10](https://github.com/lethanhvu005/Healing_Tourism/issues/10).

Code: [frontend/src/features/home/pages/HomePage.tsx](../../frontend/src/features/home/pages/HomePage.tsx), [frontend/src/features/home/reference/referenceRuntime.js](../../frontend/src/features/home/reference/referenceRuntime.js), [backend/apps/catalog/views.py](../../backend/apps/catalog/views.py).

UI: [frontend/src/components/layout/Header.tsx](../../frontend/src/components/layout/Header.tsx).

Test: [frontend/e2e/home-reference.spec.ts](../../frontend/e2e/home-reference.spec.ts), [frontend/e2e/hero-carousel.spec.ts](../../frontend/e2e/hero-carousel.spec.ts), [frontend/e2e/home-security.spec.ts](../../frontend/e2e/home-security.spec.ts), [backend/tests/test_home_overview.py](../../backend/tests/test_home_overview.py).

API: `GET:/api/v1/catalog/home/`.

### CATALOG

Phase: **MVP**. Issue: [#9](https://github.com/lethanhvu005/Healing_Tourism/issues/9).

Code: [backend/apps/catalog/discovery.py](../../backend/apps/catalog/discovery.py), [backend/apps/catalog/views.py](../../backend/apps/catalog/views.py).

UI: [frontend/src/features/catalog/pages/ToursPage.tsx](../../frontend/src/features/catalog/pages/ToursPage.tsx), [frontend/src/features/catalog/pages/DiscoveryPages.tsx](../../frontend/src/features/catalog/pages/DiscoveryPages.tsx).

Test: [backend/tests/test_discovery.py](../../backend/tests/test_discovery.py), [frontend/e2e/discovery.spec.ts](../../frontend/e2e/discovery.spec.ts), [frontend/e2e-empty/catalog-empty.spec.ts](../../frontend/e2e-empty/catalog-empty.spec.ts).

API: `GET:/api/v1/catalog/tours/`, `GET:/api/v1/catalog/activities/`, `GET:/api/v1/catalog/destinations/`.

### TOUR

Phase: **MVP**. Issue: [#4](https://github.com/lethanhvu005/Healing_Tourism/issues/4), [#9](https://github.com/lethanhvu005/Healing_Tourism/issues/9).

Code: [backend/apps/catalog/serializers.py](../../backend/apps/catalog/serializers.py), [backend/apps/catalog/safety.py](../../backend/apps/catalog/safety.py).

UI: [frontend/src/features/catalog/pages/TourDetailsPage.tsx](../../frontend/src/features/catalog/pages/TourDetailsPage.tsx).

Test: [backend/tests/test_safety_publication.py](../../backend/tests/test_safety_publication.py), [backend/tests/test_discovery.py](../../backend/tests/test_discovery.py), [frontend/e2e/safety-publication.spec.ts](../../frontend/e2e/safety-publication.spec.ts).

API: `GET:/api/v1/catalog/tours/{slug_or_id}/`, `GET:/api/v1/catalog/tours/{slug_or_id}/related/`.

### INVENTORY

Phase: **MVP**. Issue: [#5](https://github.com/lethanhvu005/Healing_Tourism/issues/5), [#11](https://github.com/lethanhvu005/Healing_Tourism/issues/11).

Code: [backend/apps/inventory/services.py](../../backend/apps/inventory/services.py), [backend/apps/inventory/admin.py](../../backend/apps/inventory/admin.py), [backend/apps/booking/services.py](../../backend/apps/booking/services.py).

UI: [frontend/src/features/booking/pages/CheckoutPage.tsx](../../frontend/src/features/booking/pages/CheckoutPage.tsx).

Test: [backend/tests/test_auth_and_booking_holds.py](../../backend/tests/test_auth_and_booking_holds.py), [backend/tests/test_checkout_recovery_and_worker.py](../../backend/tests/test_checkout_recovery_and_worker.py), [backend/tests/test_operations.py](../../backend/tests/test_operations.py).

API: `POST:/api/v1/bookings/holds/`, `ADMIN:/admin/inventory/tourdeparture/`.

### BOOKING

Phase: **MVP**. Issue: [#5](https://github.com/lethanhvu005/Healing_Tourism/issues/5), [#7](https://github.com/lethanhvu005/Healing_Tourism/issues/7).

Code: [backend/apps/booking/services.py](../../backend/apps/booking/services.py), [backend/apps/booking/views.py](../../backend/apps/booking/views.py).

UI: [frontend/src/features/booking/pages/CheckoutPage.tsx](../../frontend/src/features/booking/pages/CheckoutPage.tsx), [frontend/src/features/booking/pages/BookingDetailPage.tsx](../../frontend/src/features/booking/pages/BookingDetailPage.tsx).

Test: [backend/tests/test_checkout_recovery_and_worker.py](../../backend/tests/test_checkout_recovery_and_worker.py), [frontend/e2e/checkout-recovery.spec.ts](../../frontend/e2e/checkout-recovery.spec.ts).

API: `POST:/api/v1/bookings/quote/`, `POST:/api/v1/bookings/holds/`, `GET:/api/v1/bookings/{booking_id}/`.

### PRICING

Phase: **MVP**. Issue: [#6](https://github.com/lethanhvu005/Healing_Tourism/issues/6).

Code: [backend/apps/booking/pricing.py](../../backend/apps/booking/pricing.py), [backend/apps/booking/admin.py](../../backend/apps/booking/admin.py).

UI: [frontend/src/features/booking/pages/CheckoutPage.tsx](../../frontend/src/features/booking/pages/CheckoutPage.tsx).

Test: [backend/tests/test_pricing_and_vouchers.py](../../backend/tests/test_pricing_and_vouchers.py).

API: `POST:/api/v1/bookings/quote/`, `ADMIN:/admin/booking/voucher/`.

### PAYMENT

Phase: **Production**. Issue: [#7](https://github.com/lethanhvu005/Healing_Tourism/issues/7).

Code: [backend/apps/payment/services.py](../../backend/apps/payment/services.py), [backend/apps/payment/vnpay.py](../../backend/apps/payment/vnpay.py).

UI: [frontend/src/features/booking/pages/PaymentPage.tsx](../../frontend/src/features/booking/pages/PaymentPage.tsx), [frontend/src/features/booking/pages/BookingDetailPage.tsx](../../frontend/src/features/booking/pages/BookingDetailPage.tsx).

Test: [backend/tests/test_payment_refund_lifecycle.py](../../backend/tests/test_payment_refund_lifecycle.py), [backend/tests/test_payment_reschedule_reconcile.py](../../backend/tests/test_payment_reschedule_reconcile.py), [backend/tests/test_vnpay_api_signatures.py](../../backend/tests/test_vnpay_api_signatures.py).

API: `POST:/api/v1/payments/initiate/`, `GET:/api/v1/payments/vnpay/ipn/`, `POST:/api/v1/bookings/{booking_id}/cancel/`.

### ACCOUNT

Phase: **MVP**. Issue: [#1](https://github.com/lethanhvu005/Healing_Tourism/issues/1), [#2](https://github.com/lethanhvu005/Healing_Tourism/issues/2), [#8](https://github.com/lethanhvu005/Healing_Tourism/issues/8).

Code: [backend/apps/identity/views.py](../../backend/apps/identity/views.py), [backend/apps/identity/account_actions.py](../../backend/apps/identity/account_actions.py), [backend/apps/identity/services.py](../../backend/apps/identity/services.py).

UI: [frontend/src/features/account/pages/ProfilePage.tsx](../../frontend/src/features/account/pages/ProfilePage.tsx), [frontend/src/features/auth/pages/RecoveryPage.tsx](../../frontend/src/features/auth/pages/RecoveryPage.tsx).

Test: [backend/tests/test_account_lifecycle.py](../../backend/tests/test_account_lifecycle.py), [frontend/e2e/account-lifecycle.spec.ts](../../frontend/e2e/account-lifecycle.spec.ts).

API: `GET:/api/v1/auth/me/`, `PATCH:/api/v1/auth/me/`, `POST:/api/v1/auth/me/delete-request/`.

### FAVORITES

Phase: **MVP**. Issue: [#2](https://github.com/lethanhvu005/Healing_Tourism/issues/2), [#8](https://github.com/lethanhvu005/Healing_Tourism/issues/8).

Code: [backend/apps/content/views.py](../../backend/apps/content/views.py).

UI: [frontend/src/features/account/pages/FavoritesPage.tsx](../../frontend/src/features/account/pages/FavoritesPage.tsx).

Test: [backend/tests/test_auth_and_booking_holds.py](../../backend/tests/test_auth_and_booking_holds.py), [frontend/src/features/auth/__tests__/privateCacheIsolation.test.tsx](../../frontend/src/features/auth/__tests__/privateCacheIsolation.test.tsx).

API: `GET:/api/v1/me/favorites/`, `POST:/api/v1/me/favorites/`, `DELETE:/api/v1/me/favorites/{tour_id}/`.

### CMS

Phase: **MVP / Production**. Issue: [#10](https://github.com/lethanhvu005/Healing_Tourism/issues/10).

Code: [backend/apps/content/admin.py](../../backend/apps/content/admin.py), [backend/apps/content/community_views.py](../../backend/apps/content/community_views.py), [backend/apps/catalog/seo.py](../../backend/apps/catalog/seo.py).

UI: [frontend/src/features/content/ContentPages.tsx](../../frontend/src/features/content/ContentPages.tsx).

Test: [backend/tests/test_content_community.py](../../backend/tests/test_content_community.py), [frontend/e2e/content-community.spec.ts](../../frontend/e2e/content-community.spec.ts).

API: `GET:/api/v1/content/entries/`, `GET:/api/v1/content/entries/{slug}/`, `ADMIN:/admin/content/contententry/`.

### REVIEW

Phase: **Production**. Issue: [#10](https://github.com/lethanhvu005/Healing_Tourism/issues/10).

Code: [backend/apps/content/community_views.py](../../backend/apps/content/community_views.py), [backend/apps/content/admin.py](../../backend/apps/content/admin.py).

UI: [frontend/src/features/content/CustomerContent.tsx](../../frontend/src/features/content/CustomerContent.tsx).

Test: [backend/tests/test_content_community.py](../../backend/tests/test_content_community.py), [frontend/e2e/content-community.spec.ts](../../frontend/e2e/content-community.spec.ts).

API: `POST:/api/v1/content/reviews/`, `GET:/api/v1/content/reviews/tour/{slug}/`.

### NOTIFICATIONS

Phase: **Production**. Issue: [#10](https://github.com/lethanhvu005/Healing_Tourism/issues/10), [#14](https://github.com/lethanhvu005/Healing_Tourism/issues/14).

Code: [backend/apps/payment/notifications.py](../../backend/apps/payment/notifications.py), [backend/apps/content/services.py](../../backend/apps/content/services.py), [backend/apps/payment/signals.py](../../backend/apps/payment/signals.py).

UI: [frontend/src/features/content/CustomerContent.tsx](../../frontend/src/features/content/CustomerContent.tsx).

Test: [backend/tests/test_content_community.py](../../backend/tests/test_content_community.py), [backend/tests/test_account_lifecycle.py](../../backend/tests/test_account_lifecycle.py), [frontend/e2e/content-community.spec.ts](../../frontend/e2e/content-community.spec.ts).

API: `GET:/api/v1/content/inbox/`, `POST:/api/v1/content/newsletter/`.

### SUPPORT

Phase: **Production**. Issue: [#10](https://github.com/lethanhvu005/Healing_Tourism/issues/10).

Code: [backend/apps/support/views.py](../../backend/apps/support/views.py).

UI: [frontend/src/features/content/CustomerContent.tsx](../../frontend/src/features/content/CustomerContent.tsx), [frontend/src/features/content/ContentPages.tsx](../../frontend/src/features/content/ContentPages.tsx).

Test: [backend/tests/test_content_community.py](../../backend/tests/test_content_community.py), [frontend/e2e/content-community.spec.ts](../../frontend/e2e/content-community.spec.ts).

API: `GET:/api/v1/content/tickets/`, `POST:/api/v1/content/tickets/{pk}/`.

### OPERATIONS

Phase: **MVP / Production**. Issue: [#11](https://github.com/lethanhvu005/Healing_Tourism/issues/11).

Code: [backend/apps/booking/operations.py](../../backend/apps/booking/operations.py), [backend/apps/booking/operations_views.py](../../backend/apps/booking/operations_views.py).

UI: [frontend/src/features/operations/OperationsPage.tsx](../../frontend/src/features/operations/OperationsPage.tsx).

Test: [backend/tests/test_operations.py](../../backend/tests/test_operations.py), [frontend/e2e/operations.spec.ts](../../frontend/e2e/operations.spec.ts).

API: `GET:/api/v1/operations/dashboard/`, `GET:/api/v1/operations/bookings/`, `GET:/api/v1/operations/customers/`, `GET:/api/v1/operations/reports/`, `GET:/api/v1/operations/audit/`.

### CATALOG_ADMIN

Phase: **MVP**. Issue: [#4](https://github.com/lethanhvu005/Healing_Tourism/issues/4), [#11](https://github.com/lethanhvu005/Healing_Tourism/issues/11).

Code: [backend/apps/catalog/admin.py](../../backend/apps/catalog/admin.py), [backend/apps/inventory/admin.py](../../backend/apps/inventory/admin.py).

UI: [frontend/src/features/operations/OperationsPage.tsx](../../frontend/src/features/operations/OperationsPage.tsx).

Test: [backend/tests/test_operations.py](../../backend/tests/test_operations.py), [backend/tests/test_catalog_database_driven.py](../../backend/tests/test_catalog_database_driven.py).

API: `ADMIN:/admin/catalog/tour/`, `ADMIN:/admin/catalog/destination/`, `ADMIN:/admin/catalog/activity/`.

### PARTNER

Phase: **Marketplace**. Issue: [#12](https://github.com/lethanhvu005/Healing_Tourism/issues/12).

Code: [backend/apps/partner/models.py](../../backend/apps/partner/models.py), [backend/apps/partner/views.py](../../backend/apps/partner/views.py), [backend/apps/partner/urls.py](../../backend/apps/partner/urls.py).

UI: [frontend/src/features/partner/PartnerPortalPage.tsx](../../frontend/src/features/partner/PartnerPortalPage.tsx).

Test: [backend/tests/test_partner_portal.py](../../backend/tests/test_partner_portal.py), [frontend/e2e/partner.spec.ts](../../frontend/e2e/partner.spec.ts).

API: `GET:/api/v1/partner/summary/`, `GET:/api/v1/partner/profile/`, `GET:/api/v1/partner/tours/`, `POST:/api/v1/partner/tours/`, `GET:/api/v1/partner/bookings/`, `GET:/api/v1/partner/reviews/`, `POST:/api/v1/partner/settlements/`.

### ACCESS

Phase: **MVP**. Issue: [#1](https://github.com/lethanhvu005/Healing_Tourism/issues/1), [#2](https://github.com/lethanhvu005/Healing_Tourism/issues/2), [#11](https://github.com/lethanhvu005/Healing_Tourism/issues/11).

Code: [backend/apps/identity/permissions.py](../../backend/apps/identity/permissions.py), [backend/apps/identity/authentication.py](../../backend/apps/identity/authentication.py), [backend/config/middleware.py](../../backend/config/middleware.py).

UI: [frontend/src/services/api/queryKeys.ts](../../frontend/src/services/api/queryKeys.ts).

Test: [backend/tests/test_csrf_mfa_security.py](../../backend/tests/test_csrf_mfa_security.py), [backend/tests/test_operations.py](../../backend/tests/test_operations.py), [frontend/e2e/operations.spec.ts](../../frontend/e2e/operations.spec.ts).

API: `POST:/api/v1/auth/login/`, `POST:/api/v1/auth/mfa/verify/`, `GET:/api/v1/operations/audit/`.

### QUALITY

Phase: **All phases**. Issue: [#13](https://github.com/lethanhvu005/Healing_Tourism/issues/13).

Code: [backend/config/schema_helpers.py](../../backend/config/schema_helpers.py), [backend/config/schema_extras.py](../../backend/config/schema_extras.py), [.github/workflows/ci.yml](../../.github/workflows/ci.yml), [frontend/eslint.config.js](../../frontend/eslint.config.js).

UI: Chưa có / không áp dụng.

Test: [backend/tests/test_api_contract.py](../../backend/tests/test_api_contract.py), [tests/verify_prototypes.py](../../tests/verify_prototypes.py), [tests/verify_traceability.py](../../tests/verify_traceability.py).

API: `GET:/api/v1/schema/`.

### PRODUCTION

Phase: **Production**. Issue: [#14](https://github.com/lethanhvu005/Healing_Tourism/issues/14).

Code: [backend/config/settings/prod.py](../../backend/config/settings/prod.py), [infrastructure/nginx/default.conf](../../infrastructure/nginx/default.conf), [backend/config/production.py](../../backend/config/production.py), [backend/config/frontend.py](../../backend/config/frontend.py), [backend/config/telemetry.py](../../backend/config/telemetry.py), [infrastructure/backend/Dockerfile.production](../../infrastructure/backend/Dockerfile.production), [backend/requirements-production.lock](../../backend/requirements-production.lock), [compose.production.yml](../../compose.production.yml), [docs/project/ISSUE-14-DEPLOYMENT-RUNBOOK.md](../../docs/project/ISSUE-14-DEPLOYMENT-RUNBOOK.md).

UI: Chưa có / không áp dụng.

Test: [backend/tests/test_catalog_database_driven.py](../../backend/tests/test_catalog_database_driven.py), [backend/tests/test_production_runtime.py](../../backend/tests/test_production_runtime.py), [tests/production_smoke.py](../../tests/production_smoke.py).

API: `GET:/api/v1/ready/`.

Đối chiếu mô hình dữ liệu: [SRS–ERD–runtime](DATABASE_TRACEABILITY.md). Gates và giới hạn nghiệm thu: [QUALITY_GATES](QUALITY_GATES.md).
