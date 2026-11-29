---
name: backend-api
description: Implements typed backend APIs, business logic, validation, errors and integration tests.
---

# backend-api

## Quy trình

1. Define endpoint contract, method, authentication, authorization, request/response schemas, bounded pagination, status codes and error format.
2. Validate at server boundary; whitelist mutable fields; scope every object query to actor/tenant. Put transaction/business logic in service layer.
3. Implement explicit timeout, safe retries, idempotency for mutations, correlation ID and sanitized logs. Document API and consistent error mapping.
4. Test valid, invalid, unauthenticated, forbidden, cross-tenant, missing, duplicate and concurrency cases. Check database constraints and query costs.
5. Run tests/build, update contract docs, and report limitations. Never expose raw exceptions or secrets.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
