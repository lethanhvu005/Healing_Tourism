# Account lifecycle and privacy — issue #8

## Delivered behavior

Profile supports name, phone, birthday, emergency contact and opt-in marketing preference. Essential account/transaction notifications remain enabled. Avatar uploads accept bounded JPEG/PNG, decode and re-encode to JPEG without original metadata, and store bytes in PostgreSQL; only the signed-in owner can retrieve them. Export includes owned profile/avatar, bookings/snapshots/guests, reviews, support ticket summaries and refunds. Query parameters cannot select another user's export.

Forgot-password and email-verification requests return the same generic response for known/unknown/deleted users. Both have IP throttling and a silent per-account hourly cap. Signed tokens carry only an opaque action ID and purpose; expiry is enforced against PostgreSQL (30 minutes reset, 24 hours verification), and row locks ensure single use under concurrency. Password reset/change invalidates pending action tokens and all existing sessions through Django's session authentication hash; the current client is logged out and clears private query cache. Verification is explicit and not treated as a login.

Deletion requires the current password. Active bookings/holds, pending payments, reconciliation and unfinished refunds block it. A user row lock shared with new hold creation prevents deletion racing a new booking. Operational accounts require administrative review instead of customer self-deletion.

## Retention and anonymization

Successful self-deletion disables login, replaces email, clears password/MFA/email verification, clears profile phone/birthday/avatar/emergency contacts and consents, deletes favorites/avatar bytes, and removes free-text reviews/support subjects. Owned booking contacts, participant names/guardian names/medical notes and refund/history free text are anonymized. Pending notification recipients/payloads are erased and action links revoked. Financial IDs, amounts, price/policy snapshots, participant ages, consent flags, status transitions and minimal audit event IDs remain for accounting/reconciliation; the application does not automatically delete these records.

This implementation is not a claim of legal retention compliance. Before production the operator must set the applicable retention period, lawful access and archival/purge policy (#14). Historical backups and emails already delivered are outside this application deletion operation and require the backup/email retention policy. New audit events omit passwords, tokens, deletion reasons and guest medical content.

## Email delivery and operation

Run `python manage.py migrate` then `python manage.py deliver_notifications --loop --interval 30`, or start the Docker Compose `notification-worker`. `--check` verifies its persisted heartbeat. Each email has one DB outbox row and stable Message-ID; concurrent workers use `skip_locked`. Failures retry with bounded exponential delays up to five attempts; FAILED rows and sanitized exception type require operator attention. Already consumed/expired action links are suppressed.

SMTP is at-least-once: a crash after SMTP accepts an email but before the DB records SENT may redeliver the same Message-ID. Do not claim exactly-once transport. One-time account actions still prevent duplicate execution. Configure `PUBLIC_APP_URL`, `EMAIL_BACKEND`, SMTP host/port/credentials/TLS and sender via environment. Local default writes email to ignored `backend/logs/emails`; automated tests use in-memory delivery and never send real mail. Container file delivery is only a local development convenience, not production email delivery.

## Traceability / evidence

FR-25 / FR-26 / NFR-02 / NFR-08: `tests/test_account_lifecycle.py` covers generic recovery, wrong/expired/reused/purpose-mismatched tokens, concurrent consume, CSRF/throttling, session revocation, persisted profile/DB avatar, ownership, deletion allowed/blocked, sanitized audit and outbox retry/healthcheck. `frontend/e2e/account-lifecycle.spec.ts` registers a real DB user, edits/reloads profile/avatar, delivers verification/reset links via an isolated subprocess with in-memory email transport, consumes them through the UI, logs in with the new password and deletes the account. Mobile test uses 390px viewport.

Validation commands: `python -m pytest -q`, `npm run typecheck`, `npm run test`, `npm run build`, `npx playwright test --workers=1`, `python tests/qa_baseline_runner.py`. Commit SHA and final observed results are recorded in the closing issue comment and linked CI run, not fabricated in advance. Existing #7 provider/refund limitations remain separate.
