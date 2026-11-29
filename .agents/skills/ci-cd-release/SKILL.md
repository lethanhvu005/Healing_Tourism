---
name: ci-cd-release
description: Designs CI/CD pipelines, staging verification, deployment readiness and safe rollback.
---

# ci-cd-release

## Quy trình

1. Inspect hosting, CI, package manager, lockfile and secrets configuration. Separate dev/staging/prod; ensure least-privilege credentials and protected production approvals.
2. Pipeline: reproducible install, lint, typecheck, tests, build, dependency/secret scans, migration validation and artifact versioning. Avoid exposing secrets to untrusted pull requests.
3. Stage deployment, smoke critical routes, verify auth/booking/payment sandbox, health and alerts. Review cost, quotas, DB pool, cold starts and backup support.
4. Plan compatible migrations, rollout, health checks, rollback and data recovery; require human approval for production writes/deployment. Avoid irreversible rollback of financial data.
5. Deliver runbook with exact commands appropriate to repo, release checklist, evidence and open blockers. Do not claim production readiness without required verification.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
