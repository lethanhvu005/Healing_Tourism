# Issue #10 — CMS, đánh giá, hỗ trợ và thông báo

Lát cắt triển khai ngày 2026-12-02 trên `feat/vertical-slice-catalog`. Phạm vi là chức năng ứng dụng và kiểm thử PostgreSQL/browser; không chứng nhận vận hành SMTP, hosting hoặc thanh toán production.

## Quản trị nội dung từ DB

Đăng nhập `/login`, xác minh MFA, vào `/management/catalog` → **CMS và bài viết**. ADMIN/SUPER_ADMIN có quyền chỉnh sửa; không cấp CMS cho STAFF/PARTNER/CUSTOMER.

| Kind / slug | Nơi hiển thị |
|---|---|
| POST / slug tự chọn | `/blog`, `/blog/:slug`; có danh mục, lọc và phân trang |
| PAGE / `about`, `contact`, `faq`, `policies` | Bốn trang độc lập tương ứng; contact có form lưu ticket |
| CONFIG / `brand` | Tên thương hiệu và ảnh logo ở header/footer |
| CONFIG / `home-hero` | Tiêu đề/mô tả hero, SEO trang chủ |
| CONFIG / `footer` | Tiêu đề, mô tả và các khối nội dung footer |
| BANNER / slug tự chọn | Các banner dưới hero, theo sort_order |

Nội dung có DRAFT/PUBLISHED/HIDDEN. API công khai, sitemap và metadata chỉ lấy PUBLISHED; URL bài không tồn tại/nháp trả HTML 404. Các trang thông tin chưa có nội dung hiển thị trạng thái chưa xuất bản, không tự bịa chính sách hay thông tin liên hệ. Nội dung generic của thiết kế hero/brand vẫn được giữ khi chưa cấu hình.

`blocks` là nội dung định dạng có cấu trúc: `paragraph`, `heading`, `quote`, `bullet`, `link`, mỗi khối có `text`; link thêm `url` nội bộ hoặc HTTPS. Giới hạn 100 khối, 5.000 ký tự/khối. Ví dụ dữ liệu nhập trong admin:

```json
[{"type":"heading","text":"Chuẩn bị cho hành trình"},{"type":"paragraph","text":"Nội dung do đơn vị vận hành biên tập."},{"type":"link","text":"Liên hệ hỗ trợ","url":"/contact"}]
```

Không nhận HTML thực thi; React/DOM hiển thị text đã escape. Mỗi lần lưu CMS có `ContentRevision` và audit actor/correlation/status. Có thể đối chiếu bản cũ trong lịch sử và nhập lại thành DRAFT để kiểm tra trước khi xuất bản; không xóa bản lịch sử. Ảnh JPEG/PNG/WebP ≤5 MB, ≤16 triệu pixel được kiểm tra nội dung rồi lưu bytes trong PostgreSQL. Không ghi file media lâu dài. Asset chưa được dùng trong nội dung xuất bản không có URL công khai hoạt động.

## Đánh giá và hỗ trợ

- Khách viết review từ `/my-bookings/:id` khi đơn COMPLETED của chính mình; mỗi booking tối đa một review, rating 1–5, comment tối đa 5.000 ký tự, tối đa 3 ảnh. Khóa booking và unique constraint chống gửi đồng thời/trùng.
- Review mới PENDING; admin xem ảnh trong khu vực có MFA, duyệt/ẩn tại `/admin/content/review/`. Ảnh và nội dung chưa duyệt không lộ ra API công khai. Nhãn **Đã tham gia** kiểm tra booking/user/tour/status; review cũ thiếu liên kết không được tự gắn nhãn này.
- Aggregate chỉ tính review PUBLISHED của tài khoản chưa xóa, cập nhật dưới khóa hàng tour; trường điểm/count trong tour admin chỉ đọc. Migration đưa review cũ chưa có bằng chứng moderation về PENDING và xóa aggregate cũ để không tiếp tục quảng bá điểm chưa duyệt.
- Báo cáo vi phạm lưu DB, unique theo reporter/review; admin xử lý trạng thái tại `/admin/content/reviewreport/`. Đối tác chỉ trả lời review thuộc tour mình đang được phép công khai; server chặn đối tác khác. Khách không thấy email/tên tài khoản của người viết review.
- `/contact` nhận yêu cầu khách vãng lai có email và CSRF; `/support` cho tài khoản xem và trả lời ticket của mình. STAFF xem/xử lý ticket; ADMIN phải MFA. PARTNER chỉ được đọc ticket do chính tài khoản đó tạo, không được xem ticket khách của tour.
- Ticket có thread và lịch sử OPEN/IN_PROGRESS/CLOSED; `expectedStatus` ngăn ghi đè thao tác từ trang cũ. Khách không tự đổi trạng thái hoặc trả lời ticket đã đóng. Tin nhắn và nội dung free text không ghi vào audit metadata.

## Thông báo và marketing

`NotificationOutbox` có recipient_user, read_at, trạng thái gửi/retry/lỗi và dedup_key. `/inbox` chỉ hiển thị sự kiện của tài khoản hiện tại; đánh dấu đã đọc kiểm tra owner. Luồng nghiệp vụ tạo thông báo trong transaction cho tạo/xác nhận/hủy booking, thanh toán được xác minh, đổi departure, trạng thái refund, hỗ trợ và hủy do thời tiết. Refund COMPLETED chỉ phát sự kiện khi có provider_refund_ref. Đổi lịch được theo dõi khi booking lưu departure mới; **quy trình nghiệp vụ đổi lịch/thu chênh lệch vẫn thuộc #7**, không được sửa FK thủ công để bỏ qua tồn chỗ/snapshot.

Worker hiện hữu `deliver_notifications` gửi email, retry có backoff, tối đa 5 lần rồi FAILED; trả về 0 email không còn bị đánh dấu SENT. Message-ID ổn định. Test xác nhận lỗi trước khi gửi → retry một lần thành công → chạy lại không gửi tiếp, và rollback DB không tạo outbox. SMTP có cửa sổ lỗi không xác định sau khi server đã nhận nhưng process chưa ghi SENT: **không cam kết exactly-once delivery**; cần kiểm chứng provider/idempotency khi triển khai #14. Không phát thông báo thành công chỉ từ redirect thanh toán.

`/newsletter` có checkbox consent riêng, trạng thái PENDING và email xác nhận có token ký; sau người dùng xác nhận mới ACTIVE. Email xác nhận đăng ký thành công có link UNSUBSCRIBE. Token xác nhận hết hạn sau 24 giờ, không dùng lại; token nằm ở fragment và được xóa khỏi address bar sau khi đọc. Có cooldown theo email và rate limit; yêu cầu gửi lại làm thông báo cũ hết hiệu lực. Không có job gửi chiến dịch marketing tự động trong lát cắt này. Consent newsletter độc lập với tùy chọn marketing của profile; không tự bật consent từ đặt tour/hỗ trợ.

Xóa tài khoản ẩn danh ticket/thread, xóa ảnh review, nội dung báo cáo/reply do người dùng cung cấp, cập nhật aggregate và hủy email chờ. Subscription newsletter cùng email chỉ bị ngừng/ẩn danh khi email tài khoản đã xác minh; tài khoản chưa chứng minh quyền sở hữu email không được sửa subscription của địa chỉ đó. Link hủy riêng trong email vẫn hoạt động độc lập. Export dữ liệu cá nhân bổ sung thread, ảnh/report review; thông tin newsletter chỉ xuất khi email tài khoản đã được xác minh.

## Bằng chứng và vận hành

Kiểm tra local ngày 2026-12-02: `pytest -q` đạt 121 test (exit 0); `npx playwright test --workers=1 --reporter=list` đạt 31 test với PostgreSQL/Django thật (exit 0); `npm run test` đạt 17 test, `npm run build`, Django check/migration check và 10 QA baseline đều exit 0. Đây là bằng chứng local; SHA và run CI tương ứng được ghi trong comment nghiệm thu issue #10 sau khi push. OpenAPI vẫn báo 117 lỗi/30 loại và 4 cảnh báo có sẵn, được theo dõi riêng ở #13; exit 0 của lệnh sinh schema không chứng minh schema đầy đủ.

- `backend/tests/test_content_community.py`: admin → DB → API/metadata, draft/image visibility, rich-text rejection, review eligibility/ownership/moderation/provider isolation, contact CSRF, ticket/inbox ownership, newsletter confirm/unsubscribe, email retry/dedup và transaction rollback, schedule/refund events.
- `frontend/e2e/content-community.spec.ts`: admin xuất bản bài và đọc lại qua browser, escaped text, review/ảnh → moderation → tour, customer/staff support thread + inbox/mobile 390 px, newsletter dùng email transport thật trong bộ test locmem để lấy link đã được worker xử lý.
- Fixture trình duyệt và helper email chỉ chạy DB có tên `test`/`e2e`, tài khoản `@example.test`. Không seed bài/chính sách/ticket/review giả vào DB ứng dụng.
- Áp dụng migrations content 0003/0004, support 0002, payment 0006 trước khi chạy revision mới. Review cũ cần duyệt lại. Các outbox cũ không có recipient_user không tự gán theo email; inbox bắt đầu từ sự kiện có ownership xác định.
- Triển khai production cần SMTP và worker giám sát/backup/restore theo #14. Vẫn giữ tồn đọng OpenAPI chung #13 và VNPay thật #7. Không dùng kết quả local để chứng nhận hai phần này.
- Rollback ứng dụng nên giữ migration mở rộng và dữ liệu mới để tránh mất nội dung, ảnh, tin nhắn. Không tự reverse/drop bảng có dữ liệu; cần kế hoạch dữ liệu được phê duyệt nếu rollback schema.
