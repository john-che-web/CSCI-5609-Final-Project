# FP2 Point 3 Report: Airline Networks and World Events

## Proposed Story

### When the world changes, how does the airline network absorb the shock?

This project will examine how major world events affect U.S. airline operations from approximately **1990 through 2025**. Rather than treating every historical event as equally important, we will organize events into a small number of meaningful groups and compare changes in flight volume and reliability before, during, and after selected events.

The central story is not simply that events affect aviation. It is that **the airline network responds unevenly**: some events reduce traffic, others increase cancellations or delays, and different airlines, airports, and routes may recover at different speeds.

## Research Questions

1. How does flight volume change before, during, and after major world events?
2. How do cancellation rates, delay rates, and delay durations change during these events?
3. Do airlines and airports experience the same disruption, or are some more resilient than others?
4. Does the network return to its previous state after an event, or does the event produce a lasting change?

## Event Groups

We will use curated event groups rather than displaying every row in the historical-events dataset.

### Public Health

Examples include pandemics, large-scale health emergencies, lockdowns, and reopening periods. COVID-19 will be the primary case study because it creates a clear system-wide disruption and recovery period.

### Security and Conflict

Examples include terrorist attacks, wars, military conflicts, travel restrictions, and major security incidents. These events may affect flight volume, route availability, and airport activity differently depending on location.

### Natural Disasters

Examples include hurricanes, floods, earthquakes, wildfires, and other severe weather events. These events are useful for studying short-term disruptions and localized recovery.

### Economic and Political Change

Examples include economic crises, major policy changes, sanctions, elections, and changes in international relations. These events may produce slower changes in traffic rather than a single cancellation spike.

### Technology and Infrastructure

Examples include major communications or transportation changes, airport disruptions, and aviation-system failures. These events can help distinguish operational failures from broader changes in travel demand.

### International Events

Examples include the Olympics, World Cup, major summits, and other events that may temporarily increase traffic to particular cities or regions.

## Scope and Event Selection

The airline data will be expanded to cover 1990-2025 where the BTS source data is available and consistent. The event dataset will be cleaned and filtered before it is joined to the airline data.

We will prioritize events that have:

- A valid year and preferably a valid month and day.
- A plausible connection to aviation activity.
- A clear event period or a defensible before-and-after window.
- Enough flight records to support comparison.

Events with unknown dates will be retained as background context but will not be used for precise event-response analysis. The event dataset will function primarily as an annotation and grouping layer; it will not by itself establish that an event caused an observed change.

## Main Case Study: COVID-19

COVID-19 provides the clearest narrative structure:

1. **Baseline:** normal airline operations before the disruption.
2. **Shock:** the sharp reduction in flights and increase in cancellations during 2020.
3. **Partial recovery:** traffic returns during 2021 and 2022.
4. **New normal:** traffic and reliability are compared with the pre-pandemic baseline through 2025.

The analysis should use monthly data so that the transition around early 2020 is visible. The pandemic should not be represented only by an annual average because that would hide the timing of the disruption and recovery.

## Proposed Visualizations

### 1. Event Timeline Overview

This will be the opening view and the main context for the story.

- X-axis: month from 1990-2025.
- Bars or an area chart: total flight volume.
- Line: cancellation rate or delay rate.
- Event markers: selected historical events.
- Shaded regions: event windows such as pandemic, recovery, or conflict periods.
- Event-group filter: public health, security, disaster, economic/political, technology, or international event.

The user should be able to switch between flight volume, cancellation rate, average departure delay, average arrival delay, and diversion rate. Flight volume should remain visible or available in a secondary scale because reliability percentages can be misleading when the number of flights changes substantially.

### 2. Airline Response Comparison

This view will show whether carriers responded differently to the same event.

Possible designs include small-multiple line charts or a slope chart with three periods:

- Before the event.
- During the event.
- Recovery after the event.

Each airline will be compared using cancellation rate, delay rate, and flight volume. The same airline colors should be used across all views. Selecting an airline should update the timeline and the airport comparison.

### 3. Airport Recovery Heatmap

This view will show how the effect varies across the network.

- Rows: airports.
- Columns: before, during, and after an event.
- Color: cancellation rate, delay rate, or change from the pre-event baseline.
- Label or size: flight volume.
- Sorting: by traffic volume, geographic region, or reliability change.

The primary derived measure will be:

    Change from baseline = event-period reliability - pre-event reliability

Users should be able to click an airport to update the timeline and airline comparison.

### 4. Event-Response Comparison

For a selected event, the interface will center the event at time zero and show a window before and after it.

- X-axis: days or months relative to the event.
- Y-axis: normalized flight volume or cancellation rate.
- Lines: selected airlines, airports, or event groups.
- Reference line: event date.

For events of different sizes, we can normalize the metric against the pre-event baseline:

    Relative cancellation rate = event-period rate / pre-event average rate

This makes it possible to compare a short natural disaster with a longer public-health disruption without presenting raw percentages as if the events were equivalent.

## Metrics

The visualizations will use the following measures:

- **Flight volume:** number of scheduled flight records.
- **Cancellation rate:** canceled flights divided by scheduled flights.
- **Delay rate:** delayed completed flights divided by completed flights, using a documented delay threshold.
- **Average departure delay:** average departure delay among flights with valid departure-delay values.
- **Average arrival delay:** average arrival delay among flights with valid arrival-delay values.
- **Diversion rate:** diverted flights divided by scheduled flights.
- **Recovery time:** time required for traffic or reliability to return to a defined proportion of the pre-event baseline.

The denominator for every rate will be documented in the interface. Flight counts will be shown alongside rates so that low-volume combinations are not overinterpreted.

## Data and Preprocessing Requirements

The current preprocessing pipeline already creates monthly and airline-level aggregates. To support the full story, it should be extended in the following ways:

1. Preserve YearMonth in airport aggregates so airport reliability can be compared over time.
2. Preserve YearMonth in route aggregates so route creation, disappearance, and recovery can be analyzed.
3. Add a cleaned event table with normalized year, month, date, event group, country, and event scope.
4. Mark events as global, U.S.-specific, regional, or geographically unrelated to the U.S. airline network.
5. Add a unique event identifier and an event window so multiple events can be compared consistently.
6. Add airline-name metadata so reporting codes can be displayed with readable names.
7. Validate the extended 1990-2025 data for missing months, changes in field definitions, and changes in airline reporting codes.

The event file contains many rows with unknown dates and inconsistent text values. Those rows should not be silently treated as exact dates. They should either be grouped at the year or category level or excluded from event-window calculations.

## Interaction Design

The views will be coordinated through shared controls:

- Select an event or event group.
- Select an airline.
- Select an airport.
- Select a metric.
- Adjust the before-and-after window.
- Hover for event name, date, flight count, and reliability values.
- Click a mark to cross-filter the other visualizations.
- Provide a clear reset control.

The page should include short interpretation text explaining what each view shows and instructions explaining how selections affect the other views.

## Narrative Flow for the Presentation

1. Introduce the question: how does the airline network absorb world events?
2. Establish the long-term baseline from 1990-2025.
3. Zoom into the COVID-19 shock and show the relationship between traffic volume and cancellations.
4. Compare airline responses and identify differences in disruption or recovery.
5. Compare airport responses using the heatmap.
6. Show how the same framework can compare other event groups.
7. Conclude by distinguishing short-term shocks from longer-term structural changes.

## Caveats

- The visualizations can show temporal association but should not claim causation without additional analysis.
- The event dataset may contain events that are not relevant to U.S. domestic aviation.
- Pandemic-era delay averages may be affected by missing values and the large number of canceled flights.
- Airline names and reporting codes may change over the 1990-2025 period.
- The network may appear to recover in volume while reliability, route structure, or airline composition remains different.
- Event windows should be interpreted in context when multiple events overlap.

## Minimum Viable Implementation

The first implementation should include:

1. A 1990-2025 monthly event timeline.
2. COVID-19 before/during/after comparisons.
3. An airline-level comparison view.
4. An airport-level heatmap with time-aware data.
5. Event-group filtering and linked selections.
6. Clear metric definitions, labels, legends, tooltips, and interpretation text.

The event-response comparison and time-aware route visualization can be added after the core views are working.

## Expected Contribution

The project will demonstrate that airline reliability is not a single stable property. It changes with the external environment, and the size and duration of the change depend on the carrier, airport, route, and event type. The visualization will turn a long historical dataset into a narrative about disruption, resilience, and recovery across the airline network.
