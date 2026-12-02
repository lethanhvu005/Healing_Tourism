# Issue #11 — quản trị nghiệp vụ

Checkpoint 2026-12-02, nhánh `feat/vertical-slice-catalog`. **PARTIAL**: đã triển khai khu vực vận hành MVP; chưa đóng toàn bộ issue vì đổi lịch và thực thi hoàn tiền qua provider còn phụ thuộc #7. Không có tuyên bố production hay thanh toán sandbox thật đã đạt.

## Quyền và đường dẫn

| Vai trò | Quyền tại server |
|---|---|
| Guest / CUSTOMER / PARTNER | Không truy cập `/api/v1/operations/` hoặc Django admin |
| STAFF | Danh sách/chi tiết đơn, liên hệ cần thiết, bắt đầu/hoàn tất đúng ngày và trạng thái; không dashboard tài chính, báo cáo, customer, audit, catalog hoặc confirm/cancel |
| ADMIN / SUPER_ADMIN + MFA | Dashboard, báo cáo, khách hàng, audit, catalog, các chuyển trạng thái đơn được cho phép |
| ADMIN chưa MFA | Bị từ chối API và URL Django admin trực tiếp; đăng nhập `/login` để xác minh TOTP |

Giao diện `/management` chọn trang theo vai trò. Catalog dùng lại `/admin/` với quyền ADMIN theo vai trò (không cần `is_superuser`), MFA, cấm xóa lịch sử. Các endpoint tài chính hiện hữu của #7 giữ hợp đồng riêng: nhân viên tài chính phải MFA; ma trận trên áp dụng cho operations API mới. Chưa có phân công đơn cho từng nhân viên/chi nhánh.

## Dữ liệu và chuyển trạng thái

- Dashboard và báo cáo truy vấn PostgreSQL, không có KPI fallback. Khoảng ngày theo `Asia/Ho_Chi_Minh`, mặc định 30 ngày, tối đa 366 ngày. Mốc cuối bao gồm cả ngày được chọn.
- Giá trị đơn = snapshot của đơn tạo trong kỳ và hiện CONFIRMED/IN_PROGRESS/COMPLETED. Thực thu = giao dịch `PAYMENT_SUCCEEDED`, outcome `CONFIRMED`, VND theo ngày ghi nhận; bỏ qua callback lặp/terminal. Hoàn tiền = refund COMPLETED có mã provider, theo thời điểm cập nhật hoàn tất. Số liệu phản ánh môi trường hiện tại, bao gồm sandbox nếu chạy sandbox.
- Khách/tour/đối tác là số tạo trong kỳ; khách đã ẩn danh không tính. Tỷ lệ hủy theo nhóm đơn tạo trong kỳ. Bestseller theo tour và tên snapshot. Các khoản chờ hoàn/đối soát là trạng thái hiện tại của bản ghi tạo trong kỳ, không phải lịch sử số dư tại một thời điểm.
- CSV dùng cùng tập dữ liệu/ngày với dashboard; tìm kiếm/trạng thái chỉ hỗ trợ báo cáo đơn và bị từ chối với báo cáo khác. Tối đa 5.000 dòng, UTF-8 BOM, chống công thức spreadsheet; báo cáo khách chỉ xuất ID/trạng thái/ngày, không xuất sức khỏe hay payload provider.
- Đổi trạng thái dùng transaction và thứ tự khóa departure → hold → booking; `expectedStatus` chống thao tác từ dữ liệu cũ. Hủy giải phóng chỗ/voucher và tạo yêu cầu hoàn khi snapshot có quy tắc rõ. Chính sách chưa rõ cần đối soát thủ công; không tự đánh dấu hoàn tiền thành công. Confirm yêu cầu đủ tiền đã ghi nhận và hold đã chuyển đổi. START/COMPLETE kiểm tra ngày hành trình.
- Không sửa snapshot đơn khi sửa giá catalog. Lịch có khách không được đổi ngày/tour hoặc giảm capacity dưới số đã giữ/xác nhận. Cập nhật itinerary/package của tour đang public đưa tour về PENDING_REVIEW và xóa xác minh cũ.
- Ảnh JPEG/PNG/WebP tối đa 5 MB/16 triệu pixel được lưu **nguyên byte trong `tour_image_contents`**; không ghi media vào thư mục. Endpoint chỉ trả ảnh của tour/đối tác đang được phép công khai.
- Khóa customer chặn phiên đăng nhập hiện có. Lịch sử chỉ lộ PII cần thiết; danh sách guest không bao gồm medical notes. Cache riêng bị xóa khi đổi tài khoản, API riêng `no-store`, route quản trị `noindex`.
- Audit ghi actor, target, timestamp, correlation UUID và thay đổi đã chọn. ORM và PostgreSQL trigger chặn UPDATE/DELETE; không tuyên bố chống được quản trị viên database có quyền tắt trigger. Xóa tài khoản dùng soft deletion để giữ audit.
- MFA chặn phiên password-only thay khóa kể cả lúc enrollment đang chờ; khóa hàng user ngăn cùng OTP được chấp nhận đồng thời. Khôi phục khi mất thiết bị/khóa enrollment chưa được xây dựng trong lát cắt này.

## Kiểm chứng

Kết quả local trước commit: toàn bộ backend 110/110; sau sửa validation giá chạy lại 2/2 regression admin/snapshot. Frontend unit 17/17; build/typecheck, Django check và migration drift exit 0; baseline 10/10. Toàn bộ E2E 27/27, gồm 3 ca operations mới, qua browser + PostgreSQL riêng. OpenAPI `--validate` vẫn ghi lỗi annotation của endpoint cũ dù exit 0; đây là tồn đọng #13, không được xem là schema gate đạt.

- `backend/tests/test_operations.py`: quyền/MFA/URL trực tiếp, CSRF, dashboard/CSV từ ledger, công thức/giới hạn 5.000 dòng/ngày lỗi, khóa customer, audit ORM/SQL, hủy nguyên tử/snapshot, ảnh DB nguyên bản, duyệt lại itinerary, capacity/ngày có booking, OTP đồng thời.
- `frontend/e2e/operations.spec.ts`: đăng nhập thật + TOTP, dashboard lấy API DB, tải CSV, tìm/hủy đơn, lịch sử audit, khóa customer, Django admin qua preview proxy; STAFF và CUSTOMER bị chặn, viewport 390 px không tràn trang.
- Fixture trình duyệt chỉ chạy trên database tên `test`/`e2e`, tài khoản `@example.test`; không tạo admin hay đơn giả trong DB ứng dụng.

## Còn lại để đóng issue

1. Quy trình đổi lịch/chênh lệch giá/quota và thao tác hoàn tiền được provider xác minh (#7), kèm UI và E2E.
2. Kiểm chứng staging với cấu hình VNPay sandbox thật; không dùng fixture provider làm chứng cứ.
3. Hoàn thiện hợp đồng OpenAPI và bộ kiểm chứng SRS chung (#13); vận hành hosting/static assets, backup và phục hồi (#14).

Rollback triển khai: quay lại revision ứng dụng trước đó và reverse riêng migration `identity.0004` nếu cần bỏ trigger; không xóa dữ liệu audit, booking hay bytes ảnh. Không tự chạy rollback trên production.
