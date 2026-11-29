---
name: code-review
description: Reviews code changes for correctness, security, performance, maintainability and release blockers.
---

# code-review

## Quy trình

1. Inspect diff, requirements, tests and affected modules; prioritize regressions, authorization, transaction integrity and user-visible bugs.
2. Trace changed paths and side effects. Verify error paths, data validation, role/tenant checks, concurrency, idempotency, migration and resource bounds.
3. Check reuse, readability, dependency changes, UI accessibility and performance. Distinguish substantive defects from stylistic preferences.
4. Run relevant tests and review actual outputs. Do not report unverified suspicion as confirmed issue; cite file/line and reproduction evidence where possible.
5. Return findings by severity with impact and fix direction, test status, residual risks and approval blockers. Avoid unrelated rewrite.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
