# Issue #7 — VNPay sandbox integration in progress

Selected provider: VNPay sandbox PAY v2.1.0. Official contract: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html.

Implemented: server-signed hosted checkout, deposit amount from the booking snapshot, stable payment attempt key, authenticated owned payment/booking detail, signed IPN validation, readonly browser return, atomic ledger/inventory transition, event replay protection, late/mismatched payments routed to reconciliation, cancellation from explicit snapshot tiers, bounded cumulative refund requests and a durable notification outbox.

The internal test simulator is explicitly separate (`INTERNAL_TEST`), disabled by default and always disabled in production settings. It cannot confirm a VNPay payment. Tests use synthetic secrets and do not contact a gateway or send real email. Refund approval stores APPROVED; it does not claim money has been returned. Missing structured cancellation tiers require manual review rather than invented refund percentages.

Local configuration: place `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET`, `VNPAY_RETURN_URL` in ignored root `.env` or backend process environment. Restart the API. These three keys are read from the file; environment overrides it. Docker Compose passes them to the backend. Do not paste secrets into issue comments or logs.

Register the public HTTPS endpoint `/api/v1/payments/vnpay/ipn/` with VNPay. A browser return URL can be local while testing, but server-to-server IPN needs a reachable registered URL. Browser return only redirects to `/payment/:bookingId`; the UI reads status from the API. Signed callbacks and checkout URLs should not be logged with query strings by the public proxy.

Still required before closing #7: actual merchant sandbox transaction/IPN evidence, provider refund/query adapter and reconciliation operations, refund approval execution/retry, and rescheduling requests. Notification dispatch/retry and worker heartbeat were implemented and tested in #8 (0432cd9); delivery is at least once with a stable Message-ID, not guaranteed exactly once. No live sandbox gateway result or production readiness is claimed by the local protocol tests.
