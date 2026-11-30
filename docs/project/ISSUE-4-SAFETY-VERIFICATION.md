# Safety publication and sale verification — issue #4

Destination coordinates and verification start unknown, safety/insurance booleans start false, and tours start DRAFT. No emergency number, supervision ratio or insurance coverage is supplied implicitly.

The reviewer records evidence in Django Admin, verifies the destination with actual coordinates, then completes the tour safety record. Verification stores the reviewer, UTC timestamp and a fingerprint of the reviewed fields. Changing the destination or safety record clears its verification; changing tour eligibility/policies or the partner licence makes the fingerprint invalid. Publication and new sales require a fresh review. Evidence itself is private and is not returned by catalog APIs.

Publish through the Admin status field or the admin API approval/PATCH endpoint. All use the same guard in `catalog/safety.py`, also enforced by `Tour.save`. Direct bulk publication is rejected. Status changes and verification append audit records. A normal user cannot act as verifier; admin API permissions still require the existing real MFA session.

Quote and hold check published status, current evidence, partner verification/activity and weather alerts inside transactions. Hold locks departure, tour, partner, destination and safety rows before consuming capacity. An existing idempotent replay remains an existing booking; this does not create a new sale. Cancellation/refund of existing paid bookings remains part of issue #7.

## Migration and existing data

Apply `0005_safety_verification_evidence` before `0006_review_legacy_safety`. Migration 0006 classifies legacy rows without evidence as unverified, removes the known generated coordinate pair and emergency contact, and returns non-demo published tours to DRAFT. It records previous flags/status in audit logs. It does not invent reviewers or evidence, alter existing booking snapshots, delete images or change their database storage.

Existing demo tours remain visible as labeled samples, but cannot be booked until reviewed. `seed_demo` creates explicitly labeled synthetic evidence only in an environment allowing demo data; its reviewer has an unusable password. Production still rejects demo tours/partners/destinations. Do not use the seed command to certify real operators. Reversing the migration does not restore unsubstantiated safety claims; use reviewed evidence to republish. Production migration requires its own release approval and backup.

## Verification coverage

- `test_safety_publication.py`: unknown defaults, API/Admin/model/bulk publication rejection, actual Admin verification and API publication, audit/privacy, missing safety, pending/suspended/inactive partner, weather alert, changed destination/safety, stopped tour, no seat consumption, demo rejection, and unverified map POIs.
- `test_legacy_safety_migration.py`: real PostgreSQL migration from legacy defaults to unknown/DRAFT with audit.
- Existing catalog/booking fixtures now explicitly prepare synthetic evidence through the real verification services; no security bypass flag was added.
- `safety-publication.spec.ts`: real PostgreSQL/API detail reflected in React booking controls; a separate browser fixture verifies missing safety and unknown supervision/insurance labels.
- Commercial content still needs operator review. This issue does not certify the seeded destinations or assert production readiness.
