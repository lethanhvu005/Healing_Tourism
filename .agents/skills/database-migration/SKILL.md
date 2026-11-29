---
name: database-migration
description: Designs database schemas, transactional constraints, indexes and safe migration plans.
---

# database-migration

## Quy trình

1. Inspect existing schema, migration history and DB engine. Determine compatibility, table sizes, locking and data ownership. Use synthetic staging data.
2. Model keys, foreign keys, unique/check constraints, immutable financial snapshots, UTC timestamps and decimal/integer money. Identify tenant filters and indexes.
3. Design expand → backfill in bounded batches → validate → switch reads/writes → contract after approval. Avoid irreversible changes by default; estimate lock duration.
4. For booking use DB transaction with consistent locking or atomic conditional update; test isolation and races. Use connection pooling limits and query plans.
5. Run migration against disposable/staging DB; test rollback or forward fix and restore. Document migration order, backup and evidence; production execution requires approval.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
