# Local integrated flight-events draft

Open `/flight-events/` in the team project's development or static build server.

- Four guided chapters, a linked Explore entry, and a cross-case comparison.
- No iframe: the page renders Svelte components directly.
- `Explore this period` initializes the monthly Explore component with the case's dates.
- The 2024 daily CrowdStrike case intentionally links to monthly Explore; the heading states the change in resolution.
- Historical 9/11 cohort includes US Airways. Explore retains the fixed 2019 five plus national reference. The two cohorts are labelled, not silently substituted.
- Chapter metadata is in `src/lib/flight-events/cases.ts`.
- Component snapshots are in `src/lib/flight-events/`. Original standalone case routes have been preserved. If chart logic changes, update the component and standalone version together until the team chooses one canonical version. The integrated components currently contain the latest feedback revisions; the standalone routes preserve earlier wording.
- The original integrated preview was uploaded previously. The current teammate-feedback revisions remain local and have not been pushed or deployed.

Validation: Svelte check, production static build, and browser checks of chapter navigation, date readouts, notes toggle and all four case-to-Explore date ranges.

See `FP2-DEMO-AND-ACCEPTANCE.md` for the short demo sequence, feedback prompts, completed checks and remaining GitHub Pages setup.
