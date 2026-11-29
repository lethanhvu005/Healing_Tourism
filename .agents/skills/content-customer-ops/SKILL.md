---
name: content-customer-ops
description: Builds CMS, reviews, notifications, favorites, customer support and profile operations.
---

# content-customer-ops

## Quy trình

1. Map public/personal data, permissions, content lifecycle, moderation and user-visible states. Use sanitized rich text and validated uploads.
2. CMS: drafts, preview, publish and rollback/version history where appropriate; localized slug and metadata. Reviews: verified completed order, rating validation, report/moderation and partner response.
3. Favorites unique per customer/tour. Notifications use durable event delivery with deduplication and retry; separate transactional and marketing consent. Support tickets have ownership, status, thread and restricted attachments.
4. Avoid public exposure of participant details; record moderator actions. Rate-limit spam and support submissions; clearly display review origin.
5. Test draft leakage, XSS prevention, ownership, duplicate favorites, notification retries, review eligibility and support visibility.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
