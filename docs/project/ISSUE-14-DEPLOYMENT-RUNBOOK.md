# Deployment candidate và runbook vận hành

Cập nhật 2026-12-03, issue #14. Các bước dưới đây chuẩn bị ứng viên phát hành; chưa có deployment production, SMTP delivery thật, cảnh báo tới người trực, CWV/load benchmark hay RPO/RTO production được nghiệm thu. Không dùng CI xanh để bỏ qua các phần này. Bằng chứng theo SHA và CI ghi ở [issue #14](https://github.com/lethanhvu005/Healing_Tourism/issues/14).

Nếu hiện chỉ có môi trường local, bắt đầu từ [hướng dẫn dựng staging trên Render](ISSUE-14-STAGING-RENDER.md): database riêng, web và hai worker, SMTP sandbox, VNPay sandbox, cách thu thập bằng chứng cho issue #14.

## Cấu hình và image

- `docker-compose.yml` và Dockerfile cũ là development. Deployment dùng riêng `compose.production.yml` và `infrastructure/backend/Dockerfile.production`; không merge hai cấu hình vì development có fallback secret/ports.
- Image nhiều stage: Node 22 build React, Python 3.13 chạy Gunicorn + WhiteNoise; không chạy Vite/runserver ở runtime. Base images khóa digest, Node dùng `npm ci`, Python dùng lockfile có hash. Runtime non-root, read-only, chỉ `/tmp` ghi được; không tự migrate khi worker boot.
- `config.settings.prod` từ chối thiếu/cấu hình phát triển cho secret, DB, host/origin, SMTP và chế độ payment. Mẫu `infrastructure/production.env.example` để trống secret và cố ý không chạy được. Giao diện render HTML có metadata DB; JS/CSS/ảnh build phục vụ tĩnh, ảnh tour/CMS vẫn lấy từ PostgreSQL qua API.
- `PAYMENT_DEPLOYMENT_MODE=disabled` chặn khởi tạo thanh toán. `vnpay_sandbox` chỉ được phép khi `DEPLOYMENT_STAGE=staging`, cần merchant/hash/return URL thật; callback phải cùng HTTPS origin. Chưa có adapter live, không nhận thanh toán thật bằng cấu hình này.
- `POSTGRES_SSLMODE=verify-full` với CA đã mount cho DB bên ngoài. Chỉ dùng `disable` khi DB nằm trong mạng riêng đã được xác minh (smoke test tạo mạng Docker riêng). Không đưa DB ra internet.
- `TRUST_PROXY_HEADERS=true` chỉ khi application socket riêng được truy cập qua ingress tin cậy, ingress ghi đè `X-Forwarded-Proto`/host. Mẫu TLS Nginx: `infrastructure/nginx/production.conf.example`; thay domain/certificate và chạy `nginx -t` trên host trước release. Compose chỉ bind loopback `127.0.0.1:8100`. Local smoke giả lập header trên socket riêng, không chứng nhận certificate/DNS live.
- SMTP bắt buộc STARTTLS; thông tin gửi cung cấp bên ngoài source. Không chạy notification worker với hộp thư khách hàng thật trong kiểm thử.

## Kiểm tra và phát hành

Trước phát hành: xác nhận CI đúng SHA, review migration tương thích, backup hợp lệ, domain/TLS/SMTP/DB/alert sink và người trực. Deployment thật cần người dùng phê duyệt sau khi đã xem ứng viên và bằng chứng.

```sh
# Build candidate; tag theo SHA, lưu image ID/digest trong release record.
docker build -f infrastructure/backend/Dockerfile.production -t healing-tourism:COMMIT_SHA .
python tests/production_smoke.py --image healing-tourism:COMMIT_SHA

# Trên deployment host, sau phê duyệt, dùng image đã xác minh và env riêng ngoài Git.
export APP_IMAGE=registry.example/healing-tourism@sha256:VERIFIED_DIGEST
export DEPLOY_ENV_FILE=/secure/healing/deployment.env
docker compose -f compose.production.yml run --rm web python manage.py check --deploy --fail-level WARNING
docker compose -f compose.production.yml run --rm web python manage.py migrate --plan
# Backup/snapshot trước migration; ưu tiên expand/contract tương thích image cũ.
docker compose -f compose.production.yml run --rm web python manage.py migrate --noinput
docker compose -f compose.production.yml up -d
docker compose -f compose.production.yml ps
```

Xác minh từ public HTTPS: health/ready 200, JS và `/static/admin/css/base.css` 200, deep link tour/CMS có metadata DB, URL không tồn tại 404, phiên/CSRF Secure, không hiện demo. Kiểm tra admin MFA, worker heartbeat, email bằng hộp thư staging được phép, VNPay sandbox bằng merchant staging. Chỉ mở traffic khi các bước bắt buộc thành công.

## Health, log và cảnh báo

- `/api/v1/health/`: tiến trình còn trả lời; `/api/v1/ready/`: truy vấn DB thành công, lỗi DB trả 503. Khi DB mất kết nối, public HTML trả 503/noindex thay vì báo website khỏe. Health endpoint không thay thế chứng cứ migration, khả năng booking hoặc worker.
- `/api/v1/metrics/`: counters RED theo process và counters PostgreSQL cho expired holds, outbox, payment/refund reconciliation. Endpoint trả `404` nếu chưa cấu hình `METRICS_TOKEN`; monitor phải gửi `X-Metrics-Token` từ secret store. Không đưa token vào URL hoặc log. `python manage.py check_operational_alerts --fail-on-critical` xuất JSON cảnh báo và exit khác 0 khi có P0; thêm `--notify` chỉ với `ALERT_WEBHOOK_URL` HTTPS đã được cấp quyền.
- `python manage.py expire_holds --check --max-age 90` và `python manage.py deliver_notifications --check`: exit khác 0 nếu heartbeat thiếu/quá hạn/lỗi. Compose sử dụng riêng cho từng worker.
- JSON request logs chỉ có route template (không path thật/query), method, status, durationMs, correlationId; formatter deployment bỏ message tự do của thư viện vì có thể chứa token/PII. Gunicorn/ingress tắt access log chứa URL. Không log request body, cookies, Authorization hoặc secret. Đổi secret xong không in env qua `docker inspect`/`compose config` vào báo cáo.
- Riêng lỗi `DisallowedHost`, log ghi hostname có giới hạn ký tự/độ dài, allowlist đang chạy và hostname nền tảng Render để chẩn đoán 400. Không ghi raw exception/request; credentials, URL và control characters trong các trường hostname bị che. Cơ chế này không thay đổi kiểm tra Host hay tin cậy forwarded headers.
- Hệ thống giám sát còn phải được gắn vào môi trường: probe mỗi 30s, cảnh báo 3 lần fail liên tiếp; theo dõi tỷ lệ 5xx, p95 latency, DB connections/locks, worker heartbeat, số ACTIVE hold đã quá hạn, tuổi outbox chưa gửi/FAILED, booking EXCEPTION_RECONCILE. Các ngưỡng latency/error cần hiệu chỉnh theo baseline thực đo. Log duration đã có nhưng chưa có dashboard/alert delivery được nghiệm thu.
- Bố trí người nhận và xác minh một cảnh báo thử bằng kênh đã được cho phép. Chưa có nơi nhận cảnh báo nghĩa là tiêu chí monitoring chưa hoàn tất.

## Backup và restore

Production cần backup mã hóa, lưu ngoài host ứng dụng, kiểm soát quyền/retention và PITR/WAL phù hợp mục tiêu RPO <= 15 phút/RTO <= 60 phút. Lịch đề xuất: snapshot hằng ngày + WAL liên tục, giữ tối thiểu 30 ngày theo chính sách đã thống nhất. Chưa có provider/storage/schedule thực tế trong repo; đây là cấu hình cần triển khai, không phải backup đang hoạt động.

Repo có helper an toàn để thực hiện sau khi đã cấp quyền trên backup host: `scripts/backup/pg_dump_secure.sh` tạo custom-format dump mới, dùng `PGSERVICE`/`PGPASSFILE` thay vì password trên command line, đặt mode `0600` và từ chối ghi đè; `scripts/backup/restore_verify.sh` chỉ restore vào database cô lập được chọn qua `PGSERVICE`/`PGDATABASE`, không dùng `--clean`/`--create`, rồi kiểm tra các bảng giao dịch và oversell. Hai script là tooling có kiểm thử cú pháp, chưa phải bằng chứng provider đã bật lịch backup, offsite retention hay RPO/RTO.

Dùng service file/PGPASSFILE có quyền 0600 ngoài Git; không đặt mật khẩu vào command line. Ví dụ thao tác trên host backup được cấp quyền:

```sh
# PGSERVICE trỏ DB nguồn; thư mục backup bảo vệ và lưu trữ mã hóa được quản lý bên ngoài.
PGSERVICE=healing-source pg_dump --format=custom --file=/secure/backups/healing.dump
# Restore vào DB MỚI tại môi trường tách biệt, không dùng --clean/ghi đè DB đang chạy.
PGSERVICE=healing-restore createdb healing_restore_YYYYMMDD
PGSERVICE=healing-restore pg_restore --exit-on-error --no-owner --no-acl --dbname=healing_restore_YYYYMMDD /secure/backups/healing.dump
```

Sau restore: đối chiếu bookings/payments/refunds, snapshots chính sách/giá, inventory/holds, audit/outbox, byte ảnh và constraints; kiểm tra sequence, quyền và migrations. Không bật worker gửi mail/IPN/booking traffic trên bản restore trước khi xác định mục đích. Ghi thời điểm backup mới nhất, thời điểm phát hiện sự cố, bắt đầu/kết thúc restore và thời gian kiểm chứng để tính RPO/RTO thật.

`tests/production_smoke.py` tạo PostgreSQL/container/network riêng, tạo dữ liệu tổng hợp khác rỗng ở tám domain, dump rồi restore vào DB mới và so sánh toàn bộ JSON/byte ảnh. Script từ chối ghi đè DB đã có và chỉ dọn tài nguyên do nó tạo. Lần local: dump 0,30s; restore+đối chiếu 2,40s. Đây là kiểm tra cơ chế với dataset rất nhỏ, không suy ra RPO/RTO production hoặc khả năng chịu tải.

## Sự cố, rollback và rotation

1. 5xx/DB/worker lỗi: kiểm tra readiness, heartbeat, correlationId và DB capacity; bảo vệ dữ liệu trước khi restart. Payment mismatch/late callback phải giữ ledger/audit và xử lý đối soát, không đánh dấu paid/refunded thủ công để làm sạch dashboard.
2. Lỗi image, schema còn tương thích: đổi APP_IMAGE về digest đã được xác minh trước đó, chạy compose up, kiểm tra lại health và luồng chính. Không tự migrate ngược các bảng tài chính. Nếu migration không tương thích, dừng thay đổi dữ liệu, chuẩn bị sửa tiến hoặc restore tách biệt với phê duyệt.
3. Worker retry lỗi: xác minh SMTP/DB, giữ outbox và dedup keys, không xóa hàng đợi để che lỗi. Sau khôi phục kiểm tra một thông báo tổng hợp được gửi đúng một lần.
4. Rotation: tạo credential mới tại provider, cập nhật secret store/env riêng, restart đúng service, kiểm tra rồi thu hồi credential cũ. Đổi Django secret làm mất phiên/one-time links; phải có kế hoạch thông báo và kiểm chứng MFA. Không lưu secret cũ vào Git/log. Thay merchant key phải phối hợp callback đang chờ trước khi thu hồi.

## Release record còn phải hoàn tất

| Mục | Trạng thái bằng chứng |
|---|---|
| SHA/CI, image build/hash, deploy guards, runtime/restore tổng hợp | Tự động trong CI; run URL và SHA cụ thể tại issue #14 |
| Dependency remediation | Nâng Vite 8.4.1, Vitest 5.1.2, plugin React 6.3.1, Router 7.18.7, Zod 4.6.7, resolvers 7.0.10, jest-dom 8; audit local 0 advisory. CI chặn High/Critical |
| Public HTTPS/DNS, email delivery, VNPay thật | Chưa xác minh; #7 và deployment staging |
| Backup mã hóa/offsite/lịch, PITR, production restore RPO/RTO | Chưa xác minh; local drill không thay thế |
| Monitoring/alert sink/CWV/tải 1.000–2.000 CCU | Chưa thực đo/nghiệm thu |
| Production release | Chưa thực hiện |

Tham chiếu triển khai: [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [WhiteNoise](https://whitenoise.readthedocs.io/en/stable/django.html), [Vite migration](https://vite.dev/guide/migration), [Vitest migration](https://vitest.dev/guide/migration/), [React Router v7](https://reactrouter.com/7.18.7/upgrading/v6).
