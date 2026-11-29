---
name: repository-audit
description: Audits existing repositories before development, refactoring, migration or fixing bugs.
---

# repository-audit

## Quy trình

1. Inspect git status (read-only), root manifests/lockfiles, directory tree, README, env.example, CI, migrations, routes, tests. Never print actual secrets. Record stack versions and available commands.
2. Trace frontend → API → service → DB for catalog, auth, booking, payment. Separate working, mock, missing and unverified functionality; locate duplicated logic, security boundaries and technical debt.
3. Map existing routes and roles; identify missing pages and states. Assess dependencies, migrations, build/test baseline, deployment limits. Run non-destructive baseline checks if available.
4. Produce inventory with file paths, severity P0–P3, evidence, proposed fix, dependencies and risk. Prioritize auth/payment/inventory/data integrity. Do not rewrite working modules just for style.
5. Output a phased plan, assumptions, baseline failures, and verification commands. Stop before destructive changes or scope expansion.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
