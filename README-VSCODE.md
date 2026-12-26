# Dữ liệu mẫu Sơn Trà — Healing Tourism

Ảnh cây đa do người dùng cung cấp được giữ trong một bộ seed nhẹ, cùng dữ liệu mô tả Sơn Trà và đỉnh Bàn Cờ. Repo công khai **không chứa** ảnh nhóm chưa xác nhận quyền công khai hoặc ảnh tư liệu riêng Mũi Nghê. Bộ ZIP local đầy đủ có thể dùng thông qua `--data-dir` (đường dẫn đến thư mục `son_tra` chứa JSON và media).

## Chạy thử trên VS Code

Tại repo:

```powershell
git switch feat/vertical-slice-catalog
git pull --ff-only
cd backend
python manage.py check
python manage.py migrate
```

Kích hoạt môi trường ảo và cài dependency theo README chính. **Trỏ đến DB local**, bật `DEBUG=True` và `ALLOW_DEMO_DATA=True` bằng cấu hình Django của dự án. Không dùng Neon production để preview.

Với DB thử nghiệm mới, tạo dữ liệu nền bằng `python manage.py seed_demo`. Sau đó:

```powershell
python manage.py seed_son_tra --preview
python manage.py seed_son_tra --apply --preview
python manage.py runserver
```

Lệnh đầu tiên dry-run, rollback mọi thay đổi DB. Lệnh thứ hai thêm dữ liệu demo có thể xem nhưng không có lịch nhận khách. Để dùng thêm ảnh riêng đã được đồng ý, giải nén bộ ZIP local vào thư mục riêng rồi thêm `--data-dir "C:/.../son_tra" --include-people`. Không commit ảnh cá nhân hoặc thư mục ảnh sinh ra vào repo công khai.

Terminal khác ở root:

```powershell
cd frontend
npm install
npm run dev
```

Xem `/destinations`, `/tours`, `/experiences`, `/guides`. Giá chỉ minh họa, không tạo hướng dẫn viên/chứng chỉ/đánh giá/booking giả. Tour preview dùng điểm đến Sơn Trà đã được seed demo xác minh trong DB local, không tự tạo tọa độ hoặc kiểm duyệt thực địa.

## Neon

Để nhập dữ liệu demo nháp vào DB từ xa đã migrate và có đối tác DEMO, cấu hình biến môi trường bí mật DATABASE_URL ngoài Git, tắt ALLOW_DEMO_DATA, sau đó:

```powershell
python manage.py seed_son_tra --remote-drafts
python manage.py seed_son_tra --remote-drafts --apply
```

Không tự xuất bản, xác minh an toàn, tạo lịch khởi hành hoặc upload ảnh có người lên production. Không chạy seed_demo trên production. Dùng branch Neon staging để kiểm tra trước. Mũi Nghê chỉ lưu tư liệu riêng, không tạo tour. Command không xóa hoặc ghi đè dữ liệu hiện có.
