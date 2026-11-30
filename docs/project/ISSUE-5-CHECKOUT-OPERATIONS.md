# Checkout and automatic hold expiry — issue #5

The checkout reads departure/package options from PostgreSQL through the catalog API. Customers supply names, ages, guardian consent and contact details. It requires a successful server quote and policy acceptance. A changed quote amount returns `409 PRICE_CHANGED`, preserves the form and requires a new quote.

Each submission attempt has one UUID idempotency key. On a timeout/network/server error the form is frozen and retry sends the same payload and key. A definite validation rejection unlocks the form and clears the old quote. The server fingerprints every guest/contact/consent/expected-price field and serializes concurrent attempts with a PostgreSQL transaction advisory lock plus the existing uniqueness constraint. No private form data is stored in localStorage.

Booking detail at `/my-bookings/:id` reads owned booking status, guest list, history, immutable price/policy snapshots and expiry from the API. Refreshing authentication in the background does not reset checkout input. The countdown does not itself change booking status.

## Runtime

Apply `python manage.py migrate` before starting the API/worker. Docker Compose includes `hold-expiry`, started with `python manage.py expire_holds --loop --interval 30`, restart policy and heartbeat healthcheck. Outside Docker run the same command under a process supervisor. For a one-off drain use `python manage.py expire_holds`; for monitoring use `python manage.py expire_holds --check --max-age 90` (nonzero exit for stale, missing or failed heartbeat).

Each batch processes up to 100 expired holds, locking departure then hold then booking. State and counters change atomically once. Interrupted batches resume from persisted ACTIVE holds on restart. The `maintenance_heartbeats` table and read-only Django Admin view expose last start/finish, released count and sanitized failure type. Logs contain no guest payload. Inventory inconsistency fails visibly and requires operator reconciliation; it is not silently repaired. Expiry lag is normally at most one interval plus processing time; monitor the heartbeat and backlog in larger deployments.

The shared inventory conversion function rejects expired holds and is idempotent. It is an internal boundary for a future authoritative payment transaction, not proof of payment. The UI explicitly says online payment is unavailable until issue #7 implements that module. No provider, refund or production deployment is claimed here.

Past/today departures and explicit cutoff timestamps are blocked in quote/hold and omitted from next-departure recommendations. Demo reseeding preserves existing departure capacity counters.

## Contract and validation

`POST /api/v1/bookings/holds/` requires `termsAccepted: true`; checkout also sends `expectedAmountVnd` from the quote. Anonymous quote still validates real age/guardian/departure conditions. Configure `CSRF_TRUSTED_ORIGINS` with the exact SPA origin when a proxy changes Host; the default is an empty allowlist. CI uses only its local preview origin.

PostgreSQL tests cover last-seat race, simultaneous same-key retries, full contact fingerprint, cutoff/eligibility, price change, policy snapshot, ownership, expiry worker as a separate process with restart and heartbeat health, expiry racing conversion, and reseed counter preservation. Browser regression tests use a separate seeded database: abort the response only after the real server has committed a hold, then retry and verify one DB booking; mobile quote errors and input edits block stale submission. Existing catalog/home/security suites remain part of CI.

Local validation uses development/test PostgreSQL, not production. Production worker supervision, payment integration and operational alert delivery remain separate release work.
