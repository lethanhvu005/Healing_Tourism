---
name: test-strategy
description: Creates and runs unit, integration, E2E, regression and concurrency test plans.
---

# test-strategy

## Quy trình

1. Identify critical journeys and invariants; map acceptance criteria to test cases with fixtures, actions and expected outcomes. Use repo test framework.
2. Unit-test domain rules and pricing; integration-test DB transactions, authorization, inventory and webhook processing; E2E test public search → booking → sandbox payment → confirmation → admin/customer management.
3. Include negative and boundary cases: empty filters, sold-out, expired hold, simultaneous last seat, duplicate/late webhook, refund limit, tenant isolation, time zone, invalid input, network error and accessibility.
4. Isolate tests, deterministic clocks/IDs where feasible, synthetic data only; mock providers at boundaries, not core business logic. Do not weaken assertions to pass.
5. Run lint/typecheck/build/tests and report exact commands, exit codes, failures and skipped items; add regression tests for each confirmed bug.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
