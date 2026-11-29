---
name: frontend-implementation
description: Implements responsive frontend routes, components, forms, state and API integration.
---

# frontend-implementation

## Quy trình

1. Reuse existing framework/routing, tokens and component library. Define server/client split and typed API contracts; avoid global state for local UI.
2. Implement independent URLs, semantic navigation, search params, back/forward, accessible forms and validation. Do not trust client validation for security.
3. Handle pending/empty/error/success/disabled states; prevent repeated submission visually but rely on server idempotency. Keep private data out of persistent client caches and URLs.
4. Optimize responsive images, code splitting and hydration; use only necessary client JS. Avoid excessive animation. Verify layout and keyboard on desktop/mobile.
5. Run component/E2E tests and build; report any fake data, unconnected actions or browser gaps.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
