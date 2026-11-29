---
name: system-architecture
description: Designs modular full-stack architecture, scaling, data boundaries and technical decisions.
---

# system-architecture

## Quy trình

1. Collect stack constraints, provider limits, workloads, data sensitivity and consistency requirements; identify existing patterns.
2. Define modules, dependencies, interfaces and ownership of writes. Prefer modular monolith with stateless replicas and PostgreSQL or existing transactional DB. Separate transactional state from cache and side effects.
3. Model booking/payment sequence including timeout, retries, lock boundaries and provider outage. Avoid distributed transactions; use outbox and reconciliation when appropriate.
4. Estimate capacity from arrival rate, think time, query cost, payload size, concurrency and pool budgets. Compare deployment options and cost limits; make no untested capacity claims.
5. Record ADR: options, trade-offs, decision, risks, migration path, observability and rollback. No stack replacement without approval.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
