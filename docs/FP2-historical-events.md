# Historical-event case studies

This branch adds local event pages and a separate presentation shell. It does not replace the team's original routes or processed data files. No changes are made to `main`.

## Hosted preview

https://flight-disruptions-francis-team-preview.polite-mochi-6003.chatgpt.site

Anyone with the link can view the aggregate-data preview. The team repository remains private.

## Run

```sh
npm ci
npm run dev -- --host 127.0.0.1
```

Routes: `/september-11/`, `/financial-crisis/`, `/covid/`, `/crowdstrike/`.

For the combined static presentation:

```sh
npm run build
python scripts/build-event-preview.py --output ../flight-events-preview
python -m http.server 5183 --directory ../flight-events-preview
```

Open http://127.0.0.1:5183. Root-relative URLs mean the static output should be hosted at a site root, not at a GitHub Pages project subpath without further configuration. The shell uses same-origin frames to reuse the case pages, hides repeated introductions in the preview only, and provides event navigation, presentation mode and a closing comparison. Reloading another event resets its case controls. The shell and case source remain separate.

## Data and reproduction

The original `monthly_stats.json` and `airline_stats.json` are unchanged. `*_completed.json` adds the missing 2001 year and January–February 2002; all 312 months from 2000 through 2025 are present. Extra additive delay sums/counts are retained for newly downloaded periods.

```sh
python data-preprocess/preprocess-2001.py
python data-preprocess/preprocess-2001.py --year 2002 --months 1 2
python data-preprocess/merge-2001.py
python data-preprocess/prepare-september11.py
```

Despite its historical filename, `preprocess-2001.py` supports a year and month list. The merge creates new files and refuses to overwrite an existing original month/operator. Historical CSV city names use Windows-1252 encoding. Each source ZIP is CRC checked; SHA-256, URL, record counts and aggregation checks are retained in `flights_2001_daily.json` and `flights_2002_daily.json`. `september11_browser.json` is the compact browser payload.

CrowdStrike uses the official BTS July 2024 ZIP. Download it to `data-preprocess/raw_data/bts_2024_7.zip`, then run `python data-preprocess/preprocess-crowdstrike.py`. Its source URL and SHA-256 are in `crowdstrike_daily.json`. Daily counts reconcile to the team's July 2024 monthly counts for the five operators. Large original ZIPs stay out of Git under the existing ignore rule.

## Interpretation

- Records include cancelled flights; non-cancelled records include diversions. Scheduled flight dates are not proof of actual movement on those calendar days.
- Current BTS data differ from its historical published table by one non-cancelled record on September 11 and 12, 2001. The source records are preserved; see `validation_2001.json`.
- September 11 company comparisons use the five largest reporting operators by 2000 record count (WN, DL, UA, US, AA). Its combined monthly index defaults to the same five operators across years.
- COVID and CrowdStrike use WN, DL, AA, OO, UA, selected using 2019 record counts. Financial crisis retains this fixed modern group; it is not labelled the historical top five.
- Missing arrival delays are not assigned zero. Original monthly means cannot be pooled without valid counts. In the September 11 five-company monthly total, combined mean delay is unavailable.
- Same-calendar-month references are descriptive benchmarks, not formal seasonal adjustment or causal estimates. Daily peaks cannot be directly ranked against monthly/annual rates.
- CrowdStrike recovery is an explicit, adjustable cancellation-rate threshold; it does not establish full passenger or operational recovery.

Source context links are provided in each standalone case. The preview publishes aggregate chart data and the frontend required to run it, not the raw ZIP archive or GitHub credentials.

Validation: Svelte type checking and static build; browser checks of event switching, time selection, linked airline/day details, missing-month supplementation and presentation controls.
