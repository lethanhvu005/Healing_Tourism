# Healing Tourism — Project Context

Healing Tourism is a real database-driven tourism platform. PostgreSQL is the single source of truth for business data; React/TypeScript/Vite consumes Django REST Framework APIs and never connects directly to the database.

## Approved stack

- Backend: Django, Django REST Framework, Django ORM
- Frontend: React, TypeScript, Vite
- Database: PostgreSQL

## Mandatory data flow

`React → DRF API → validation/authz → service layer → Django ORM → PostgreSQL`

Production UI must not use hardcoded business data, fake API responses, or mock fallbacks. Development demo data may only be created by an explicit, repeatable Django management command.

## Delivery model

Work is delivered as vertical slices: models and migrations, API, frontend integration, PostgreSQL integration test, independent QA, quality gate, and handoff. Payment, booking, inventory, and reporting claims require evidence from a real database-backed test.
