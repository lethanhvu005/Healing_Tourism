---
trigger: always_on
description: Phạm vi sản phẩm và nghiệp vụ
---

# Phạm vi sản phẩm và nghiệp vụ

- Sản phẩm là website khám phá và đặt tour Healing Tourism tại Việt Nam; customer, staff, partner, admin, super-admin có quyền tách biệt. Giai đoạn đầu bán tour tập trung; marketplace và dịch vụ bổ trợ chỉ mở khi được yêu cầu.
- Luồng công khai: home, explore, tours, tour detail, destinations/detail, activities/detail, search/filter/sort, blog/detail, about/contact/FAQ/policies. Luồng khách: auth, profile, favorites, checkout, payment, confirmation, bookings/detail, cancellation/refund, reviews, notifications, support, privacy.
- Admin: quản lý tour, ảnh, lịch trình, gói, lịch khởi hành/sức chứa, giá, điểm đến, danh mục, CMS, đơn, thanh toán/hoàn tiền, khách, voucher, đối tác, báo cáo, quyền, nhật ký. Partner: hồ sơ, tour, lịch, đơn thuộc tenant, doanh thu/đối soát, review. Staff: hỗ trợ và xác nhận theo quyền.
- Dữ liệu thật do backend PostgreSQL cung cấp qua Django REST API; demo phải gắn nhãn `is_demo_data=True` và bị chặn hiển thị ở production (`ALLOW_DEMO_DATA=False`). Không giả lập giao dịch thành công hoặc đánh giá thật. Không tạo button rỗng; nếu chưa có backend thì đánh dấu feature chưa sẵn sàng và hiển thị Empty/Error State trung thực.
- Tour có điều kiện tham gia, tuổi, giám sát, đơn vị tổ chức đã xác minh, bảo hiểm nếu áp dụng, chính sách thời tiết/hủy và hỗ trợ. Chặn đặt nếu không đủ điều kiện hoặc thiếu xác minh cần thiết; không quảng cáo điều trị bệnh. Không tự công bố hành trình nguy hiểm, chưa kiểm chứng.
- Không coi scope mở rộng vé xe/tàu/máy bay, lưu trú, AI, app mobile là cam kết MVP. Dùng feature flag và adapter khi phù hợp.
