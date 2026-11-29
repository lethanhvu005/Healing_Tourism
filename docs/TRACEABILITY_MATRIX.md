# Database-Driven Traceability Matrix

| Requirement | Backend evidence | Frontend evidence | QA evidence |
|---|---|---|---|
| Tours and destinations | Django models, migrations, serializers, filtered API | Query-backed listing/detail with loading/empty/error states | PostgreSQL row → API → rendered tour |
| Inventory and booking | Transactional service, holds, constraints, price snapshot | Server response drives availability and totals | Concurrent hold/overbooking test |
| Payments and refunds | Verified webhook, idempotency, transaction records | Status comes only from API | Sandbox callback and duplicate callback test |
| Roles and permissions | Authn, RBAC, object-level authorization | Route/action visibility follows server permissions | Allowed and denied requests |
| CMS and settings | Admin CRUD and audit log | Refetch/invalidation displays updated content | Admin update survives restart |
| Reporting | Aggregations over persisted transactions | Dashboard uses API aggregates | Reconcile totals with database fixtures |

Every new business feature must add a row or extend an existing row before handoff.
