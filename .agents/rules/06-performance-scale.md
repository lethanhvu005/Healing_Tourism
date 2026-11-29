---
trigger: always_on
description: Hiệu năng và khả năng chịu tải
---

# Hiệu năng và khả năng chịu tải

- Mục tiêu thiết kế: 1.000 người dùng hoạt động đồng thời, thử spike 2.000; chưa phải chứng nhận capacity. p95 đọc <=300ms, booking nội bộ <=800ms, 5xx/timeout <0,5% tải chuẩn, không oversell/duplicate financial effects. Đo riêng provider latency, ghi môi trường và workload.
- Đo CWV p75 mục tiêu LCP <=2,5s, INP <=200ms, CLS <=0,1. Lab không thay thế field data. Dùng CDN/public cache cho catalog, không cache chung PII/auth/booking/payment; invalidation/version rõ. TTL chống stale và stampede; inventory hiển thị chỉ tham khảo đến lúc transaction.
- Tránh N+1, unbounded list, SELECT *, blocking calls, oversized payload. Dùng EXPLAIN trên dữ liệu staging, indexes theo pattern, connection pool có giới hạn tính theo toàn bộ replicas, timeout và backpressure. Không tăng pool vô hạn.
- Stateless horizontal scale khi cần; queue cho side effects, retry exponential+jitter có giới hạn, dead-letter và reconciliation. Load shedding/rate limit công bằng, circuit breaker cho provider nếu phù hợp; tránh retry storm. Đo CPU, memory, DB locks/pool, cache hit, queue lag và saturation.
- Kiểm thử chỉ staging được cấp phép, dữ liệu giả, sandbox payment và email sink; không đánh tải production hoặc bên thứ ba mặc định. Không claim hosting free đáp ứng SLA; kiểm tra quota, chi phí, cold start, DB/egress/connection limits và ngân sách.
