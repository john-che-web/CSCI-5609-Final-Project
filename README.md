# U.S. Flights: One Network, Four Shocks

An interactive, browser-based visualization of airline disruption and recovery in the United States.

**Live project:** [john-che-web.github.io/CSCI-5609-Final-Project](https://john-che-web.github.io/CSCI-5609-Final-Project/)

## Overview

The project asks whether airline reliability behaves like one national trend or whether disruption and recovery differ by event, airline, airport, metric, and time. It uses a scrollytelling structure to move from national patterns to airport-level evidence and an interactive 3D Story Mode.

The four case studies represent different disruption shapes:

- **September 11, 2001:** a sudden nationwide shutdown followed by reopening.
- **The 2008 financial crisis:** a more gradual contraction in service.
- **COVID-19:** a system-wide collapse followed by an uneven recovery.
- **The July 2024 CrowdStrike outage:** a localized technology disruption with different effects across airlines and airports.

The project is designed to keep the analytical view authoritative. The 3D flight is a narrative projection of the selected data series—not a literal geographic flight simulator. Exact values, dates, baselines, event context, and caveats remain available through the charts and evidence views.

## Main Experiences

### Scrollytelling overview

The landing experience introduces the four disruption cases and the main comparisons between sudden and gradual disruption, national and local variation, and volume recovery versus reliability recovery.

### Story Mode

Story Mode connects a normalized timeline to a Three.js flight scene. The aircraft:

1. Begins on a departure runway.
2. Takes off and climbs toward the beginning of the graph.
3. Follows the selected metric trajectory while airborne.
4. Passes through the historical event context shown in the chart.
5. Descends after the graph ends.
6. Lands at the arrival airport and stops.

The chart and aircraft share the same story state, so playback, scrubbing, event inspection, metric selection, airline selection, and reset remain synchronized.

### Spatial airport maps

The spatial views answer questions that a national timeline cannot, including:

- Which airports experienced the sharpest disruption?
- Which airports recovered first or retained service?
- Did the same airline behave differently at different airports?
- Did volume recover before cancellation or arrival-delay behavior?

Airport glyphs combine geographic position with multiple encodings so the map can show several related measures without collapsing them into one score:

- Position identifies the airport.
- Circle size represents reference-period recorded flight volume.
- The outer arc shows cancellation rate.
- Inner color shows mean arrival delay from valid delay observations; gray means unavailable or too little data, not zero delay.
- Timeline controls update the map, selected airport, exact readout, and supporting finding together.

Available case-study routes include:

- `/september11-spatial-glyph/`
- `/financial-crisis-spatial-glyph/`
- `/covid-spatial-glyph/`
- `/crowdstrike-spatial-glyph/`

## Interaction

The core experience works with ordinary browser controls:

- Play, pause, reset, and timeline scrubbing.
- Airline and metric selection.
- Event inspection and airport selection.
- Mouse camera orbit and wheel zoom in Story Mode.
- A `Rear view` control that restores the default chase composition.

Optional camera-based gesture input provides an additional interaction layer rather than replacing the most reliable controls. When enabled, the application processes webcam input locally in the browser and shows a camera preview so users can understand the tracking state. Manual controls remain available if camera permission is denied, the model cannot load, or gesture recognition is unreliable. Reduced-motion preferences simplify nonessential animation.

## Data and Analysis

The project uses U.S. Bureau of Transportation Statistics Reporting Carrier On-Time Performance records. The preprocessing pipeline selects fields needed by the visualizations and produces browser-ready daily, monthly, airline, airport, and route summaries.

This aggregation reduced the working data by approximately 100 GB and made the interactive application practical to develop and deploy. It also creates an important analytical boundary: the browser can compare airport, airline, and national trends over time, but it does not retain the individuality of every flight. The raw flight-level files are not sent to the browser.

The pipeline preserves additive counts and sums before calculating derived measures. Delay sums and valid delay counts are retained so averages can be recomputed correctly after combining periods; rates are calculated from counts; and missing delay values remain unavailable rather than being silently converted to zero.

Story Mode uses event-specific baselines rather than treating all four disruptions as if they shared one denominator. The interface keeps baseline labels and methodological caveats visible so normalized values can be interpreted alongside the underlying counts.

Spatial datasets use fixed airport cohorts and event-specific payloads to make comparisons stable. These are descriptive visual analyses, not causal models: weather, holidays, schedule changes, airline restructuring, reporting coverage, and other factors overlap the selected event windows.

Detailed spatial-data documentation is available in [`docs/airport-glyphs/`](docs/airport-glyphs/), including [`DATA.md`](docs/airport-glyphs/DATA.md), [`PAGE_GUIDE.md`](docs/airport-glyphs/PAGE_GUIDE.md), and [`INTEGRATION.md`](docs/airport-glyphs/INTEGRATION.md).

## Technology

- SvelteKit and Svelte 5
- TypeScript
- Vite
- Three.js
- D3 Geo
- TopoJSON
- SvelteKit static adapter for GitHub Pages deployment
- MediaPipe Tasks Vision for optional browser-based hand tracking

Important implementation areas include:

- `src/lib/flight-events/StoryMode.svelte` — Story Mode layout, controls, and synchronization.
- `src/lib/flight-events/FlightChaseScene.svelte` — 3D aircraft, airport, camera, and environment.
- `src/lib/flight-events/storyMode.ts` — timing, events, normalization, and phase boundaries.
- `src/lib/flight-events/MonthlySpatialGlyph.svelte` — monthly airport-map rendering and interaction.
- `data-preprocess/` — preprocessing scripts, spatial reference data, and browser payload generation.

## Run Locally

Install dependencies and start the development server:

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. To create a production build and preview it:

```sh
npm run build
npm run preview
```

Useful validation commands:

```sh
npm run check
npm run build
```

Ordinary website review uses the included processed JSON files; preprocessing is not required. Reproducing the spatial datasets requires Python and the dependencies listed in [`data-preprocess/requirements-spatial.txt`](data-preprocess/requirements-spatial.txt). The spatial documentation explains the raw BTS archives, reference periods, validation checks, and interpretation limits.

## Acknowledgments and Sources

- U.S. Bureau of Transportation Statistics, [Reporting Carrier On-Time Performance archives](https://transtats.bts.gov/PREZIP/).
- BTS airport-location reference data and the [U.S. states TopoJSON geometry](https://github.com/topojson/us-atlas).
- Aircraft, airport, bird, texture, and environment assets included in the repository, with local attribution records where applicable.
- SvelteKit, Svelte, Three.js, D3, TopoJSON, and MediaPipe open-source projects.
- The final project report provides the complete team-member attribution, contribution breakdown, and acknowledgments for classmates, reviewers, datasets, code, visual assets, and other references.

## Interpretation Note

The visualizations describe recorded flight activity and operational outcomes. They do not measure passenger counts, completed journeys, airport capacity, rebooking, baggage recovery, or the cause of every individual cancellation. A scheduled `FlightDate` is not proof that an aircraft actually moved on that date. The 3D environment is intentionally an explanatory visual metaphor, while the 2D charts and spatial evidence views provide the precise analytical context.
