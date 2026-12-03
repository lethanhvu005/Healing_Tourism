# Quality gates và giới hạn nghiệm thu

Cập nhật 2026-12-03. Trạng thái và bằng chứng đã xác minh: [PROJECT_STATUS](PROJECT_STATUS.md). Mapping từng yêu cầu, test function thật và phần thiếu: [TRACEABILITY_MATRIX](TRACEABILITY_MATRIX.md). Không dùng đường dẫn test chưa tồn tại làm chứng cứ.

## Các gate bắt buộc trong CI

| Gate | Lệnh (thư mục) | Điều kiện |
|---|---|---|
| Prototype | `python tests/verify_prototypes.py` (root) | SHA-256 của 11 file trùng baseline cố định `671c573623c81b5d595875505f86a1db4e7b5f75`; chỉ chuẩn hóa CRLF/LF cho HTML/CSS |
| Traceability | `python tests/verify_traceability.py` (root) | Đủ 42 FR/8 NFR/26 PAGE/16 TC; code/test tồn tại, function đúng, Markdown khớp JSON. Không tự chứng nhận nghiệp vụ chỉ bằng tên test |
| Baseline | `python tests/qa_baseline_runner.py` (root) | 10 kiểm tra tĩnh/hygiene; không thay thế kiểm tra runtime/security review |
| Migration | `python manage.py makemigrations --check --dry-run` và `python manage.py migrate` (backend) | Không lệch schema/model; migrate được PostgreSQL |
| API schema | `python manage.py spectacular --file ../docs/api/openapi.yaml --validate --fail-on-warn` (backend) | Không warning/error; `git diff --exit-code -- ../docs/api/openapi.yaml` không lệch file đã commit |
| Backend | `pytest` (backend, venv, test settings/PostgreSQL) | Tất cả assertion đạt, gồm concurrency thật, schema đối chiếu route/payload thực; test âm chứng minh endpoint thiếu annotation làm strict gate thất bại |
| Frontend | `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build` (frontend) | Lint không optional; zero warning. Unit có mock được tách khỏi browser/DB |
| Browser | `npx playwright test --config=playwright.empty.config.ts --workers=1 --reporter=list`, rồi seed DB và `npx playwright test --workers=1 --reporter=list,html` (frontend) | Django + PostgreSQL thật và CSP; kiểm tra DB trống, XSS/navigation/modal/booking/recovery/customer/operations. Test cố ý inject/abort response được ghi rõ trong test |
| Evidence | CI upload artifact `browser-evidence-${SHA}` kể cả failure | Log Django/Vite, traces/reports; lưu 7 ngày. Run URL và job result lưu ở issue để đối chiếu khi artifact hết hạn |

Local dùng `backend/.venv/Scripts/python.exe`; CI dùng Python đã setup. Không chạy hai pytest đồng thời trên cùng test DB. Browser dùng DB riêng, không seed/xóa dữ liệu khách hàng thật.

## Điều kiện ghi PASS / DONE

Ghi đủ SHA, lệnh, exit code, run URL, assertions/phạm vi và giới hạn. Job skipped không phải PASS. CI xanh không tự động chứng nhận sandbox provider, production hoặc toàn bộ SRS. Baseline E1 khóa ở SHA trong PROJECT_STATUS; thay đổi mới phải có CI mới.

16 scenario được ghi riêng trong RTM. TC-10 chưa có hoàn tiền nhiều lần qua provider; TC-11 chưa có portal partner mounted; TC-14 có workflow hủy/ledger/outbox nhưng chưa thực chuyển tiền hoàn qua provider. TC-05 mới có boundary mô phỏng, chưa giao dịch VNPay thật. Vì vậy #13 vẫn mở đến khi các phụ thuộc #7/#12 hoàn thành và có bằng chứng tương ứng. TC-13 có browser abort response sau khi server đã commit, giữ form và retry idempotency, không chỉ test replay cùng key.

## Các gate chưa nghiệm thu production

PG-07/08 còn các phần scenario trên; PG-09 chưa có ASVS L2 toàn ứng dụng hoặc kết luận hết lỗi High/Critical. PG-10 cần đo CWV và tải staging được cấp phép. PG-11 cần backup/restore drill, monitoring/alert delivery và rollback; PG-12 cần nghiệm thu toàn bộ SRS. Không dùng độ dài tài liệu hoặc số bảng làm bằng chứng hoàn thành.

Audit tại #13 từng phát hiện 9 advisory frontend. Đợt #14 nâng dependency có kiểm thử tương thích, audit local hiện 0 advisory; CI bắt buộc `npm audit --audit-level=high`. Không suy ra toàn hệ thống hết rủi ro chỉ từ dependency audit. CI bổ sung build image triển khai và `python tests/production_smoke.py --image IMAGE` trong container/PostgreSQL tách biệt; kiểm tra HTTPS proxy, static, secret guards, DB failure và restore dữ liệu tổng hợp. [Runbook và giới hạn nghiệm thu](ISSUE-14-DEPLOYMENT-RUNBOOK.md). Local drill không chứng nhận production RPO/RTO hoặc tải.

Tài liệu cấu hình chính thức: [drf-spectacular customization](https://drf-spectacular.readthedocs.io/en/latest/customization.html), [ESLint flat configuration](https://eslint.org/docs/latest/use/configure/configuration-files).
