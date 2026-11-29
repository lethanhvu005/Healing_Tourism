# Quality Gates

Before a feature can be handed off, verify all applicable gates:

1. PostgreSQL migration applies cleanly and constraints/indexes are present.
2. API reads and writes through Django ORM; no hardcoded business response exists.
3. Authentication, RBAC, object-level authorization, and input validation are tested.
4. Transactional workflows use ACID-safe service logic; inventory cannot overbook.
5. React handles loading, empty, API error, timeout, offline, and expired-session states without mock fallback.
6. Admin changes are visible through the API after cache invalidation or refetch.
7. Audit logging covers sensitive writes; financial records are not casually deleted.
8. End-to-end evidence covers create, persist, API read, UI render, update, permission denial, restart persistence, empty state, and API failure.
9. Production secrets and demo seed commands are kept separate.

The reviewer must record the command, environment, and observed result. A UI that only works with mock data fails the gate.
