# Home reference implementation

Source design: repository-root `index_bottom.html`. `reference.html` preserves its section markup and SVGs; `reference.css` preserves its colors, typography, timing and easing. `tailwind.reference.config.js` contains the reference theme. Run `npm run build:reference` after changing utility classes or reference CSS; `npm run build` runs this automatically.

`ReferenceExperience` mounts these local, reviewed assets in an open ShadowRoot. This isolates them from legacy global `nav`, `footer` and home styles, with one document scroll surface (no iframe). Never insert API HTML into this template. Runtime handlers are explicitly dispatched, without eval, inline JavaScript or global functions. Listeners, observers, timers, requests and animation frames are cleaned up on route unmount.

## Design behavior retained

- Plus Jakarta Sans headings, Inter body; original botanical/lime/teal/amber palette, glass panels, topographic bands, scrims and wave divider.
- Fixed scroll progress, staggered intersection reveals, animated numeric counters, photo parallax.
- Magnetic buttons, double-arrow slides, image zoom, 3D card tilt and pointer-following glare.
- Sliding filter highlight and staggered card entrance. Filters request the catalog API by activity slug.
- Four map hotspots with pulse rings, a dynamically measured curved SVG path and animated dashes. Pointer hover/click and previous/next controls change the background with crossfade and fade the detail panel.
- Four bento compositions, hover/focus perk expansion, floating balloon icon, photo collage and CTA panel.
- Responsive review carousel, pagination, timed progress and hover/focus pause.
- Detail/planner modal transitions, backdrop/Escape close, focus return and keyboard focus trap; slider and traveler controls; animated feedback toasts.
- Reduced-motion preference disables decorative animation, tilt, parallax, magnets and carousel autoplay.

User-requested exceptions: remove the second navigation, marquee and explanatory demo strip; reduce the first section's top padding to 24px. Original hero remains above the reference sections.

## Data contract

`referenceData.js` maps API values to plain presentation fields. `safeDom.ts` parses only the checked-in shell and literal template segments, then inserts dynamic values with text nodes and validated attributes. API HTML is never parsed; there is no rich-HTML input. Nested templates compose DOM nodes. Images must be same-origin HTTP(S), matching CSP, and invalid URLs are omitted. Cards, images, categories, prices, map metadata and planner choices come from `/api/v1/catalog/tours/` and `/activities/`. Filter requests use AbortController to prevent stale results. Demo labels are retained when present in DB records; there is no frontend inventory fallback.

The original first-slide JPEG is stored as binary data in PostgreSQL's `tour_image_contents`, linked to its `TourImage`. Its `coverImage.url` points to `/api/v1/catalog/images/<image-id>/`; the browser receives the original bytes with an ETag. The frontend has no first-slide path override or `public/assets/background.jpg` dependency. Existing images can still use their existing URLs. The image endpoint applies published/demo visibility rules. Back up this table along with the database.

To import an original JPEG into another database, first run `python manage.py migrate`, then `python manage.py store_tour_image --tour <existing-slug> --file <source.jpg>` from `backend/`. The command stores the bytes without recompression; the runtime does not read the source file. The seed command preserves existing database-backed covers.

`GET /api/v1/catalog/home/` supplies `tourCount`, `destinationCount`, `activityCount`, `reviewCount`, nullable `ratingAvg`, and up to 12 recent persisted reviews. It excludes unpublished tours and respects `ALLOW_DEMO_DATA`. Reviewer identities and email addresses are not exposed. Missing reviews/metadata render empty or unavailable states, not synthetic values.

The map's connecting path is a visual exploration diagram, not navigation geometry. GPS values come from the destination record; weather/elevation are unavailable unless the backend contract supplies them.

Planner values are an estimate from the selected tour's base VND price, not a confirmed quote or reservation. Duration/style controls express preferences; final packages, schedule, quote and booking remain on the existing tour/checkout routes. Newsletter has no backend integration and explicitly reports that no subscription/email was sent.

## Verification

- `npm test`: catalog states, retry and persisted values.
- `npx playwright test e2e/home-reference.spec.ts`: real API cards/filter/map/modal, desktop/mobile layout and reduced motion; an isolated intercepted review response tests carousel behavior without inserting sample reviews into DB.
- Backend `tests/test_home_overview.py`: empty DB, persisted review aggregation, published/demo visibility and privacy.
- `safeDom.test.ts`: text/attribute injection, nested binding, URL rejection and static boundary checks.
- `e2e/home-security.spec.ts`: attack-shaped API fixtures through the real home components, dialogs and reviews under production-preview CSP. Run with `npm run preview -- --port 5175` and `E2E_BASE_URL=http://127.0.0.1:5175`; this test does not claim production data or deployment evidence.
- CI builds the application, runs Playwright against a disposable seeded PostgreSQL/Django instance and saves artifacts keyed by commit. The Nginx development proxy uses a per-response nonce for Vite's React-refresh preamble; production preview needs no inline script allowance.
