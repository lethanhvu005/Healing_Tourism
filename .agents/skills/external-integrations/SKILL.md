---
name: external-integrations
description: Integrates external maps, email, weather, payment or partner APIs with resilient adapters.
---

# external-integrations

## Quy trình

1. Verify official docs, API rights, costs, quotas, privacy and sandbox. Use adapter/interface, typed schema and environment-specific credentials. Never assume access or fabricate API responses.
2. Configure timeout, bounded retries with jitter only for safe/idempotent requests, circuit breaker if needed and fallback. Protect secrets and validate remote responses; use allowlisted endpoints.
3. Keep provider-specific objects out of core domain where practical; store necessary identifiers, normalized state and reconciliation metadata.
4. Test success, invalid response, timeout, rate limit, outage, retry and schema changes using mocks/sandbox. Do not send real notifications or payments during tests.
5. Document configuration, expected costs, limitations, monitoring and disable/rollback mechanism. Production activation requires owner approval.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
