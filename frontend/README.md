# Healing Tourism — Frontend

Ứng dụng React + TypeScript, chạy bằng Vite. Điều hướng dùng React Router; dữ liệu máy chủ dùng TanStack Query.

## Chạy dự án

Dùng Node 22.13+ (nhánh 22), Node 24 hoặc 26+. Lockfile hiện dùng Vite 8, Vitest 5 và React Router 7. Giữ React 18; setup matcher Vitest ở `src/test/setup.ts`.

```sh
npm ci
npm run dev
```

Vite dùng cổng `5173` (tự chọn cổng kế tiếp nếu bận). `/api`, `/admin` và `/static` được proxy đến Django tại `http://127.0.0.1:8000`. Có thể đặt `VITE_PROXY_TARGET` trong `.env.local` để đổi địa chỉ backend. Không đưa thông tin bí mật vào biến `VITE_*` vì chúng có thể được đóng gói vào trình duyệt.

## Cấu trúc

```text
frontend/
├── public/assets/             # Ảnh tĩnh, truy cập qua /assets/...
├── src/
│   ├── app/
│   │   ├── App.tsx            # Ghép layout và các route
│   │   ├── AppProviders.tsx   # QueryClientProvider và BrowserRouter
│   │   └── AppRoutes.tsx      # Khai báo URL của ứng dụng
│   ├── components/
│   │   ├── layout/           # Header, Footer dùng chung
│   │   └── ui/               # QueryState: trạng thái lỗi/rỗng
│   ├── features/
│   │   ├── home/             # Trang chủ và CSS riêng
│   │   ├── catalog/          # Tour, điểm đến, TourCard và kiểm thử trang
│   │   ├── auth/             # Đăng nhập, đăng ký
│   │   ├── account/          # Hồ sơ, danh sách yêu thích
│   │   └── booking/          # Checkout, đơn đặt tour
│   ├── services/api/         # API Django, kiểu dữ liệu và kiểm thử API
│   ├── styles/               # Tokens, CSS nền và các style dùng chung
│   ├── utils/                # Hàm thuần dùng chung, ví dụ formatVnd
│   ├── test/                 # Thiết lập Vitest/Testing Library
│   ├── legacy/               # Mã demo cũ được giữ lại, không dùng ở luồng chính
│   └── main.tsx              # Khởi tạo React và thứ tự nạp CSS
├── e2e/                      # Playwright, chạy với frontend/backend đang hoạt động
└── vite.config.ts            # Dev server, proxy và Vitest
```

## Quy ước phát triển

- Đặt trang mới trong `features/<tính-năng>/pages`, sau đó đăng ký ở `app/AppRoutes.tsx`.
- Component riêng một tính năng nằm trong `features/<tính-năng>/components`. Chỉ đưa vào `components/` khi thực sự dùng chung giữa nhiều tính năng.
- Gọi API thông qua `services/api`; giữ xử lý request, CSRF, cookie và kiểu dữ liệu tại lớp này. `authBookingApi.ts` hiện dùng chung cơ chế xác thực cho tài khoản, yêu thích và đặt chỗ.
- Giữ trạng thái giao diện tại component; dùng TanStack Query cho dữ liệu máy chủ. Không dùng dữ liệu demo làm phương án thay thế khi API lỗi.
- Kiểm thử đặt cạnh tính năng/module trong `__tests__`. `test/setup.ts` chỉ chứa thiết lập chung.
- Giữ thứ tự CSS trong `main.tsx`: `global.css` → `app.css` → CSS trang chủ. Đợt tổ chức này giữ nguyên thứ tự cascade để bảo toàn giao diện hiện có.
- `legacy/` lưu prototype cũ với session, booking và dữ liệu demo. Không import từ thư mục này vào code sản phẩm. Hàm định dạng tiền đã chuyển ra `utils/format.ts`.
- `dist/`, `node_modules/` và `test-results/` là đầu ra/công cụ cục bộ, không phải mã nguồn cần chỉnh sửa.

## Kiểm tra

```sh
npm run lint
npm audit --audit-level=high
npm run typecheck
npm test
npm run build
```

Kiểm tra E2E tích hợp khi Django, cơ sở dữ liệu và Vite đã sẵn sàng:

```sh
npm run test:e2e
```

Playwright mặc định truy cập `http://127.0.0.1:5173`; đặt `E2E_BASE_URL` nếu dùng địa chỉ khác. Test trên Windows dùng Microsoft Edge; CI dùng Chromium của Playwright. Unit test dùng dữ liệu giả lập có kiểm soát để kiểm tra hợp đồng API và trạng thái giao diện, không chứng minh kết nối cơ sở dữ liệu thật.

Deployment dùng image build tĩnh và Gunicorn/WhiteNoise, không chạy Vite dev/preview. HTML nhận metadata DB qua Django; hướng dẫn và giới hạn nghiệm thu tại [runbook](../docs/project/ISSUE-14-DEPLOYMENT-RUNBOOK.md).
