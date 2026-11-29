---
name: payment-reconciliation
description: Implements payment provider sandbox integration, webhook validation, refunds and reconciliation.
---

# payment-reconciliation

## Quy trình

1. Read current provider official API docs for selected integration; use sandbox and test credentials only. Map internal order ID, provider ID, amount, currency, expiry and payment status.
2. Create payment server-side with idempotency if supported. Use hosted checkout/QR provider flow; never store card secrets. Browser return is pending until server verification.
3. Verify webhook authenticity per provider, event ID, amount/currency/merchant/order and transition. Persist deduplication and event processing atomically; handle retries and event ordering. Do not log raw secrets or PII.
4. Implement refund approval, remaining refundable balance check, unique request, provider status and audit. Treat paid-after-expiry, mismatch, timeout and failed refunds as exception queues with authorized review.
5. Reconcile provider records with ledger/order using controlled jobs, alert discrepancies; test replay, invalid signature, mismatched amount, late/duplicate event, partial refund, provider outage. Production enablement needs approval and legal/merchant setup.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
