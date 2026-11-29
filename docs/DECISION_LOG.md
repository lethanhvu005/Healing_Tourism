# Decision Log

## 2026-11-29 — Database-driven development is mandatory

- PostgreSQL is the authoritative store for all internal business data.
- The approved boundary is React → Django REST API → service layer → Django ORM → PostgreSQL.
- Frontend code must not calculate authoritative prices, availability, permissions, payment state, or reporting metrics.
- Seed data is development-only, repeatable, clearly labelled, and never auto-run in production.
- No feature is considered complete until its database-to-API-to-UI path and empty/error states are verified.
