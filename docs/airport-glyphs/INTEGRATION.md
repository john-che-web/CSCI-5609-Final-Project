# Integration handoff

## Boundary of this contribution

The PR adds standalone spatial-analysis routes. Existing `/flight-events/`, `/explore/`, `/covid/`, `/financial-crisis/`, `/september-11/`, `/crowdstrike/`, the project root and the production deployment workflow are unchanged.

Tracked changes outside the new files are limited to the dependency manifests and ignores for local preprocessing caches. No raw flight ZIPs, credentials, personal paths, local code backups or generated build output belong in this PR.

## File map

| File | Responsibility |
| --- | --- |
| `src/routes/airport-glyphs/+page.svelte` | Four-case landing page and scope summary |
| `src/routes/september11-spatial-glyph/+page.svelte` | Daily September 2001 page; historical operators and reference window |
| `src/routes/crowdstrike-spatial-glyph/+page.svelte` | Daily July 2024 page |
| `src/routes/covid-spatial-glyph/+page.svelte` | COVID dataset and configuration passed to the monthly renderer |
| `src/routes/financial-crisis-spatial-glyph/+page.svelte` | Financial-crisis dataset and configuration |
| `src/lib/flight-events/MonthlySpatialGlyph.svelte` | Shared monthly page renderer, glyph map, exact readouts, three time series and ranking |
| `src/lib/flight-events/AirportCaseNav.svelte` | Four-event navigation; explicit current route and project-base-aware links |
| `data-preprocess/processed_data/*_spatial.json` | Precomputed browser data; no per-flight rows |
| `data-preprocess/spatial_reference/fp1-airport-cohort.json` | Exact fixed 40-airport code list |
| `data-preprocess/spatial_reference/fp1-airports.json` | Portable FP1 airport names, coordinates and selection metadata |
| `data-preprocess/spatial_reference/states-10m.json` | US map geometry; no flight data |
| `data-preprocess/prepare-*-spatial.py` | Reproduction scripts, source hashes and reconciliation checks |
| `.github/workflows/airport-glyphs-review.yml` | Branch-only checks and downloadable build artifact, **no Pages deployment** |

Rendering uses `d3-geo` for the Albers USA projection and `topojson-client` for state geometry. Corresponding TypeScript types are development dependencies. This PR does not upgrade the existing Svelte/Vite dependency ranges.

## Lowest-risk final integration

After team review, add a link from the team's final story or Explore area to `/airport-glyphs/` using SvelteKit's `resolve('/airport-glyphs')`. The five new routes can coexist with the existing site. No existing homepage or case route needs to be replaced.

Do not copy `build/` over the current production site or change Pages settings just to preview this branch. The current Pages environment permits `main` only; pushing this branch does not publish a separate live website. The review workflow has read-only repository permissions and uploads an artifact only.

## If the team wants charts inside scrollytelling

The current renderers are **full pages**, not drop-in chart widgets. They contain headings, controls, navigation and `:global(body)` styling. Do not import route `+page.svelte` files directly into the final story or assume an iframe completes narrative integration.

Suggested next refactor, owned by the final integrator:

1. Extract the glyph map and timeline into scoped library components.
2. Expose `airline`, inspected date/month, selected airport and hover state as controlled props or shared state.
3. Let story steps update those values while preserving a user-controlled exploration mode.
4. Retain the full-page routes for debugging and comparison until the final story is verified.

Monthly pages already share one renderer. Daily pages remain separate because their time windows, historical groups and source caveats differ. Cross-event navigation intentionally uses normal full-page loads to isolate page state and global styles.

## Data contract

Airport rows are grouped by scheduled origin airport, reporting operator and period. `flights` includes cancellations; `cancelled` is a count. Cancellation rate is `sum(cancelled)/sum(flights)`; mean arrival delay is `sum(arrival_sum)/sum(arrival_count)`. Do not average airport or monthly means.

Missing combinations remain unavailable. Reference-period size stays fixed while inspecting dates. The minimum-radius glyph is a visibility aid; consult exact values instead of interpreting tiny circles as proportional to zero traffic.

The fixed airport sample and operator groups must remain clearly labeled. Reference traffic is operator traffic at an airport, not total airport capacity. Recovery thresholds from the older CrowdStrike page are not implemented by these glyph pages.

## Suggested review checks

- All four navigation links work under the repository base path, with one active event.
- Hovering dims 39 glyphs; leaving restores all. Clicking changes the timeline airport.
- Date/month controls and cursor dragging agree with the map/readouts.
- September 12, BOS, historical five: full cancellation ring and unavailable delay.
- July 20, SMF, Delta: 7/7 cancelled and unavailable delay.
- Southwest at JFK: no service records is not displayed as a 0% cancellation rate.
- Monthly pages contain a third volume chart; the context band is not a causal label.
- Existing original routes and the existing deployment workflow remain intact.
