
---
The main remaining design questions are:

Which time range should Story Mode cover?
The existing Explore data appears to span roughly 2000–2025. Should Story Mode use that full range, or a shorter range focused around the four events? ##Yes let's use the full range

Should the plane follow the actual metric value or a normalized/indexed version?
I recommend the normalized version for the main visual so the plane’s movement is comparable across events, with raw values shown in the tooltip. ## yes the normalized index version

Should the plane represent the selected metric only, or should it visually change based on the metric?
For example, plane color or trail could change when switching between cancellations, volume, delays, and diversions. ## Let's implement a working version for a single glyph then once we have that working have changing glyphs as a next step

Any other questions? 




---

Actually let's just add this story mode as a new tab right before expore tab

When we say an event returns to 100%, what should that 100% represent?

For example:

Pre-event average: compare each month against the average flight volume during the few months immediately before the event. ## Yes this one. 

Same month in the previous year: compare September 2001 with September 2000, as the current 9/11 chart does.

Event-specific reference period: manually define a normal reference period for each event.

Any other questions 

Also, my vision is we could have a POV glyph, like a plane which we could pick the metric and as we scroll the plane will move along the line of how the metric is changing. How hard would this be to implement

-----

Before implementation, I need these clarifications:

What does “12 months” mean?
Should each event show 12 months total, such as 6 months before/6 months after, or 12 months after the event with some pre-event context? ##NO. There should be a single chart in place of the line chart that will serve as a walthrough down memorylane across all the events tell a coherent story

How should the four events align during scrolling?
Should the scroll move through one event completely before transitioning to the next, or should all four event timelines advance together month-by-month? ##NO, scrolling should not be event discrete but a continuous timeline were we progress through time and see the event milestones

What should the main percentage represent?
I recommend relative non-cancelled flight volume indexed to 100% at the pre-event baseline, while showing cancellation rate, absolute cancellations, total records, and diversions in the hover box. ##That's fine so long as we make things very understandable to the audience

Which event dates define the baseline?
Should each event use the immediately preceding comparable month, the average of several pre-event months, or a fixed historical reference such as 2000 for 9/11? ##I don't understand this question. If it's still a question after this round reask.

How should autoplay work?
Should it begin automatically on page load, or only after the user clicks a Play button? I recommend click-to-play with a visible Pause control. ##No there should be a click play button with a visible pause control. This visualization will be at the top of the part. Think an introductory chart per se

What should happen when an airline is selected?
Should the chart rescale to that airline’s values, or preserve the aggregate scale so individual airlines can be compared visually? ## We should be able to compare the individual airlines visually if we want or just see the aggregates if we want

Should the existing event sections remain below the new story unchanged?
I assume yes, with the new horizontal narrative added above them. ## For now yes

Any follow-up questions? 


----

Before implementing, the important questions are:

What is the primary story?
Should be a walkthrough contrast between different types of disruption?

What time window should each event use?
The viewable window should be a space of 12 months which we can scroll left and right

What should be the common baseline?
I think we can display percentages but have a title box on hover with the other measures like raw counts etc 
raw counts,
percentages,
indexed to each event’s pre-event level,
or shown in both raw and normalized forms?

How should “absolute cancellations” be compared?
Raw cancellation counts favor events with larger overall flight volume. Should we also show cancellation rate beside it to preserve comparability? My answer, weave this into the title box if possible, if it would be a headache we can skip for now

How should the financial crisis be represented?
Unlike 9/11, COVID, and CrowdStrike, it is a gradual disruption rather than a single-day event. Do we define a start/end period? My response: It we just show the view window, the data will speak for itself. 

What exactly counts as recovery?
Should recovery mean:
returning to 100% of the pre-event baseline, yes this one

Should all events use the same airlines? yes. We should have the drop down option to see for individual airlines separately, an aggregate of all airlines as well 


How should diversions be encoded? We can talk about encodings and design in general after we have picked the appropriate story chart
As:
a separate line,
a stacked or proportional glyph,
a symbol layered over cancellations,
or a small-multiple panel?

What should horizontal scrolling control? movement through time from one event to the next 

How much animation should occur automatically?
Should scrolling control all transitions, with no autoplay, or should each section also have optional playback? We can have an autoplay with a pause option

What should remain visible during scrolling?
For example, should the event name, metric labels, or a summary panel stay pinned while the chart changes? I think the title box should disappear during scrolling 

What is the intended audience takeaway?
Do we want visitors to conclude that:
sudden shocks differ from gradual contractions,
reopening is different from recovery,
cancellation rate alone is insufficient,
or that each event has a distinct disruption signature?
My response: the audience should be able to see the airline disruption question from multiple different perspectives and for individual airlines and the collective airline space as well 



----

Given the available data, I want us to tell a story in place of that line chart. The story should run across all the events mentioned in this project, 9/11, financial crisis, crowdstrike  covid. I should be able to tell how the following metrics changed in a very well animated (with glyphs etc) story at the top of the website then the partitions we currently see. It should be a horizontally scrollable story chart

I want us to be able to show the relationship in terms of Cancellation intensity, Absolute cancellations, Total recorded flight volume, Relative flight-volume recovery and diversions. 

What are important questions to ask at this point?

Use this as context: 

### 1. Cancellation intensity

Cancellation rate

cancelled records ÷ all recorded flight records

This captures the immediate severity of the disruption. It answers:

What share of scheduled or recorded flights did not operate as recorded?

This is the red line in the daily chart and can be compared across airlines or date ranges.

### 2. Absolute cancellations

number of cancelled records

A cancellation rate can be misleading if the total number of flights changes. Absolute cancellation counts show the scale of cancellations directly.

### 3. Non-cancelled flight volume

all recorded flights − cancelled flights

This approximates the amount of service that was not marked as cancelled. It is useful for measuring whether flight operations resumed after the disruption.

The important limitation is that non-cancelled records include diversions and are not guaranteed to represent completed flights.

### 4. Total recorded flight volume

all records, including cancellations

This measures the size of the recorded schedule or reporting activity. Comparing total records with non-cancelled records helps distinguish:

fewer flights being recorded,
more flights being cancelled,
or both occurring at once.

### 5. Relative flight-volume recovery

non-cancelled records in comparison month
÷ non-cancelled records in the same month of 2000
× 100

This is the chart’s current index measure. It answers:

How close is service volume to the comparable pre-disruption baseline?

A value of 77.5% means the month had roughly 77.5% of the non-cancelled volume recorded in the corresponding month of 2000.

### 6. Recovery duration

Instead of measuring only the size of the initial drop, we can measure:

time until service returns to a chosen threshold, such as 90%, 95%, or 100% of baseline;
number of months below the baseline;
lowest post-event point;
cumulative loss of non-cancelled flight records over the recovery period.

This captures the length and persistence of disruption.

### 7. Daily disruption profile

The daily data allows us to measure how the event developed over time:

disruption on the event date;
shutdown duration;
reopening pattern;
highest cancellation-rate day;
day-to-day volatility;
difference between the immediate shock and later stabilization.

This is more informative than looking only at a monthly average.

### 8. Airline-specific disruption

The data can compare airlines by:

cancellation rate;
absolute cancellations;
non-cancelled flight volume;
speed of recovery;
variation across the disruption period.

This reveals whether the disruption affected all carriers similarly or whether some airlines recovered faster or experienced a more severe operational shock.

### 9. Diversion-related disruption

Because diversions remain included in the non-cancelled measure, diversions can be treated as a separate operational signal if the data supports it:

diversion count;
diversion rate;
relationship between diversions and cancellations;
whether diversions spike during the initial event.

This helps distinguish “not cancelled” from “completed normally.”

### 10. Arrival-delay disruption

The data also includes arrival delay information, allowing us to measure:

mean arrival delay;
unusually high delay periods;
early arrivals or negative delay values;
changes in delay after service resumes.

This represents a different kind of disruption: flights may operate, but service quality and reliability may still be poor.

### 11. Airline coverage and reporting disruption

The comparison can use either:

the same five airlines across all years, or
all reporting airlines.

That creates a methodological measure to monitor: changes in airline reporting coverage. A trend may reflect real service changes, changes in the airline industry, or changes in which carriers are represented in the data.

### Overall framework

The strongest approach would treat disruption as multidimensional:

 Dimension                      Example measure
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Immediate severity             Cancellation rate
─────────────────────────────  ───────────────────────────────────────────────
 Operational volume             Non-cancelled records
─────────────────────────────  ───────────────────────────────────────────────
 Schedule/reporting scale       Total records
─────────────────────────────  ───────────────────────────────────────────────
 Relative recovery              Percent of same-month 2000 baseline
─────────────────────────────  ───────────────────────────────────────────────
 Persistence                    Months below recovery threshold
─────────────────────────────  ───────────────────────────────────────────────
 Airline impact                 Carrier-level cancellation and recovery rates
─────────────────────────────  ───────────────────────────────────────────────
 Operational irregularity       Diversions
─────────────────────────────  ───────────────────────────────────────────────
 Reliability/service quality    Arrival delay

The key insight is that no single measure fully describes disruption. A crisis can involve many cancellations, reduced flight volume, delayed recovery, increased diversions, and poor arrival reliability—but those measures do not necessarily move together.
