# Healing Tourism — trạng thái thực thi

Cập nhật 2026-12-03. Branch `feat/vertical-slice-catalog`; chưa merge/deploy production. Tài liệu này thay thế checkpoint thiết kế ngày 2026-11-29/30. Không suy ra phần trăm hoàn thành từ số file, model hoặc test.

## Bằng chứng đã xác minh

**E1:** commit `0b61b1e8ef139c92ef987497249241ff9bac1cbf`, [CI 46846483732](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/46846483732), cả ba job thành công, không skipped. `pytest`: 121; `npm run test`: 17; Playwright: 31 với dữ liệu + 1 DB trống; `python tests/qa_baseline_runner.py`: 10. Các lệnh exit 0. Typecheck, build, migration check thành công. E1 chưa có lint bắt buộc và schema generation vẫn báo lỗi; không dùng E1 để chứng nhận các gate mới của #13.

Thay đổi #13 bổ sung lint bắt buộc, schema typed/gate strict/đối chiếu API thật, TC-02 hết chỗ, TC-14 rollback/hủy thời tiết, baseline hash và RTM kiểm tra bằng máy. Bằng chứng của commit mới được ghi ở [issue #13](https://github.com/lethanhvu005/Healing_Tourism/issues/13) sau CI; không gán kết quả mới cho SHA E1.

**E2:** SHA `4298d1f9c1c2f6e6fa3c20332de288db912e926b`, [CI 47020471622](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/47020471622) cả ba job thành công: 127 pytest, 17 Vitest, 31+1 Playwright, 10 baseline, schema strict/lint/hash/RTM đều exit 0. #13 đạt 7/8 tiêu chí, còn scenario phụ thuộc #7/#12. Thay đổi tiếp theo của #14 thêm deployment guards, image Gunicorn/static, dependency remediation, log an toàn và restore drill tổng hợp; bằng chứng SHA mới ghi ở [issue #14](https://github.com/lethanhvu005/Healing_Tourism/issues/14), [runbook](ISSUE-14-DEPLOYMENT-RUNBOOK.md).

## Công việc theo issue

| Phạm vi | Trạng thái | Giới hạn / bước còn lại |
|---|---|---|
| #1–#6, #8, #9 | CLOSED; xem bằng chứng riêng từng issue và hồi quy E1 | Nền tảng, bảo mật home, tài khoản, inventory, pricing, checkout recovery, catalog |
| #10 CMS / khách hàng | CLOSED | Nội dung và ảnh DB, review/moderation, support, inbox/newsletter. Email kiểm thử dùng locmem; không chứng nhận email production |
| #7 Payment P1 | PARTIAL | Adapter VNPay/signature/IPN và mô phỏng nội bộ đã có; chưa có bằng chứng sandbox thật, query/refund provider hoặc đổi lịch tài chính |
| #11 Operations P1 | PARTIAL | Dashboard/orders/customers/audit/MFA đã có; đổi lịch và hoàn tiền provider còn phụ thuộc #7 |
| #13 Quality P1 | IN_PROGRESS | CI strict, schema, mapping và kiểm thử đang bổ sung; không đóng trước khi đủ 16 scenario |
| #12 Marketplace P2 | PARTIAL / chưa đưa vào UI | Có model/service/tests; URL partner và portal chưa mounted. TC-11 mới có mức service, chưa chứng nhận portal |
| #14 Production P1 | IN_PROGRESS | Có image/guards/restore tổng hợp và khắc phục dependency; chưa có offsite backup, load/CWV, alert delivery, HTTPS/SMTP live hoặc production release |
| #15 SRS tracker | OPEN | Theo dõi toàn bộ phụ thuộc trên |

## Gate theo giai đoạn

Phase 00–04 có tài liệu thiết kế, không phải bằng chứng sản phẩm hoàn chỉnh. Phase 05–06 đang tăng cường hợp đồng API/CI ở #13. Phase 07–09 còn triển khai/kiểm thử/bảo mật; Phase 10–12 chưa được nghiệm thu staging/production. Không có tuyên bố đủ 1.000 CCU/2.000 spike, WCAG AA toàn bộ hoặc ASVS L2 toàn bộ.

Nguồn truy vết: [42 FR / 8 NFR / 26 PAGE / 16 TC](TRACEABILITY_MATRIX.md), [gates](QUALITY_GATES.md), [SRS–ERD–runtime](DATABASE_TRACEABILITY.md). Các checkpoint trong `.agents/context/` chỉ là con trỏ; lịch sử cũ truy xuất bằng Git.

## Tiếp tục từ đây

Chạy các lệnh trong QUALITY_GATES, kiểm tra CI đúng SHA rồi cập nhật issue. Dữ liệu giả lập/test không được coi là giao dịch VNPay thật. Secret cấu hình qua môi trường, không ghi vào tài liệu/Git. Giữ RideWay ngoài phạm vi. Không có tác vụ deployment production được thực hiện trong đợt này.
