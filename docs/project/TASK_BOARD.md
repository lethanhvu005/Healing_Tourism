# Healing Tourism — task board hiện hành

Cập nhật 2026-12-03. Owner thực thi phiên này: Codex, theo yêu cầu tiếp tục issue P1 MVP của người dùng. Không có sub-agent hoặc lease tự động mới được tạo. Các task thiết kế cũ giữ trong lịch sử Git; trạng thái sản phẩm theo bảng này và [PROJECT_STATUS](PROJECT_STATUS.md).

| Task | Phase | Trạng thái | Issue / bằng chứng / phần thiếu |
|---|---|---|---|
| TASK-0001/0002, 0101, 0201, 0301, 0401, 0502, 0600 | 00–06 | Có tài liệu, không chứng nhận runtime | Xem RTM và mapping SRS–ERD; không gán DONE sản phẩm từ tài liệu |
| TASK-0501 / 0603 | 05–06 | IN_PROGRESS | #13 đang sửa schema/gate/CI/evidence; #14 còn production |
| TASK-0601 / 0602 | 06 | VERIFIED_SCOPE | Backend/React/PostgreSQL chạy trong CI E1, phạm vi lệnh ở PROJECT_STATUS |
| TASK-0701 | 07 | VERIFIED_SCOPE | #9 closed; catalog/home/API DB/browser; live SEO chưa nghiệm thu |
| TASK-0702 | 07 | VERIFIED_SCOPE | #2/#4 closed; account/RBAC/MFA/privacy; không khẳng định RBAC động đa vai trò |
| TASK-0703 | 07 | VERIFIED_SCOPE | #5/#6/#8 closed; inventory/quote/holds/eligibility/checkout recovery |
| TASK-0704 | 07 | IN_PROGRESS | #7: còn VNPay sandbox thật, query/refund và đổi lịch tài chính |
| TASK-0705 | 07 | IN_PROGRESS | #11: dashboard/orders/customer/audit có; reschedule/provider refund còn thiếu |
| TASK-0706 | 07 | VERIFIED_SCOPE | #10 closed; CMS/reviews/support/inbox/newsletter; email production chưa chứng nhận |
| TASK-0707 | 07 | IN_PROGRESS | #12 P2; model/service có, portal/URL chưa mounted |
| TASK-0801 | 08 | IN_PROGRESS | #13; TC-05/10/11/14 còn giới hạn, không 16/16 PASS |
| TASK-0901 | 09 | IN_PROGRESS | Runtime XSS/RBAC/CSRF có tests; chưa ASVS toàn bộ, dependency advisory còn mở |
| TASK-1001 | 10 | BACKLOG nghiệm thu | #14: CWV/staging load chưa đo |
| TASK-1101 | 11 | BACKLOG nghiệm thu | #14: monitoring/restore drill/production chưa chứng minh |
| TASK-1201 | 12 | BACKLOG | #15 tổng hợp, phụ thuộc #7/#11/#12/#13/#14 |

**E1:** SHA `0b61b1e8ef139c92ef987497249241ff9bac1cbf`, [CI](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/46846483732), exit 0: 121 pytest, 17 Vitest, 31+1 Playwright, 10 baseline; không job skipped. Không dùng E1 cho các gate mới chưa có tại SHA này. [RTM](TRACEABILITY_MATRIX.md) ghi chính xác code/API/UI/test/phase và giới hạn từng yêu cầu.

Bước tiếp theo: hoàn tất CI của thay đổi #13, ghi SHA mới vào issue; tiếp tục #7/#11 khi có điều kiện sandbox, giữ #12 theo ưu tiên P2. Không tự merge/deploy production.