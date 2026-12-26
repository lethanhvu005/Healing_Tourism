# Dựng staging Healing Tourism trên Render

Cập nhật 2026-12-03. Hướng dẫn dành cho dự án hiện chỉ chạy local; chưa tạo tài nguyên cloud và chưa kiểm chứng deployment công khai. Dùng database mới, tài khoản kiểm thử và VNPay sandbox. Không nhập database chứa thông tin khách hàng thật.

Ứng viên ứng dụng đã kiểm chứng: `29e02e4f6168e80e30cee34f933e40d0d4207390`, nhánh `feat/vertical-slice-catalog`. [CI 47026246523](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/47026246523) xanh cả 4 job: 150 pytest, 17 Vitest, 31 browser tests + 1 empty-DB test, npm audit 0; image runtime và restore ở 8 nhóm dữ liệu tổng hợp đạt. CI không thay thế kiểm chứng staging.

## 1. Tài khoản và tài nguyên

Tạo tài khoản [Render](https://dashboard.render.com/) và kết nối GitHub repository `lethanhvu005/Healing_Tourism`. Tạo project `healing-tourism-staging`, chọn cùng một region cho các dịch vụ (ví dụ Singapore nếu tài khoản có lựa chọn này).

| Tài nguyên | Tên gợi ý | Vai trò |
|---|---|---|
| PostgreSQL 16 | `healing-staging-db` | Database staging riêng |
| Docker Web Service | `healing-staging-web` | Django/Gunicorn và React đã build, cùng origin |
| Docker Background Worker | `healing-staging-holds` | Hết hạn giữ chỗ |
| Docker Background Worker | `healing-staging-notifications` | Gửi outbox qua SMTP sandbox |

Chọn compute trả phí phù hợp cho cả bốn tài nguyên để kiểm chứng đầy đủ. Xem tổng chi phí trong Dashboard trước khi tạo; hướng dẫn này không đăng ký hay thanh toán dịch vụ thay bạn. Không cần mua domain: Render cấp URL `https://<tên-thực-tế>.onrender.com` và TLS. [Web services](https://render.com/docs/web-services), [TLS](https://render.com/docs/tls).

Gói Free chỉ phù hợp xem thử: web ngủ khi không có traffic, không có shell/pre-deploy cần cho quy trình này, chặn SMTP 587; background workers không có Free, DB Free hết hạn sau 30 ngày và không có backup. Vì vậy không dùng cấu hình Free để kết luận đạt vận hành/backup/hiệu năng. [Giới hạn Free](https://render.com/docs/free), [pre-deploy](https://render.com/docs/deploys#pre-deploy-command).

## 2. Database và SMTP sandbox

Trong **New > Postgres**, chọn version 16, database/user riêng, cùng region với ứng dụng. Tại **Info**, lấy Internal Hostname, Database, Username, Password, Port. Tắt external access nếu không cần; các service cùng region vẫn dùng kết nối nội bộ. Không dán password/connection URL vào issue, chat hay Git.

Ứng dụng đọc từng biến `POSTGRES_*`, không tự phân tích `DATABASE_URL`. Dùng `POSTGRES_SSLMODE=require` với Render internal DB; `verify-full` trong mẫu env chung không dùng được với chứng chỉ tự ký của kết nối internal Render. [Kết nối Render Postgres](https://render.com/docs/postgresql-creating-connecting#ssl-modes-for-internal-connections).

Tạo inbox **Email Sandbox** trên Mailtrap, vào **Integration > SMTP** và lấy host/user/password/port hỗ trợ STARTTLS (587). Dùng sandbox để thư thử được giữ trong inbox kiểm thử. Đây là kiểm chứng SMTP/outbox, chưa chứng minh email đến hộp thư khách hàng thật. [Mailtrap Sandbox SMTP](https://docs.mailtrap.io/email-sandbox/setup/sandbox-smtp-integration).

Password SMTP phải dài ít nhất 16 ký tự theo guard của ứng dụng; nếu credential provider cấp không đáp ứng thì cần cấp lại credential phù hợp, không thêm ký tự tùy ý vào password. `DEFAULT_FROM_EMAIL` có thể dùng `Healing Staging <staging@healing.invalid>` cho inbox sandbox.

## 3. Web Service

Chọn **New > Web Service**, kết nối repository và nhập:

| Trường | Giá trị |
|---|---|
| Branch | `feat/vertical-slice-catalog` |
| Language / Runtime | `Docker` |
| Root Directory | Để trống (gốc repository) |
| Docker Build Context | `.` |
| Dockerfile Path | `infrastructure/backend/Dockerfile.production` |
| Docker Command | Để trống, dùng CMD Gunicorn có sẵn |
| Health Check Path | `/api/v1/ready/` |
| Auto-Deploy | Tắt trong lần dựng đầu; deploy commit đã CI xanh |

Không chọn Dockerfile development, không chạy `runserver` hoặc Vite và không tạo Static Site riêng. Frontend build đã nằm trong image và gọi API cùng origin. [Docker trên Render](https://render.com/docs/docker).

Thêm environment variables trước khi deploy. Thay `YOUR-SERVICE.onrender.com` bằng hostname Render thực sự cấp; nếu chỉ biết URL sau lần tạo đầu, cập nhật ngay và redeploy. Không giữ nguyên placeholder:

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.prod
DEPLOYMENT_STAGE=staging
PORT=8000
PUBLIC_APP_URL=https://YOUR-SERVICE.onrender.com
DJANGO_ALLOWED_HOSTS=YOUR-SERVICE.onrender.com
TRUST_PROXY_HEADERS=true
POSTGRES_PORT=5432
POSTGRES_SSLMODE=require
EMAIL_PORT=587
PAYMENT_DEPLOYMENT_MODE=disabled
WEB_CONCURRENCY=2
WEB_THREADS=2
POSTGRES_CONN_MAX_AGE=60
```

Thêm riêng các giá trị từ provider/secret store: `DJANGO_SECRET_KEY`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`. Không để rỗng; DB password tối thiểu 16 ký tự, Django secret tối thiểu 50. Dùng password manager tạo chuỗi ngẫu nhiên ít nhất 64 ký tự cho Django secret và giữ nguyên giữa các lần deploy; không dùng secret local.

`PORT=8000` khớp Gunicorn/healthcheck trong image hiện tại. `TRUST_PROXY_HEADERS=true` dùng cho ingress Render kết thúc TLS; phải kiểm tra public HTTPS không bị redirect loop. Chỉ đặt hostname chính xác trong allowed hosts, không dùng `*`. Cấu hình chung có thể lưu trong Render Environment Group riêng rồi gắn cho cả ba service; không chia sẻ với môi trường khác. [Secrets/env](https://render.com/docs/configure-environment-variables).

Ứng dụng cũng thêm đúng hostname `RENDER_EXTERNAL_HOSTNAME` do Render cấp khi `RENDER=true`; không lấy hostname từ request để tự cho phép truy cập. Không cần nhập hai biến nền tảng này thủ công. Canonical origin và danh sách host cấu hình vẫn được kiểm tra bắt buộc. [Biến Render](https://render.com/docs/environment-variables#render_external_hostname).

Ở **Pre-Deploy Command** của web, nhập:

```sh
/bin/sh -c 'python manage.py check --deploy --fail-level WARNING && python manage.py migrate --noinput'
```

Lệnh này dành cho database staging mới. Những lần release tiếp theo phải xem migration plan và có backup trước migration theo [runbook](ISSUE-14-DEPLOYMENT-RUNBOOK.md). Không đặt migration trong command khởi động các worker.

Nếu đang xem thử bằng **Render Free**, không có Pre-Deploy/Shell: để tạo bảng cho DB staging mới, đặt **Docker Command** thành đúng một dòng, không thêm dấu nháy:

```sh
python start_staging.py
```

Deploy commit có script này. Script yêu cầu `DEPLOYMENT_STAGE=staging`, `DJANGO_SETTINGS_MODULE=config.settings.prod`, chạy deploy checks và migration trước khi chuyển sang Gunicorn; nếu một bước lỗi sẽ không khởi động web. Dùng cho lần bootstrap một web instance, chưa chạy các worker; không dùng cho production hoặc rollout nhiều instance. Khi migration thành công, xóa Docker Command để trở về CMD mặc định. Những release sau cần bước migration riêng và backup theo runbook. Cách này chỉ giúp xem thử, không khắc phục giới hạn SMTP/worker/backup của Free.

Để nạp dữ liệu mẫu chân thật cho toàn bộ luồng người dùng trong staging, đặt thêm `ALLOW_DEMO_DATA=true` và `SEED_DEMO_DATA=true` trước khi deploy. Script sẽ chạy `seed_demo` sau migration trong cùng transaction; dữ liệu luôn được đánh dấu `is_demo_data=true`, lệnh idempotent và chỉ được phép ở staging. Không đặt `SEED_DEMO_DATA=true` ở production.

Nếu log có `/bin/sh: ... python manage.py ... && ...: not found`, shell đã nhận cả chuỗi thành một tên lệnh; dùng script trên thay cho chuỗi `/bin/sh -c` trong Docker Command.

Deploy ứng viên SHA ở đầu tài liệu (hoặc SHA mới hơn đã có CI xanh), ghi SHA và Deploy ID thực tế. Tại Render Shell của web chạy:

```sh
python manage.py migrate --check
python manage.py createsuperuser
```

Nhập email/mật khẩu tài khoản staging khi được hỏi; không đặt password trong command. Đăng nhập giao diện, thiết lập MFA quản trị theo luồng hiện có. Tạo catalog nhỏ qua giao diện quản trị và publish để kiểm chứng dữ liệu từ DB. Deployment chặn `seed_demo`; không tắt guard này để nạp dữ liệu mẫu.

## 4. Hai worker

Chỉ tạo/chạy worker sau khi web migrate thành công. Mỗi worker dùng cùng repo, branch, Dockerfile, build context, SHA và environment group như web. Chọn **Background Worker**; không có public HTTP health path. Để trống Pre-Deploy Command.

`healing-staging-holds` — Docker Command:

```sh
python manage.py expire_holds --loop --interval 30 --batch-size 100
```

`healing-staging-notifications` — Docker Command:

```sh
python manage.py deliver_notifications --loop --interval 30
```

Sau khi worker hoạt động, tại web Shell chạy từng lệnh:

```sh
python manage.py expire_holds --check --max-age 90
python manage.py deliver_notifications --check
```

Cả hai phải exit 0. Lệnh đọc heartbeat trong DB chung; đây là kiểm tra thủ công, chưa phải alert tự động. Không cần Redis/Celery cho hai worker này; chúng dùng dữ liệu PostgreSQL của dự án. Render không tự áp dụng cấu hình read-only/cap-drop/healthcheck của `compose.production.yml`; cần ghi rõ khác biệt của nền tảng trong bằng chứng staging. [Background workers](https://render.com/docs/background-workers).

## 5. Bật VNPay sandbox sau khi web đã khỏe

Cập nhật các biến sau trong environment group, dùng merchant sandbox đã được VNPay cấp:

```dotenv
PAYMENT_DEPLOYMENT_MODE=vnpay_sandbox
VNPAY_TMN_CODE=<merchant-sandbox>
VNPAY_HASH_SECRET=<secret-sandbox>
VNPAY_RETURN_URL=https://YOUR-SERVICE.onrender.com/api/v1/payments/vnpay/return/
```

Hash secret tối thiểu 32 ký tự. Redeploy các service sử dụng group. Cung cấp cho VNPay URL IPN của dự án khi đăng ký/cấu hình tích hợp:

```text
https://YOUR-SERVICE.onrender.com/api/v1/payments/vnpay/ipn/
```

Kiểm tra từ thao tác đặt tour thực: success, cancel/failure, callback lặp, callback muộn và số tiền không khớp. Return URL hiển thị thành công không tự chứng minh booking đã paid; kiểm tra payment/booking/audit trong DB sau IPN hợp lệ. Không dùng endpoint simulator nội bộ trên deployment. Query/refund provider và đổi lịch còn thuộc phần chưa hoàn thành của #7/#11; dựng staging không tự hoàn tất chúng.

## 6. Kiểm chứng public và hoàn thiện #14

Trên PowerShell máy local, thay hostname rồi chạy:

```powershell
$stagingUrl = 'https://YOUR-SERVICE.onrender.com'
curl.exe -fsS "$stagingUrl/api/v1/health/"
curl.exe -fsS "$stagingUrl/api/v1/ready/"
curl.exe -sS -D - -o NUL "$stagingUrl/"
curl.exe -sS -D - -o NUL "$stagingUrl/static/admin/css/base.css"
curl.exe -sS -D - -o NUL "$stagingUrl/this-page-must-not-exist"
```

Health/ready/home/static phải 200, URL sai 404. Trình duyệt cần kiểm tra JS/CSS, mobile, refresh deep link, metadata tour/CMS từ DB, cookie Secure, CSP/HSTS và không có redirect loop. Đăng ký/reset password/booking phải tạo thư trong inbox sandbox; giữ chỗ quá hạn phải được worker xử lý. Chỉ dùng tài khoản và nội dung kiểm thử được phép công khai trên staging.

Để nghiệm thu phần còn lại:

1. **Monitoring:** cấu hình probe public readiness và metrics lỗi/latency/DB; nối kiểm tra heartbeat, outbox và payment exceptions với nơi nhận cảnh báo. Tạo một sự cố thử có kiểm soát trên staging, xác nhận người nhận thực sự nhận cảnh báo và ghi thời gian khôi phục. Dashboard Render xanh không bao phủ tất cả nghiệp vụ.
2. **Backup:** trong trang Recovery của DB trả phí, kiểm tra PITR/retention thực tế. Restore tới một DB mới; không đổi kết nối của ứng dụng đang chạy và không bật worker trên bản restore. Đối chiếu bookings/payments/refunds/inventory/holds/audit/outbox/byte ảnh, đo RPO/RTO gồm thời gian xác minh. Bổ sung bản sao mã hóa ngoài host với retention theo chính sách; không tự coi PITR của provider đáp ứng mọi yêu cầu. [Render recovery](https://render.com/docs/postgresql-backups).
3. **Hiệu năng:** đo mobile CWV theo thiết bị/mạng xác định trước, ghi dataset và tài nguyên. Bài tải 1.000/2.000 CCU cần kế hoạch, giới hạn và ngân sách riêng; không chạy ngay trên instance nhỏ hoặc gọi tải vào VNPay/SMTP bên ngoài.
4. **Release record:** ghi URL staging, Deploy ID/SHA/image identifier thực tế, CI, các kết quả trên, lỗi còn lại và người xác nhận. Không ghi secret hoặc signed payment URLs vào issue.

## 7. Lỗi thường gặp

Nếu đã nhập catalog local có `is_demo_data=true`, staging mặc định vẫn ẩn các bản ghi này. Để trình diễn dữ liệu tổng hợp, đặt đồng thời `DEPLOYMENT_STAGE=staging` và `ALLOW_DEMO_DATA=true`, rồi redeploy code có hỗ trợ tùy chọn này. Production luôn chặn demo, kể cả khi biến opt-in được đặt true. Không sửa cờ demo thành dữ liệu thật để vượt bộ lọc. Kiểm tra `POSTGRES_DB` trỏ đúng database vừa nhập; API rỗng không tự chứng minh DB chưa có bản ghi.

| Triệu chứng | Kiểm tra |
|---|---|
| Startup báo thiếu cấu hình | Tên biến trong lỗi, environment group đã gắn đúng service; không in toàn bộ env |
| `DisallowedHost` hoặc readiness 400 | Hostname Render thực tế có trong `DJANGO_ALLOWED_HOSTS` |
| Redirect loop | `PUBLIC_APP_URL` HTTPS đúng domain; `TRUST_PROXY_HEADERS=true` qua ingress Render |
| DB certificate verify failed | Internal hostname cùng region, SSL mode `require` |
| Bảng không tồn tại | Pre-deploy đã chạy migration trên đúng DB staging |
| SMTP timeout / notification FAILED | Service trả phí, port STARTTLS, credential của inbox sandbox, heartbeat worker |
| Ảnh/tour trống | DB mới chưa có catalog publish; tạo qua quản trị, ảnh phải đọc từ API/DB |
| Port detection failure | `PORT=8000`, Dockerfile production, Gunicorn không bị thay bằng worker command |

Nếu đã nhập đúng host nhưng vẫn 400: kiểm tra SHA mới thực sự đang chạy và tìm log `event=disallowed_host`. Log này có `requestHost`, `allowedHosts`, `renderHostname`, `forwardedHost`, `useForwardedHost` để đối chiếu hostname nhận được với cấu hình runtime. Chỉ hostname có ký tự/độ dài giới hạn được ghi; chuỗi chứa URL, credentials hoặc ký tự điều khiển bị che. Không bật DEBUG, không dùng wildcard và không bật tin cậy forwarded host chỉ để bỏ qua lỗi. Bộ lọc cũ chỉ ghi exception type nên không đủ bằng chứng xác định hostname sai ở đâu.

Sau khi tạo được web service, chỉ cần cung cấp URL `https://…onrender.com` và trạng thái deploy để tiếp tục kiểm chứng; không cần gửi password hoặc secret qua chat. Hướng dẫn này chuẩn bị staging, chưa phải phê duyệt hay bằng chứng deployment production.

## 8. Kết nối Neon PostgreSQL 16 (Pooled Endpoint & PgBouncer)

Nếu sử dụng **Neon PostgreSQL 16** làm cơ sở dữ liệu staging thay cho Render Postgres:

1. **Tách rõ Pooled Endpoint vs Direct Endpoint**:
   - **Ứng dụng Web & Background Workers**: dùng **Pooled Host** có hậu tố `-pooler` (ví dụ `ep-xxxx-pooler.<region>.aws.neon.tech`) kèm PgBouncer transaction pooling để tránh cạn kết nối khi nhiều Gunicorn worker chạy đồng thời.
   - **Chạy migration (`python manage.py migrate`)**: ưu tiên chạy qua **Direct Host** (không có `-pooler`) khi cần lock DDL dài, hoặc đảm bảo không dùng server-side cursor.
2. **Biến môi trường khuyến nghị cho Render + Neon**:
   ```dotenv
   POSTGRES_HOST=ep-xxxx-pooler.<region>.aws.neon.tech
   POSTGRES_PORT=5432
   POSTGRES_DB=neondb
   POSTGRES_USER=<neon-role>
   POSTGRES_PASSWORD=<neon-password-min-16-chars>
   POSTGRES_SSLMODE=require
   POSTGRES_CONN_MAX_AGE=0
   POSTGRES_CONN_HEALTH_CHECKS=true
   POSTGRES_DISABLE_SERVER_SIDE_CURSORS=true
   ```
   - `POSTGRES_CONN_MAX_AGE=0` tránh giữ kết nối nhàn rỗi khi Neon kích hoạt scale-to-zero hoặc PgBouncer thu hồi slot.
   - `POSTGRES_CONN_HEALTH_CHECKS=true` tự kiểm tra sức khỏe kết nối trước khi tái sử dụng (Django 5.2).
   - `POSTGRES_DISABLE_SERVER_SIDE_CURSORS=true` ngăn lỗi `InvalidCursorName` trong chế độ transaction pooling của PgBouncer.
3. **Kiểm tra sau khi deploy đợt nâng cấp (Navigation, Filter, Guides, Community)**:
   - Xác minh migration mới của `partner` (`0002`), `inventory` (`0005`–`0006`) và `content` (`0005`) đã apply sạch (`python manage.py migrate --check`).
   - Kiểm tra `GET /api/v1/tours/filter-options/`, `GET /api/v1/search/?q=da+lat`, `GET /api/v1/guides/` và `GET /api/v1/community/posts/` trả về `200 OK` với dữ liệu thật từ Neon (và ẩn dữ liệu demo khi `ALLOW_DEMO_DATA=false`).
   - Kiểm tra độ ổn định kết nối và dung lượng bảng `community_post_images` (cân nhắc chuyển sang S3/R2 object storage khi lưu lượng ảnh cộng đồng tăng lớn).

