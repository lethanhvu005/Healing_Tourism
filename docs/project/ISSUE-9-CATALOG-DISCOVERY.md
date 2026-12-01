# Issue #9 — Catalog discovery and route coverage

Implementation: PostgreSQL catalog filters (11 SRS criteria, keyword, destination and minimum seats), six stable sorts, actual confirmed/completed booking popularity, URL state/reset/pagination and grid/list view. Dates and seat counts must match the same open, future departure before its cutoff. Public results, related tours, destination/activity details and home totals exclude hidden tours and disabled/unverified providers.

Independent discovery, activity and search routes; header search works from home. Tour details show DB media/provider/itinerary/inclusions/exclusions/conditions/policies/departures/packages and retain selected package/departure on checkout. Guest eligibility, authoritative quotation and atomic hold remain in the validated checkout flow (#5/#6), rather than creating an anonymous hold before guest details exist. Climate/season/themes and activity safety/equipment text are editable DB fields, blank until authored; no invented recommendations or seeded production content. Exploration plots verified coordinates and offers region/theme/season filters; the destination page links to the exact verified location on OpenStreetMap.

SEO: Django public metadata endpoint supplies escaped title, description, canonical, OG and factual JSON-LD to Vite's HTML delivery plugin. Built preview HTML includes metadata without executing React, and unknown routes return HTTP 404. React updates metadata during client navigation. Demo records, private routes and search are noindex. Sitemap excludes private/demo/hidden entries; robots and sitemap proxy to Django. Configure PUBLIC_APP_URL to the real public origin. A static-files-only host must retain the metadata delivery layer; uploading dist alone does not provide server metadata. Nginx/Docker deployment and crawler behavior on a public domain remain production verification under #14. No live deployment, search ranking or complete WCAG conformance is claimed.

## 26 PAGE mapping

“Verified” below is the scope named here, not certification of every cross-cutting FR. CMS/customer operations remain #10, financial operations #7, administration #11 and marketplace #12.

| PAGE | Actual route (planned routes marked) | Phase / issue | Scope/status |
|---|---|---|---|
| 01 | `/` | MVP #3, #9; content #10 | DB home and motions verified; CMS editorial operations separate |
| 02 | `/explore` | MVP #9 | Verified coordinate discovery and DB collections |
| 03 | `/tours` | MVP #9 | Filters, six sorts, views, pagination verified |
| 04 | `/tours/:slug` | MVP #4–#6, #9; reviews #10 | Public detail, safety and checkout handoff verified; review operations separate |
| 05 | `/destinations` | MVP #9 | DB regions and open-tour counts |
| 06 | `/destinations/:slug` | MVP #9; articles #10 | DB climate/season/location/tours; related articles deferred |
| 07 | `/activities` | MVP #9 | All DB categories, including beyond first API page |
| 08 | `/activities/:slug` | MVP #9 | DB guidance and related public tours |
| 09 | `/search` | MVP #9 | Shareable filters/results, noindex |
| 10 | `/checkout?tour=&departureId=&packageId=` | MVP #5, #6 | Verified quote/eligibility/hold/recovery |
| 11 | `/payment/:bookingId` | MVP #7 | Partial: VNPay adapter, live sandbox/refund operations pending |
| 12 | `/bookings/:bookingId/confirmation` | MVP #5, #7 | API status/details present; financial completion partial |
| 13 | `/my-bookings` | MVP #5; operations #10 | Owned persisted bookings; advanced filters/customer operations partial |
| 14 | `/my-bookings/:bookingId` (alias `/bookings/:bookingId`) | MVP #5, #7 | Snapshots/history verified; provider refunds/rescheduling partial |
| 15 | `/favorites` | MVP #2; operations #10 | Owned favorites implemented; expanded operations tracked separately |
| 16 | `/profile` | MVP #8; notifications/support #10 | Account/privacy verified; notification inbox/support UI separate |
| 17 | `/login` | MVP #2 | Session/CSRF/MFA verified; optional OAuth not enabled |
| 18 | `/register`, `/forgot-password`, `/reset-password`, `/verify-email` | MVP #8 | Verified account lifecycle |
| 19 | Planned `/blog` | Production #10 | Not implemented |
| 20 | Planned `/blog/:slug` | Production #10 | Not implemented |
| 21 | Planned `/contact` | Production #10 | Standalone support UI not implemented |
| 22 | Home about section; planned `/about` | Production #10 | Partial editorial section |
| 23 | Planned `/faq` | Production #10 | Not implemented |
| 24 | DB tour policy + checkout; planned `/policies` | Production #7, #10 | Partial; dedicated policy hub absent |
| 25 | Planned `/partner` | Marketplace #12 | APIs/model groundwork; portal absent |
| 26 | `/admin/` (Django admin) | MVP/Production #11 | CRUD foundation only; operations/reporting partial |

## Evidence / RTM supplement

Verified locally on PostgreSQL 16 and production frontend preview; implementation commit and CI URL are recorded in the closing/progress comment on #9 to avoid citing an earlier SHA as evidence for new code.

| Scope | Command / evidence | Result |
|---|---|---|
| FR-03/09/10 combined filters, same departure availability, popularity, visibility, invalid values | `cd backend; .venv/Scripts/python.exe -m pytest --reuse-db -q` — `tests/test_discovery.py` plus full suite | 93 passed, exit 0 |
| PAGE-02..09 URL/reload/filter/pagination/404, metadata, keyboard/mobile | `E2E_BASE_URL=http://127.0.0.1:5175 npx playwright test --workers=1 --reporter=list` | Final results in issue comment / CI |
| Actual empty PostgreSQL DB, not mocked network responses | `E2E_BASE_URL=http://127.0.0.1:5176 npx playwright test --config=playwright.empty.config.ts --workers=1 --reporter=list` | 1 passed, exit 0; separate `healing_tourism_empty_e2e` |
| Unit/UI including DOM injection boundary | `npm run test` | 17 passed, exit 0 |
| Strict TypeScript and bundle | `npm run build` | exit 0 |
| Repository baseline | `backend/.venv/Scripts/python.exe tests/qa_baseline_runner.py` | 10 passed, exit 0; static checks, not full security/production proof |

CI now runs the actual-empty catalog E2E before seed_demo, then the complete seeded browser suite. Golden root prototypes and image binaries are unchanged. Existing customer data and original stored tour images were not reseeded or replaced.
