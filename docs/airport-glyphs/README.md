# Airport Glyphs — Francis's spatial-analysis contribution

This is an isolated review branch for the team's final project. It adds four airport-level case studies; it does not replace the existing website or complete the team's final scrollytelling integration.

**Deployment status:** this branch is not merged. The existing GitHub Pages website remains unchanged. This repository's Pages environment permits deployment from `main` only. The new workflow builds a downloadable preview and never deploys it.

## Review locally

```sh
git fetch origin
git switch --track origin/francis/fp3-airport-glyphs
npm ci
npm run dev -- --host 127.0.0.1 --port 5186
```

Open **http://127.0.0.1:5186/airport-glyphs/**. Python and raw BTS files are not needed to run the website; the processed JSON is included.

| Local route | Period | Reporting-operator group |
| --- | --- | --- |
| `/september11-spatial-glyph/` | September 2001, daily | WN, DL, UA, US, AA, selected using 2000 volume |
| `/financial-crisis-spatial-glyph/` | 2006–2010, monthly | WN, DL, AA, OO, UA, fixed 2019 group |
| `/covid-spatial-glyph/` | 2019–2021, monthly | Same fixed 2019 group |
| `/crowdstrike-spatial-glyph/` | July 2024, daily | Same fixed 2019 group |

All pages use the exact **40-airport list from FP1, selected using 2025 arrivals + departures**. This is a retrospective sample, not each event year's top 40. All-airport summaries and the 40-airport sample totals are labeled separately.

## What the symbols mean

- **Outer dark arc:** actual cancellation rate (%), filling clockwise from 12 o'clock.
- **Inner color:** mean arrival delay (minutes), calculated from delay sums and valid counts. Teal means early; orange/red means late. Gray means unavailable or low sample, not zero delay.
- **Inner area:** reference-period daily flight records for the selected reporting operator(s), not total airport capacity. A minimum visible radius is used.
- **Hover/focus:** highlight one airport and fade the others; leaving restores all glyphs.
- **Click:** select the airport for the timeline. Clicking does not permanently fade other airports.
- **Drag date/month:** update arcs, colors, exact readouts and the timeline cursor together. Short CSS transitions respect reduced-motion preferences.

Cancellation and delay describe different populations. A fully cancelled set of flights can have a full outer ring and a gray inner circle.

## Review material

- [Page layout, interaction diagram and screenshots](PAGE_GUIDE.md)
- [File map and integration choices](INTEGRATION.md)
- [Sources, reproduction and comparison limits](DATA.md)

![CrowdStrike airport glyph example](images/crowdstrike-map.jpg)

## Checks

```sh
npm run check
npm run build
```

For the future project-path deployment, also check:

```sh
BASE_PATH=/CSCI-5609-Final-Project npm run build
```

In PowerShell use `$env:BASE_PATH='/CSCI-5609-Final-Project'` followed by `npm run build`.

The branch-only **Airport Glyphs Review Build** workflow runs type checking and a production build. Its portable preview artifact can be downloaded from GitHub Actions, extracted, and served with `python -m http.server 5186 --directory PATH_TO_EXTRACTED_BUILD`. Open `/airport-glyphs/`; do not double-click HTML files with `file://` URLs.

**Nothing here authorizes merging to `main`.** Teammates should review the PR and choose the final integration. If it is merged later, the existing deployment workflow will publish the additional routes alongside the original ones. The new entry path would be `/CSCI-5609-Final-Project/airport-glyphs/`; that URL is not live merely because this branch exists.
