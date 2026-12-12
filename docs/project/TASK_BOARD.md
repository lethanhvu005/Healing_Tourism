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
| TASK-0704 | 07 | IN_PROGRESS | #7: querydr reconciliation + confirmation QR payload đã có; còn VNPay sandbox/refund settlement và đổi lịch có chênh lệch giá |
| TASK-0705 | 07 | IN_PROGRESS | #11: dashboard/orders/customer/audit có; reschedule/provider refund còn thiếu |
| TASK-0706 | 07 | VERIFIED_SCOPE | #10 closed; CMS/reviews/support/inbox/newsletter; email production chưa chứng nhận |
| TASK-0707 | 07 | IN_PROGRESS | #12 P2; model/service có, portal/URL chưa mounted |
| TASK-0801 | 08 | IN_PROGRESS | #13; TC-05/10/11/14 còn giới hạn, không 16/16 PASS |
| TASK-0901 | 09 | IN_PROGRESS | Runtime XSS/RBAC/CSRF có tests; metrics/alert command và backup/restore helpers đã có, chưa ASVS/monitoring provider toàn bộ |
| TASK-1001 | 10 | BACKLOG nghiệm thu | #14: CWV/staging load chưa đo |
| TASK-1101 | 11 | IN_PROGRESS | #14: image/guards/restore tổng hợp có kiểm tra; offsite backup, alert delivery và production chưa nghiệm thu |
| TASK-1201 | 12 | BACKLOG | #15 tổng hợp, phụ thuộc #7/#11/#12/#13/#14 |

**E1:** SHA `0b61b1e8ef139c92ef987497249241ff9bac1cbf`, [CI](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/46846483732), exit 0: 121 pytest, 17 Vitest, 31+1 Playwright, 10 baseline; không job skipped. Không dùng E1 cho các gate mới chưa có tại SHA này. [RTM](TRACEABILITY_MATRIX.md) ghi chính xác code/API/UI/test/phase và giới hạn từng yêu cầu.

E2 của #13 tại SHA `4298d1f9c1c2f6e6fa3c20332de288db912e926b`, [CI 47020471622](https://github.com/lethanhvu005/Healing_Tourism/actions/runs/47020471622): 127 backend, 17 frontend, 31+1 browser, 10 baseline, schema strict/lint/hash/RTM, exit 0. #13 giữ mở ở 7/8 tiêu chí do scenario provider/partner.

**Đợt nâng cấp 2026-12-04 (trên nền `feat/vertical-slice-catalog` @ `89576ad`, chưa commit/push/deploy):** Triển khai đồng bộ bởi 4 AI Agent (`architect-leader`, `backend-engineer`, `frontend-ui-ux-engineer`, `qa-security-devops`) gồm: Header 3 vùng mới + User Profile Dropdown + Tìm kiếm toàn hệ thống `/search` (4 nhóm, tiếng Việt có/không dấu), trang `/tours` 2 cột sticky sidebar & mobile filter drawer từ `/api/v1/tours/filter-options/`, Cộng đồng Trải nghiệm (`/experiences`, `/my-posts`, `/saved-posts`, đăng bài & bình luận kèm ảnh, kiểm duyệt trong `/management`), và Module Hướng dẫn viên (`/guides` Editorial Hero, `/guides/:slug`, `/guides/me` tự đăng ảnh & hồ sơ, phân công `Tour → TourDeparture → DepartureGuide → GuideProfile`, mục Người dẫn đoàn trên `/tours/:slug`). Kết quả kiểm định local trên PostgreSQL 16 (chưa thay thế CI/staging): `214/214 pytest` (gồm `check --deploy --fail-level WARNING`), `22/22 Vitest`, `eslint --max-warnings 0`, `tsc --noEmit`, `vite build`, `10/10 qa_baseline_runner`, `42/42 Playwright E2E` đều exit 0 (0 P0, 0 P1). Các giới hạn cũ của `#7` (VNPay sandbox thật/refund provider), `#13` (16/16 kịch bản tải/provider), `#14` (staging live Render + Neon, load test 1.000/2.000 CCU, backup/restore thực) và `#15` vẫn giữ nguyên trạng thái OPEN cho đến khi có bằng chứng môi trường thực tế.

Bước tiếp theo: xác nhận chính sách duyệt bài cộng đồng (`ADR-010`: duyệt trước `PENDING` hay duyệt sau), phê duyệt commit/push nhánh `feat/vertical-slice-catalog`, sau đó triển khai và kiểm chứng staging Render + Neon theo [ISSUE-14-STAGING-RENDER.md](ISSUE-14-STAGING-RENDER.md) và [runbook](ISSUE-14-DEPLOYMENT-RUNBOOK.md). Không tự merge/deploy production.
