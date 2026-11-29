---
trigger: always_on
description: Tồn chỗ, giao dịch, hoàn tiền
---

# Tồn chỗ, giao dịch, hoàn tiền

- Booking, payment, refund có state machine riêng. Chỉ transition hợp lệ tại server; lưu lịch sử và snapshot giá/chính sách/gói tại thời điểm đặt. Không lấy giá từ frontend.
- Kiểm tra tồn chỗ theo departure/package và pool dùng chung. Giữ chỗ với TTL ở DB, transaction atomic và lock/conditional update phù hợp; ràng buộc confirmed + active holds <= capacity. Hết hạn giải phóng idempotent. Không dùng cache lock làm hàng rào duy nhất.
- Idempotency key theo scope user/operation; unique constraint và request fingerprint, replay cùng kết quả, từ chối reuse khác payload. Retry hữu hạn, không tạo đơn/thu tiền hai lần. Cấm confirm nếu chưa có hold hợp lệ hoặc quy trình ngoại lệ đã xác minh.
- Webhook phải kiểm chữ ký theo SDK/tài liệu provider, raw body khi cần, timestamp/replay protection nếu hỗ trợ, merchant/order/currency/amount, event ID unique. Redirect chỉ để hiển thị chờ xác minh. Xử lý event lặp, out-of-order, thanh toán muộn sau hold expiry bằng trạng thái exception/reconcile, không tự cấp chỗ vượt capacity.
- Refund không vượt tổng đã thu trừ refund trước; yêu cầu duyệt theo quyền, lưu provider ref và trạng thái riêng. Đối soát định kỳ; không sửa trực tiếp ledger. Email/notification phát từ outbox hoặc cơ chế durable tương đương sau commit, retry có deduplication.
