---
name: security-review
description: Performs defensive application security review and authorized local/staging security verification.
---

# security-review

## Quy trình

1. Define authorized scope and threat model. Inspect trust boundaries, auth, tenant access, data handling, uploads, provider webhooks, dependencies and environment configuration.
2. Verify server-side ownership, deny-by-default permissions, validation, safe queries, output escaping, security headers, session protection, rate limits and safe storage. Review secret exposure without printing secret values.
3. Use negative tests with synthetic accounts and fixtures in authorized environment only. Review dependency/secret scan results and validate findings; no third-party probing or production attack simulations.
4. Prioritize by impact and likelihood; fix root causes, add regression tests, document affected modules. Escalate suspected leaked credentials to authorized operator for rotation.
5. Produce ASVS-oriented verification checklist with pass/fail/not-tested evidence; do not claim compliance from a checklist alone. Block release for unresolved critical/high findings unless explicitly reviewed and accepted by authorized owner.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
