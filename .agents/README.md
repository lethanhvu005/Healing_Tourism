# Healing Tourism – Antigravity workspace kit

## Cài đặt
Giải nén ZIP vào thư mục gốc repository, sao cho có `.agents/rules/` và `.agents/skills/` bên cạnh mã nguồn. Nếu đã có `.agents`, sao lưu và hợp nhất thủ công để không ghi đè rules/skills của dự án. Mở đúng workspace trong Antigravity, kiểm tra Customizations > Skills & Rules; mở phiên mới nếu chưa cập nhật. Không cần cài plugin hoặc chạy script nào từ gói này.

Chỉ gồm hướng dẫn Rules/Skills; không kèm SRS, ảnh mẫu UI, source website, credentials, dữ liệu khách hàng hoặc script chạy tải.

## Prompt bắt đầu
> Đọc các workspace rules trong .agents/rules và sử dụng repository-audit, product-delivery. Rà soát repo hiện tại hoặc nếu repo trống thì đề xuất kiến trúc phù hợp. Xây dựng Healing Tourism theo từng vertical slice, ưu tiên nghiệp vụ đặt tour, bảo mật, tồn chỗ và thanh toán sandbox, giao diện responsive, quản trị. Không ghi đè mã nguồn đang hoạt động hoặc tự deploy production. Báo cáo kế hoạch, acceptance criteria, kiểm thử, kết quả và phần chưa hoàn thành. Dùng skill phù hợp cho mỗi nhiệm vụ.

## Gọi skill khi cần
- `/repository-audit` — khảo sát repo.
- `/product-delivery` — kế hoạch phát triển.
- `/booking-inventory` — đặt tour và giữ chỗ.
- `/security-review` — kiểm tra bảo mật.
- `/load-testing` — kiểm thử chịu tải trong staging được phép.
- `/ci-cd-release` — kiểm tra điều kiện phát hành.
Có thể gọi bằng tên skill trong prompt nếu giao diện không hỗ trợ slash command.

## Mục tiêu, không phải bảo đảm
1.000 CCU là mục tiêu tải chuẩn, 2.000 là spike đề xuất; chỉ xác nhận sau kiểm thử thực tế. Không đồng nghĩa 1.000 RPS. Các ngưỡng SLO, RPO, RTO, latency, Core Web Vitals và workload là mục tiêu đề xuất, cần xác nhận với chủ dự án và giới hạn hạ tầng. Rules không thay thế phân quyền công cụ, kiểm thử hay giám sát của con người.

## Tài liệu định dạng
- https://antigravity.google/docs/rules/
- https://antigravity.google/docs/skills/
- https://antigravity.google/docs/customization-discovery/
