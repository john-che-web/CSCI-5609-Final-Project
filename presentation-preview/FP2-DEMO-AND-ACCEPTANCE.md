# FP2 demo and local acceptance notes

## Five minute walkthrough for this contribution

The whole team presentation is about ten minutes. This plan leaves about five minutes for the other material and feedback. Treat the timings as a rehearsal target.

| Time | Page and action | Main point |
| --- | --- | --- |
| 0:00–0:15 | Show the main question. | Flight counts, cancellations and delay describe different parts of disruption and recovery. |
| 0:15–1:05 | 9/11: select Sep 10, then Sep 11 and Sep 12; briefly show the monthly line. | Reopening and returning to the earlier service volume are different questions. Non-cancelled records are not verified completed flights. |
| 1:05–1:45 | Financial crisis: keep the recession range and point to the three monthly measures. | A smaller schedule need not appear as a cancellation spike. Fuel prices and airline changes overlap with the recession. |
| 1:45–2:40 | COVID: show Mar–May 2020; select an airline bar. | High cancellations can coexist with earlier arrivals among the remaining valid delay records. |
| 2:40–3:40 | CrowdStrike: select an airline-day, then change the required consecutive days. | Airline paths differ, and the return date depends on an explicit rule. It does not measure full passenger recovery. |
| 3:40–4:20 | Explore: choose 2024 and cancellation rate; move the month cursor. | The case studies tell selected stories. Explore lets users investigate their own questions. Show one question, not every control. |
| 4:20–4:40 | Show the cross-case summary. | Do not rank daily peaks against monthly averages or treat timing as isolated causation. |
| 4:40–5:00 | Ask for feedback. | Ask which comparisons are hard to understand and which Explore question is most useful. |

Suggested transition: “The four case studies tell specific stories. Explore lets users investigate their own questions.”

## Feedback questions for the final slide

1. Which airline-comparison view was hardest to understand, and why?
2. What question would you want to investigate in Explore? Is any information or control missing?
3. Does the cancellation-threshold definition of recovery make sense, or would another measure be more useful?

These are discussion prompts, not new implementation requirements. Use two if time is short.

## Local review scope

- New version: http://127.0.0.1:5183/flight-events/
- Preserved original: http://127.0.0.1:5184/flight-events/
- Original source ZIP: ../flight-events-before-feedback-source.zip
- No data values or calculation formulas were changed during the feedback wording/layout work.
- The original standalone case routes remain preserved; review the integrated /flight-events/ route for the latest wording and layout.
- GitHub push, PR creation, merging and publication are not part of this local acceptance pass.

## Before publishing to GitHub Pages

The Pages workflow now sets BASE_PATH from the repository name, and Vite/SvelteKit reads it. Internal case links use resolve() so they retain the project subpath. A local production build under /CSCI-5609-Final-Project/ passed browser navigation and hard-refresh checks. Actual hosted deployment remains pending.
The repository root route still shows the starter welcome page. Agree on the team's root entry before merging; do not replace teammates' work or assume /flight-events/ should own the whole site.

Use a PR from francis/fp2-historical-events-preview. Verify navigation, assets and hard refresh under the GitHub Pages project subpath, then have the team review before merging into main. Local root-path validation does not establish GitHub Pages readiness.

## Completed acceptance checks on 2026-11-14

- Svelte check: 0 errors and 0 warnings. Production static build completed.
- Browser: all five chapter entries checked at narrow width; page-level horizontal overflow was not observed. Wide SVG charts remain scrollable within their own containers.
- September 11 date buttons update the cancellation and flight-count readout.
- Chapter Next navigation and data-note expansion work; buttons stay before the notes.
- Financial-crisis Explore link initializes January 2006 through December 2010.
- Explore month-cursor and range-end keyboard adjustments update the linked selection. Measure switching and exclusive national selection work.
- COVID airline-bar selection updates the reporting-airline menu.
- CrowdStrike Day selection updates the daily readout.
- No browser console errors were observed in these checks. The viewport override was reset.
- This is local acceptance, not a new deployment or a GitHub Pages subpath test.

Publishing constraint verified: the github-pages environment permits only main. The current account has push permission but no repository-admin permission. Publish through a reviewed PR merge; do not bypass the environment policy.
