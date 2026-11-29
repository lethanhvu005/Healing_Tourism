---
name: performance-optimization
description: Profiles frontend, backend, database and caching to improve measurable performance.
---

# performance-optimization

## Quy trình

1. Capture baseline: route/API p50/p95/p99, payload, CWV lab/field, query plans, CPU/memory, pool usage and cache hit. Use realistic authorized staging conditions.
2. Find bottleneck before optimizing. Frontend: optimize hero image, JS, render waterfall and layout shifts. Backend: bound queries, remove N+1, optimize serialization and expensive operations.
3. DB: review EXPLAIN, indexes, lock wait and pool sizing. Cache only appropriate public data; validate invalidation, tenant separation and freshness. No cache as financial source of truth.
4. Evaluate queue/backpressure and stateless scaling with measured need; limit retries and cost. Compare before/after using same workload and environment.
5. Record metrics, regressions and tradeoffs. Re-run correctness and concurrency tests after changes; no unsupported performance claim.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
