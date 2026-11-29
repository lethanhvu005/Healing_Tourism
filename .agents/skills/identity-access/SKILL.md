---
name: identity-access
description: Implements authentication, authorization, RBAC, tenant isolation and account recovery.
---

# identity-access

## Quy trình

1. Map guest/customer/staff/partner/admin/super-admin permissions to operations and object ownership. Deny by default and separate admin privileged operations.
2. Use established auth library/provider, verified email if required, secure sessions and server-side authorization. MFA for privileged access; reset tokens single-use and expiring; generic recovery responses.
3. Enforce authorization on page, API and data access; protect cookie sessions against CSRF, restrict CORS. Rate limit login/reset; revoke sessions after sensitive changes as appropriate.
4. Build profile, login/register/reset, logout and session management. Do not expose password/token, PII or auth errors in logs.
5. Test role matrix, direct API access, cross-tenant IDs, expired sessions, revoked users and privilege escalation attempts using controlled fixtures.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
