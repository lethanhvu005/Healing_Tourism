---
trigger: always_on
description: Quality gate và kiểm thử
---

# Quality gate và kiểm thử

- Mỗi thay đổi có acceptance criteria và test phù hợp: unit, integration với PostgreSQL thực tế (không dùng SQLite cho locking/concurrency), contract, E2E (Playwright), responsive/accessibility, regression. Test authz negative và tenant isolation; kiểm concurrency, hold expiry, duplicate/late webhook, refunds, price snapshots và Database-Driven Verification (Admin tạo/sửa → PostgreSQL → Django API → ReactJS hiển thị → Restart vẫn tồn tại → Empty/Error State → Production chặn Demo).
- Dùng test runner/commands của repo; không chỉnh test để che bug, không skip test vô lý, không suppress type/lint errors. Không tạo report giả. Test dữ liệu tổng hợp, tách môi trường và không dùng credentials thật.
- CI gate: install từ lockfile, lint, typecheck, unit/integration, build, migration dry-run trên DB staging, E2E critical, secret/dependency scan. Performance/security gates theo rủi ro. Ghi chính xác lệnh, exit code và test chưa chạy.
- Production release cần approval, backup/restore đã thử, migration compatible, smoke test, monitoring, rollback plan. Không đánh dấu release-ready nếu có blocker P0/P1, giao dịch không đối soát được hoặc chưa kiểm chứng môi trường production.
