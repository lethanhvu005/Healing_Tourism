---
name: tour-catalog
description: Builds tour catalog, destinations, activities, departure listings, search and filters.
---

# tour-catalog

## Quy trình

1. Define public catalog fields, published status, partner ownership, localized slugs, images and taxonomy. Tour is separate from departure, package and booking.
2. Implement server-side filters for destination, activity, date, price, duration, eligibility and availability; whitelist sort keys, stable secondary sort and bounded pagination.
3. Show only published and verified eligible products; derive starting price from valid offers; handle no matching departures. Review counts and popularity must use actual data.
4. Use indexes and EXPLAIN for common filters; cache public content with invalidation after publish/price updates. Never guarantee availability until booking transaction.
5. Test combined filters, invalid query values, slug changes, unpublished tours, time zones, stale cache and empty state.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
