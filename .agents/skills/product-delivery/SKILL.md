---
name: product-delivery
description: Turns product requests into vertical slices, acceptance criteria, backlog and delivery plans.
---

# product-delivery

## Quy trình

1. Identify actors, business goal, constraints, current behavior and desired outcome. Define scope and explicit exclusions. Read any existing requirements without assuming documents exist.
2. Describe happy path, preconditions, business invariants, alternate paths, permissions, UI states and measurable acceptance criteria (Given/When/Then).
3. Plan slices: foundations/catalog → search/details → transactional booking → sandbox payments → customer/admin operations → release verification. Marketplace follows validated core.
4. For each slice specify dependencies, affected routes/API/entities, migrations, tests, telemetry, rollback and priority. Deliver thin end-to-end functionality before broad scaffolding.
5. Maintain traceability between requirement, code, test and evidence. Mark blocked or demo features explicitly; report decisions and unresolved questions.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
