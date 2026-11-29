---
name: admin-marketplace
description: Builds admin, staff and partner dashboards, CRUD, approval and settlement workflows.
---

# admin-marketplace

## Quy trình

1. Define permission and ownership matrix. Separate admin global actions, staff scoped tasks and partner-owned records. Use server-side checks on all CRUD and exports.
2. Build paginated tables, validated forms, detail views, statuses and confirmation dialogs for tour, departure, package, booking, payments, customer, partner, promotion, CMS, roles and audit.
3. Use draft/review/published state for products; verify partner and tour safety conditions before publication. Important changes require approval/audit; do not delete records needed for financial history.
4. Derive revenue from confirmed ledger/payment data; define gross, refund, commission and net. Settlement only from reconciled records; no invented KPIs.
5. Test role isolation, unauthorized exports, stale edits, capacity changes, refund approval and audit trail; provide operational instructions.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
