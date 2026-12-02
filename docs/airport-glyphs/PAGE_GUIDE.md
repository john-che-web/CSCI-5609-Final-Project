# Page guide and screenshots

The four case pages share visual encodings and interactions. Daily cases use two aligned time-series charts. Monthly cases add a third chart for recorded flight volume, because low cancellations or low delay can coexist with reduced service.

## Page structure

```mermaid
flowchart TD
    A[Four-event navigation — current event highlighted] --> B[Question and event context]
    B --> C[Airline, ranking measure and date controls]
    C --> D[All-airport summary and fixed 40-airport sample summary]
    D --> E[Glyph legend and airport map]
    E --> F[Exact airport values and reference values]
    F --> G[Selected-airport timeline with draggable cursor]
    G --> H[Airport ranking table]
    H --> I[Expandable data notes and sources]
```

## Linked state

```mermaid
flowchart LR
    Date[Date or month control] --> State[Shared airline / date / selected-airport state]
    Airline[Reporting-airline filter] --> State
    Map[Click airport glyph] --> State
    Table[Click ranking row] --> State
    Cursor[Drag timeline cursor] --> State
    State --> Glyph[Glyph arcs and inner colors]
    State --> Readout[Exact readouts]
    State --> Timeline[Airport time series]
    Hover[Hover or keyboard focus] --> Preview[Temporary emphasis and airport preview]
```

Hover does not change the selected airport or its timeline. The ranking-measure selector changes only the ranking table; it does not silently redefine glyph channels. Cross-event navigation loads the target page and starts at its default comparison state.

## Screenshots from the local prototype

These are screenshots of working pages, not design mockups. They show the localhost development version; some secondary links in the captures lead to local comparison snapshots that are intentionally excluded from the handoff branch.

### 9/11: September 13, historical five reporting operators

Full cancellation rings and missing valid-delay data are kept distinct. The five-operator summary is not the national all-reporter total from the older case page.

![September 2001 airport glyphs](images/september11-map.jpg)

### Financial crisis: monthly airport comparison

The recession band provides historical context. It does not label every cancellation as caused by the crisis; weather and operator changes also overlap.

![Financial-crisis airport glyphs](images/financial-crisis-map.jpg)

### COVID: cancellations and early arrivals can coexist

An early-arrival color describes valid arrival-delay records, not passengers on cancelled flights.

![COVID airport glyphs](images/covid-map.jpg)

### CrowdStrike: one operator, different airport outcomes

![CrowdStrike airport glyphs](images/crowdstrike-map.jpg)

### Linked monthly timeline

The three charts share an inspected month: cancellation rate, valid-record mean arrival delay, and flight-record volume. Counts include cancelled records. Empty operator/airport/month combinations are marked unavailable.

![Linked airport timeline](images/linked-timeline.jpg)
