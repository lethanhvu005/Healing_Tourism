---
name: booking-inventory
description: Implements atomic tour booking, capacity, holds, expiry, pricing and cancellation workflows.
---

# booking-inventory

## Quy trình

1. Define capacity pool per departure/package, confirmed count, active holds, min/max party size, eligibility and booking cutoff. Define order, payment and refund states separately.
2. Quote price and snapshot rules at server. In one DB transaction validate eligibility/cutoff, acquire capacity via lock or atomic conditional update, create hold+order with expiry and idempotency key. Keep transaction short; no provider network call inside it.
3. Convert valid hold to confirmed after authoritative payment or approved offline confirmation. Expiry/cancellation releases capacity once. Serialize competing transitions and use stable locking order; late payment goes to reconciliation, not forced confirmation.
4. Add durable notification only after commit; preserve audit events. Show real totals, sold-out/expired state, and safe retry UX. Support cancellation policy snapshots and partial refund via separate workflow.
5. Test last-seat race with simultaneous requests, shared inventory, expiry vs webhook, duplicate submit, price change, capacity reduction, cancellation and restart. Assert confirmed + active holds never exceeds capacity and state remains consistent.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
