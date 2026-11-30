---
trigger: always_on
description: Kiến trúc, code quality, API
---

# Kiến trúc, code quality, API

- Ưu tiên modular monolith, ranh giới module catalog, identity, inventory, booking, payment, content, support, partner. Tách UI, use case, domain, persistence, integration; không để business logic phân tán tại client. Stateless app; state bền vững đặt trong DB, cache chỉ hỗ trợ.
- Dùng type strict nếu stack hỗ trợ, schema validation runtime tại boundary, error model thống nhất, timeout/cancellation, pagination có giới hạn và API contract rõ. Không leak stack trace. Kiểm tra authz theo đối tượng và tenant ở server.
- Không thêm dependency trùng chức năng; kiểm tra license, maintenance, lockfile, nguồn tin cậy, compatibility và security advisories. Không ép rewrite repo. Không thêm microservice, queue hoặc Redis khi chưa có nhu cầu đo được.
- Lưu tiền VND bằng số nguyên (`BigIntegerField`) hoặc decimal chính xác; không float. Lưu timestamps UTC, hiển thị Asia/Ho_Chi_Minh; phân biệt local date lịch khởi hành. IDs public không được coi là cơ chế xác thực. PostgreSQL là Single Source of Truth duy nhất cho toàn bộ dữ liệu nghiệp vụ, giá, tồn chỗ và cấu hình; tuyệt đối không hardcode danh sách tour, giá, đánh giá hoặc số liệu thống kê trong Python/React.
- Dùng migrations có version, constraints, foreign keys, unique, indexes theo query thực, transaction. Không chạy destructive migration tự động; dùng expand/contract và rollback tương thích.
