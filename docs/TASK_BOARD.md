# Task Board

This board tracks the database-driven transition. Items are intentionally not marked complete without PostgreSQL-backed evidence.

## In progress

- Audit existing Django models, migrations, serializers, services, and endpoints against the approved ERD/data dictionary.
- Inventory frontend business-data sources and remove production mock or hardcoded fallbacks.
- Define the first vertical slice: destinations/tours → API → React listing/detail → PostgreSQL integration test.

## Required slices

- [ ] Users, roles, permissions, authentication, and audit log
- [ ] Destinations, activities, tours, images, itineraries, packages, and departures
- [ ] Inventory and atomic holds
- [ ] Bookings, guests, price snapshots, cancellation, and refunds
- [ ] Payments and verified webhook transactions
- [ ] Reviews, favourites, coupons, notifications, and content/CMS
- [ ] Partners and settlements
- [ ] Reporting from real transactions

## Rule

Each slice must include migrations, API validation/authz, service-layer transaction handling, frontend loading/empty/error states, and an independent database-backed QA check.
