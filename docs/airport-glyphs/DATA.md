# Data provenance and reproduction

## Included browser datasets

| File | Window | Airport rows | Reconciliation |
| --- | --- | ---: | --- |
| `september11_spatial.json` | September 2001 | 5,099 | 150 historical airline-days checked against existing 2001 data |
| `crowdstrike_spatial.json` | July 2024 | 21,864 | 155 airline-days checked against existing CrowdStrike data |
| `covid_spatial.json` | January 2019–December 2021 | 6,458 | 180 airline-months checked against team monthly aggregates |
| `financial_crisis_spatial.json` | January 2006–December 2010 | 9,731 | 300 airline-months checked against team monthly aggregates |

September and monthly datasets retain the 40-airport browser sample plus separate all-airport operator totals. The CrowdStrike dataset also retains the earlier 277-airport aggregation; the renderer consistently filters its map, dropdown and ranking to the fixed 40. Its all-airport summary still includes the other airports. Records are never doubled by summing origin and destination counts.

## Primary flight source

[BTS Reporting Carrier On-Time Performance archives](https://transtats.bts.gov/PREZIP/).

Raw ZIP naming pattern:

```text
https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_YEAR_MONTH.zip
```

Examples: `2001_9.zip` and `2024_7.zip`. The JSON metadata retain source URLs and SHA-256 hashes. Monthly metadata include a source manifest for all 96 downloaded files; raw flight files are deliberately not committed.

The monthly pipeline checks each selected airline-month's flights, cancellations, diversions and valid-record arrival-delay mean against `airline_stats.json`. New files also retain delay sums and valid counts for correct regrouping. Airport-sample totals were checked not to exceed corresponding all-airport totals, and grouping keys were checked for duplicates.

## Reference periods and scope

- **9/11:** September 1–10, 2001; historical WN/DL/UA/US/AA group selected from 2000 volume.
- **CrowdStrike:** July 1–18, 2024; modern WN/DL/AA/OO/UA comparison group.
- **COVID:** full-year 2019 reference, displayed as mean records/day for glyph size.
- **Financial crisis:** full-year 2006 reference, same modern group for consistency, not the historical top five.

Monthly volume rankings compare the inspected month's records/day with reference-year records/day. They are not same-calendar-month seasonal adjustments. The third timeline shows recorded volume, including cancellations. Reference periods and operator cohorts differ, so raw circle sizes or rates should not be treated as a controlled causal comparison across events.

September 2001's current BTS download differs from the historical published table by one non-cancelled record on September 11 and 12. The downloaded values are retained. Scheduled `FlightDate` is not proof that an aircraft actually moved that day. The glyph page's combined historical five is also different from the old case page's all-reporting-carrier daily total.

## Coordinates and geometry

- Fixed cohort and 40 reference locations: preserved from FP1's 2025 airport dataset, originally joined to [BTS airport locations](https://data.bts.gov/resource/kfcv-nyy3.json?$limit=50000). Stored in `fp1-airports.json` so there is no dependency on Francis's personal filesystem.
- Earlier CrowdStrike coordinate enrichment: [airport-codes reference CSV](https://github.com/datasets/airport-codes), with the historic PBI code matched to its reference-location row. That CSV is fetched if this pipeline is rerun and is not required by the website.
- Geometry: [us-atlas states-10m](https://github.com/topojson/us-atlas), retained as static reference geometry.

Coordinates are reference locations; historical airport relocation or infrastructure is not modeled. The Albers USA projection includes Alaska/Hawaii insets; airports outside it are not silently removed from aggregate totals. The map is descriptive and does not perform a statistical clustering test.

## Reproduce

Run the website with `npm ci` and `npm run dev`; no preprocessing is needed for ordinary review.

For recomputation, use Python 3 and install:

```sh
python -m pip install -r data-preprocess/requirements-spatial.txt
```

For daily cases, place the official raw archives at:

```text
data-preprocess/raw_data/bts_2001_9.zip
data-preprocess/raw_data/bts_2024_7.zip
```

Then run from the repository root:

```sh
python data-preprocess/prepare-september11-spatial.py
python data-preprocess/prepare-crowdstrike-spatial.py
```

For monthly cases:

```sh
python data-preprocess/prepare-monthly-spatial.py
```

This downloads 96 official monthly ZIPs (2019–2021 and 2006–2010) using four workers, validates the aggregates, and writes the two new browser JSON files. It can take substantial time and disk space. Existing raw ZIPs and completed per-month checkpoints are reused. Failed months are recorded; an incomplete case is not emitted as a complete dataset.

Local caches (`raw_data/`, the coordinate CSV and `monthly_checkpoints/`) stay out of Git. The CI preview workflow runs only website checks/builds and never redownloads these archives.

## Interpretation limits

Weather, holidays, schedule changes, airline restructuring and reporting coverage overlap the selected events. The highlighted event windows do not attribute every cancellation to an event. These records describe flight reporting, not passenger counts, completed journeys, airport capacity, rebooking or baggage recovery. Cancelled flights generally lack valid arrival-delay records.
