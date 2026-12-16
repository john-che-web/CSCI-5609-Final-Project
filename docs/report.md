# Instructions

## Submission Instructions

Final project submission (Due Sun Dec 20, 11:59pm):
1. Report 

This report should comprehensively document the process of developing the final project, including key steps, decisions, and insights gained along the way. Feel free to reuse the materials in previous milestones and your FP4 presentations if needed. Your report should be PDF Format, >1500 words, and include screenshots or images (2points) to support your discussion.

    Data Analysis (2 Points):
        Describe how you analyze the data and generate the insights. Among all different analysis that you have conducted, how do you choose certain insights from your data analysis that shaped or grounded your data story.

    Data Communication (2 Points):
        Discuss the different alternative solutions you have explored to communicate your insights effectively. Highlight three important design decisions made to effectively communicate and engage your audience, explaining the reasoning behind each decision. 

    Reflection (3 points): Reflect on your overall project experience, addressing:

            Work Distribution (0.5 pt): How was the work split among group members and different milestones, and how did this differ from the plan? What would you do differently in hindsight?
            Evaluation (2.5 pt): Report the small-scale evaluation you have conducted (can be just three friends who did not know about your project), describe the evaluation methods and the results.

2. Polished Final Project (Github Page at a publicly available URL)

Deliver a bug-free, polished, and fully deployed implementation of your final project, accessible at a publicly available URL. The URL should be included in your final report.

Apart from the final report, the final project will be grade based on:

        Visualization & Design (4 points): Are the visualizations clear, appropriate, and aligned with the insights? The final delivery should include multi-view visualizations and a broader range of chart types beyond bar, line, and area charts.

        Presentation Delivery (3 points): Is the data story well-structured and easy to follow? Are the key findings clearly communicated? Need to include animation that changes with data and visual encoding (e.g., transferring from a bar chart to a heatmap, a bar chart from 1970 to 2020).

        Interactivity & Implementation (3 points): Does the demo function as intended without bugs? You are also required to include camera-based interactions in your final project.

        Appropriate Acknowledgments (1 points): You final project should acknowledge:

            The names of all team members.
            Cite datasets, example visualizations, images, code, and other references. Check your dataset metadata to ensure proper attribution.
            Acknowledge classmates or others who provided assistance.

> These instructions are part of the working report contract. Every future implementation or documentation pass should use them to check the final deliverable, especially the PDF length, visual evidence, evaluation section, public deployment, camera interaction requirement, and acknowledgments.

---

# Final Project Report: U.S. Flights / One Network, Four Shocks

## 1. Project Overview

The final project is an interactive, browser-based visualization of airline disruption and recovery in the United States. Its central question is whether airline reliability behaves like one national trend or whether the pattern changes by event, airline, airport, metric, and time. The project uses a long-form scrollytelling structure so that viewers can first understand the broad comparison and then inspect detailed evidence.

The four disruption cases are the September 11, 2001 attacks, the 2008 financial crisis, the COVID-19 pandemic, and the July 2024 CrowdStrike outage. These cases were selected because they represent different disruption shapes: a sudden national shutdown and reopening, a gradual economic contraction, a system-wide collapse followed by an uneven return, and a localized technology outage with different effects across operating airlines and airports.

The public deployment is hosted at:

<https://john-che-web.github.io/CSCI-5609-Final-Project/>

The main implementation uses SvelteKit, Svelte 5, TypeScript, Vite, D3 Geo, TopoJSON, and Three.js. Data preprocessing occurs in `data-preprocess/`; the browser consumes aggregated JSON rather than raw individual flight records. The project is deployed as a static site through the SvelteKit static adapter and GitHub Pages.

## 2. Story Mode Functionality

Story Mode is the primary enhancement surface. It is implemented as a shared narrative component rather than as a separate demonstration. The analytical timeline and the cinematic flight scene are driven by the same story state, so the animated aircraft does not tell a different story from the chart.

At the beginning of the experience, the aircraft is positioned on a departure runway. It accelerates, lifts off, and climbs toward the point labeled `Graph begins`. During the airborne portion, the aircraft follows the normalized data trajectory. The trajectory is a visual encoding of the selected metric over time, not a literal route between geographic airports. After the `End of graph` marker, the aircraft descends, approaches a second airport, lands, and stops. This beginning-to-middle-to-end structure gives the viewer a physical metaphor for moving through a time series while keeping the chart available as the precise evidence view.

The current flight timing is centralized in `src/lib/flight-events/storyMode.ts`: five seconds for departure, seven seconds for ascent, ninety seconds for the airborne graph, seven seconds for descent, and five seconds for arrival. Centralizing these phase boundaries prevents the scene, chart, and controls from drifting apart. The 90-second airborne segment gives monthly changes enough spatial distance to remain legible, while the shorter runway phases establish a clear narrative opening and conclusion.

The viewer can choose among American, Alaska, Delta, United, Southwest, or a combined primary-five view. The available metrics are cancellation intensity, absolute cancellations, total recorded flight volume, relative flight-volume recovery, and diversion intensity. The viewer can play or pause the story, step to previous or next moments, reset the story, scrub the timeline, inspect event markers, change playback speed, and navigate to spatial evidence pages. The camera supports mouse orbit, wheel zoom, rear-view reset, and camera-based gesture interaction. The camera cannot be rotated beneath the ground surface.

The semantic interaction layer is important because the same actions support buttons, keyboard controls, map synchronization, and camera-based gesture input. Actions such as `togglePlayback`, `stepStory`, `scrubTo`, `inspectEvent`, `resetStory`, and `toggleCameraMode` describe user intent rather than directly manipulating a particular SVG or DOM element. This separation allowed gesture input to be added without rewriting the visualization controls.

The scene includes local aircraft GLB assets, an airport GLB, runway geometry, terrain, cloud layers, birds, environmental textures, and HDR lighting. The active aircraft asset is selected through an airline mapping layer. If a model fails to load, the procedural aircraft fallback preserves the story. The deployment-specific asset paths were recently corrected to use SvelteKit's base-aware path resolution, which was necessary because GitHub Pages serves the project below `/CSCI-5609-Final-Project/` rather than at the domain root.

## 3. Data and Analysis

The project uses U.S. Bureau of Transportation Statistics flight records and locally prepared aggregate files. The preprocessing pipeline converts large monthly and daily source files into browser-ready summaries. The data retain records, cancelled records, diverted records, arrival-delay sums and valid counts where available, airline identifiers, dates, airport identifiers, and reference metadata. Raw individual-flight records are not sent to the browser.
### Data preprocessing and aggregation

Data preprocessing was both a performance requirement and an analytical design decision. The original flight-level files were too large to load directly into a browser-based visualization, so the pipeline selected only fields needed by the project and aggregated flights into daily, monthly, airline, airport, and route summaries. This reduced the working data by approximately 100 GB and made the interactive application practical to build and deploy. The reduction also clarified the data contract between preprocessing and the browser: the client receives compact summaries and metadata rather than attempting to perform expensive aggregation over every individual flight.

The main tradeoff was loss of flight-level individuality. After combining records by day, the visualization can show how an airport, airline, or national system changed over time, but it cannot answer questions about the history of one specific flight. Daily aggregation was appropriate for this project because the story focuses on disruption and recovery patterns rather than individual itineraries. In hindsight, we would preserve the raw files in a separate archival layer and generate multiple levels of aggregation so that broad narrative views and detailed flight-level investigations could coexist.

The preprocessing scripts preserve additive counts and sums before calculating derived measures. For example, valid arrival-delay counts and delay sums are retained so that averages can be recomputed correctly after combining months; the pipeline does not average monthly averages together. Cancellation and diversion rates are calculated from counts, while missing delay values remain missing when no valid observations exist. This taught us that preprocessing is not simply data compression: it determines which comparisons are valid and which questions the final visualization can support.

Story Mode uses the monthly `explore_browser.json` dataset as its cross-event timeline. Rows are filtered by month and selected airline, then aggregated for the primary five carriers or for the chosen carrier. The raw measures include total records, cancellations, diversions, non-cancelled records, cancellation rate, and diversion rate. Event-specific baselines are calculated separately for each disruption. For example, September 2001 uses June through August 2001, the financial crisis uses the full year 2006, COVID uses December 2019 through February 2020, and CrowdStrike uses April through June 2024.

The normalized values are therefore relative to an event-specific baseline rather than being presented as if all four events shared one universal denominator. This is essential for fair comparison. A sudden event and a gradual event should not be forced into the same raw scale before the viewer understands what each baseline means. The interface keeps baseline labels and methodological caveats visible so that normalization does not hide the underlying counts.

The spatial pages use fixed airport cohorts and event-specific browser payloads. Their maps communicate questions that a national time series cannot answer: which airports experienced the sharpest change, whether airports reopened at different rates, whether one carrier behaved differently across locations, and whether volume, cancellations, and delays moved together. The glyph design combines airport position with encoded circle size, cancellation intensity, valid arrival-delay information, and linked time controls. Missing values remain unavailable rather than being silently converted into zero.
### Spatial map design

The spatial-map phase taught us that a map is not complete merely because it places airports on a geographic outline. Each map needs a specific analytical question, a visible explanation of its primary encoding, and a selected readout that helps the viewer interpret an airport. Airport location supplies geographic context, while glyph size represents the scale of airport activity, cancellation encoding represents disruption, and delay encoding is shown only when enough valid observations are available. Eligibility thresholds prevent very small samples from appearing more authoritative than they are.

We also learned that spatial views and temporal views answer different questions. The national timeline shows when a disruption occurred and how the overall system changed; the map shows where the change was concentrated and whether recovery was geographically uneven. The latest map implementation adds event-specific findings, airline and date controls, replayable time progression, and synchronized playback so the map can function as evidence within the story rather than as an unrelated dashboard. The map remains geographically precise, while the 3D flight scene is explicitly treated as a narrative projection rather than a literal geographic route.

The design required several compromises. A fixed airport cohort makes comparisons stable across events, but it does not represent every airport or historical change in airport infrastructure. Baselines and minimum-observation checks improve interpretability, but they also mean that some locations are intentionally shown as unavailable instead of being assigned a misleading zero. The main lesson was to prioritize a small number of comparable, defensible encodings over showing every available variable at once.

The analytical insights were selected because they support comparisons across disruption types. The project does not attempt to narrate every available historical event or every row in the source data. Instead, it focuses on the contrast between sudden and gradual disruption, national and local variation, and volume recovery versus reliability recovery. The short event claims in Story Mode, such as “Grounding was national; reopening was uneven” and “Service contracted more gradually than it failed,” are summaries of those data patterns, not claims that an event caused every observed flight outcome.

## 4. Data Communication Alternatives

Several communication approaches were considered. A conventional dashboard could have placed all filters and charts on one screen, but that would have made the four cases feel like disconnected panels. A map-only approach would have highlighted geographic variation but would have weakened the long-term comparison. A fully cinematic 3D game-like scene would have been engaging but would risk hiding exact values and definitions. The final design combines these approaches: scrollytelling for narrative structure, charts and glyph maps for evidence, and a Three.js flight scene for temporal orientation and continuity.

### Three important design decisions

**1. Keep the graph authoritative while making the aircraft explanatory.** The aircraft is not allowed to replace the data line. The graph continues to show the normalized series, labels, event context, and exact readouts. The 3D scene adds an immersive temporal journey from approximately 2000 to 2025, but the viewer can still inspect the underlying evidence. This decision responds directly to the risk that decorative animation could make the project less analytical.

**2. Compare four disruption shapes instead of presenting one average.** The four selected cases make the story about pattern differences: sudden shutdown, gradual contraction, system-wide collapse, and localized outage. Event-specific baselines and labels let the viewer interpret the same visual language without pretending that the events are identical. This gives the data story a clear organizing structure and supports the required broader comparison.

**3. Use progressive detail and linked views.** The opening and Story Mode provide the headline insight first. Event markers, metric controls, airline selection, spatial glyph pages, methodology notes, and source links provide deeper inspection on demand. This keeps the initial story readable while still supporting a technically defensible analysis. It also gives users a fallback when they do not understand or cannot use the 3D scene.

### Why retain the 3D view

The 3D scene is not intended to be a literal airport-to-airport network map. The plane and translucent ribbon represent the audience's movement through the timeline and selected story state, while the airport and runway provide an immersive visual setting. The plane marks the current temporal position, and the ribbon acts as a visual memory of the progression from roughly 2000 through 2025. The 2D graph remains the precise quantitative view; the 3D scene gives the audience a way to experience the timeline as a journey.

This framing supports an immersive data-visualization experience without claiming analytical functions the scene does not provide. Spatial presence allows the audience to enter a navigable environment where time is represented spatially. Embodied exploration allows orbiting, zooming, and following the aircraft to become ways of investigating the story rather than merely decorative camera effects. Journey-based storytelling lets the audience accompany the plane through the sequence, using the translucent path to remember where the story has been. Discovery through scale means moving between an overview of the full timeline and a focused view of a particular event or moment, not moving from a national network to individual airport connections. Perspective-taking allows different camera positions to reveal the same temporal story from different visual viewpoints.

The scene can also encourage curiosity about temporal progression: what happens next, where the current event sits in relation to earlier and later moments, and how the selected metric changes across the journey. These interactions make the audience active explorers while the graph provides the evidence needed to verify what they see. The 3D view therefore earns its place through presence, agency, spatial memory, and narrative immersion—not because it is more precise than the 2D chart.

The visual direction evolved during implementation. Early procedural geometry included simple boxes, stylized clouds, and flat surfaces. Those elements were useful scaffolding for testing camera movement, phase timing, runway relationships, and state synchronization, but they were not treated as the final visual target. The project then moved toward local aircraft and airport assets, layered clouds, HDR environment lighting, runway details, birds, and a continuous grass-and-dirt terrain surface. The terrain was intentionally kept as one continuous surface after repeated tiled field geometry looked stretched and visually incoherent.

Development screenshots and visual review artifacts are stored in `misc/newest/`. Candidate supporting images include `second airport.png`, `brown turf.png`, `need more patches.png`, and `Tiny gap.png`. These images document the iterative airport, runway, and terrain debugging process and should be selected carefully for the final PDF rather than all being included automatically.

![Airport and runway development review](newest/second%20airport.png)

![Terrain iteration review](newest/need%20more%20patches.png)

## 5. Development Process and Improvements

The work progressed from a Phase 0 audit and design contract to a Story Mode state foundation, then to the rear-chase flight prototype, visual continuity work, airport and runway alignment, camera controls, playback-rate controls, and immersive polish. Important engineering improvements included centralizing timing, separating departure and arrival airport instances, keeping parked aircraft away from the active route, smoothing the aircraft response to data changes, clamping the camera above ground, and adding an asset fallback.
The data preprocessing and spatial-map phases changed how we evaluated progress. For preprocessing, success meant more than producing a smaller file: the aggregate files had to preserve the counts, valid-observation rules, baselines, and caveats required for honest comparisons. For spatial maps, success meant more than drawing airport symbols: each view had to make a geographic question answerable and connect to the same event, date, airline, and metric context used elsewhere in the application. These phases reinforced the broader lesson that visualization design begins before rendering; decisions about aggregation, cohorts, missing values, and synchronization shape what viewers can understand.

Recent deployment work also exposed an important distinction between local development and production hosting. Root-relative links such as `/crowdstrike-spatial-glyph` failed static prerendering when a repository base path was configured. Those links were changed to use `resolve()`. Later, the 3D asset files initially loaded at `/assets/...`, which worked at localhost but returned missing files on GitHub Pages. Aircraft, airport, bird, terrain, texture, and HDR requests were changed to use base-aware resolution as well. The production build now prerenders successfully and the published site renders the 3D assets.

## 6. Work Distribution and Reflection

The final report must be completed with the actual team-member names and the actual milestone distribution. The repository history shows work across proposal, data preprocessing, event pages, spatial glyphs, Story Mode, airport assets, aircraft assets, terrain, camera behavior, and deployment. Before exporting the PDF, the team should map these areas to the real contributors rather than infer authorship from commit names alone.

The project changed from its original plan in several ways. The scope expanded from event-linked charts into a full narrative flight experience. Spatial glyph pages became a substantial evidence layer. The implementation also required more asset and deployment debugging than anticipated. In hindsight, the team would benefit from establishing the data contract, base-path deployment test, and browser visual acceptance checklist earlier. Testing the production path before adding many static assets would have caught the GitHub Pages URL issue sooner.

The evaluation section is still a required deliverable rather than a completed claim in this working document. The recommended small-scale evaluation is to recruit three people who are unfamiliar with the project, give them the public URL, and ask them to complete a short task set: identify the four disruption cases, explain what the aircraft movement represents, compare one airline or metric, locate a spatial case study, and reset or pause the story. Record completion, confusion, comments, and whether users understand that the 3D scene is a projection of data rather than a geographic flight path. The report should distinguish observed results from planned evaluation questions.

## 7. Final Delivery Checklist

- [ ] Replace generic setup references with project-specific setup and deployment information if needed.
- [ ] Confirm all team-member names and contribution distribution.
- [ ] Conduct and document the three-person evaluation.
- [ ] Capture final screenshots showing Story Mode, the analytical graph, a spatial glyph page, and the deployed 3D scene.
- [ ] Verify the public URL and include it in the PDF.
- [ ] Add dataset, asset, code, visualization, and assistance acknowledgments.
- [ ] Complete the camera-based interaction requirement or explicitly document its status and remaining work before submission.
- [ ] Test mouse, keyboard, reduced-motion, mobile-sized layout, asset loading, reset, playback, and route navigation.
- [ ] Export this report to PDF with more than 1,500 words and embedded images.
- [ ] Keep the final GitHub Pages build and repository contents free of generated or private-only artifacts.

## 8. Current Status

This report is a working Markdown source document. It records the functional behavior of Story Mode, the data it visualizes, the development decisions that shaped the story, the latest GitHub Pages asset-path fix, and the remaining final-submission obligations. It intentionally does not invent team-member contributions or evaluation results. Those sections must be completed with evidence before PDF export.

## 9. Recent Development Log — December 13, 2026

The latest implementation pass completed the transition from a standalone Story Mode demonstration to a synchronized, interactive visualization surface. The 3D flight scene and 2D timeline now remain together in a stacked layout, with the 3D view occupying the larger upper region and the analytical chart below it. A draggable divider lets viewers allocate more or less vertical space to either view, while double-clicking the divider restores the default split. Airline and metric selectors remain manual controls because they require deliberate categorical choices, while playback, camera, and timeline actions can be explored through gestures.

A visualization-focused expanded mode was added for viewers who want to concentrate on the synchronized charts. The Expand Story Mode control opens a full-screen layout containing the 3D scene, 2D chart, timeline, divider, and controls. The controls remain in a dedicated left column, and the collapse control is available there so the viewer does not lose navigation after entering the expanded view. The normal page still retains the surrounding narrative content. Styling work made the pane and separator use the same translucent blue visual language as the 3D world, improved button contrast, enlarged the 2D x-axis labels, and aligned the visualization with the rest of the page.

The previous upper-left quantitative HUD was replaced with a focused aircraft tooltip. The tooltip follows the plane, stays within the scene boundary, and can be shown when the viewer hovers over the aircraft or pauses at an event. It reports the timeline context, event state, selected metric, normalized value, raw value, and comparison baseline. Before the graph begins, it uses `Pre-event context`; after the graph ends, it uses `Post-event context`. This wording avoids implying that the aircraft is traveling between geographic airports: the aircraft is a visual metaphor for movement through the 2000–2025 timeline and the path encodes the selected metric.

Camera-based gesture interaction is implemented as an optional enhancement rather than a replacement for manual controls. A `Gesture input` button turns the feature on or off, while a separate `Gesture tips` button reveals the instructions below the webcam preview. When enabled, the application requests webcam access and loads MediaPipe Hand Landmarker dynamically. The current mappings are: open palm held for one second to start/play; one index finger held for one second to stop/pause and then move the palm to orbit; two fingers held for one second and moved horizontally to scrub; three fingers held for one second and moved vertically to zoom; and a fist held for one second to reset the story and return to the rear view. All continuous gestures require an engagement hold and release before rearming. Airline selection, metric selection, and divider resizing remain manual.

The gesture interface now includes a visible webcam preview whenever gesture input is enabled. The preview is mirrored, labeled `Gesture camera`, and placed in the top-right of the visualization so the audience can confirm camera framing and hand position without obscuring the left control pane. It is larger on desktop screens and scales down on narrow screens. Loading and permission/model errors appear inside the preview, while the preview itself does not intercept mouse or touch input. This preserves the manual fallback if webcam access, the external MediaPipe module, or the hand model is unavailable.

The gesture interaction was refined through browser testing. Orbit now uses a palm-centered neutral anchor with smoothing, a dead zone, and bounded travel so finger articulation and tracking jitter do not cause random camera motion. Open-palm start/play is one-shot and requires release and re-forming the pose. The one-index-finger engagement pauses the story once before enabling orbit. Pinch zoom was replaced with three-finger vertical zoom because a pinch can be classified as a fist and accidentally trigger reset. Any valid detected hand clears the `No hand detected` status, regardless of the current hand pose.

These changes are implemented across `src/lib/flight-events/StoryMode.svelte`, `src/lib/flight-events/FlightChaseScene.svelte`, `src/lib/flight-events/GestureInput.svelte`, and `src/lib/flight-events/storyActions.ts`. Static whitespace and conflict-marker checks pass. The project checker remains blocked by the current Windows environment error `EPERM: operation not permitted, lstat 'C:\Users\CJ'`; this is an environment-level Node filesystem issue rather than a reported Svelte diagnostic. The implementation should still receive browser-based visual review for webcam permission, expanded layout, gesture recognition, and responsive camera-preview placement before the final PDF and deployment are finalized.`r`n`r`nA follow-up visual review exposed a gesture-recognition lifecycle bug: the webcam preview appeared, but the frame loop returned while MediaPipe was still loading and did not schedule another frame, so hand detection never began after the model became ready. The tracking loop was corrected to continue scheduling frames while waiting and to call `detectForVideo` as soon as both the model and video are ready. This preserves the visible loading state during initialization while allowing gesture recognition to begin without requiring the user to toggle the feature again.`r`n`r`nThe gesture loader was hardened after the preview continued to show an indefinite loading state in browser review. Webcam startup is now independent of hand-model startup, MediaPipe initialization uses the more broadly compatible CPU delegate, and each external library, runtime, and model request has a 15-second timeout with a visible error message. This makes network or browser compatibility failures diagnosable instead of leaving the audience with an endless loading indicator.`r`n`r`nA subsequent gesture-loader edit briefly introduced a malformed duplicate frame-loop block and caused a local 500 error. The component was restored from the committed branch version and the intended changes were reapplied cleanly: visible camera preview, independent webcam startup, continued frame scheduling while the model loads, and caught hand-tracking errors that leave the manual controls usable. The implementation does not intentionally fail the page when webcam or MediaPipe resources are unavailable.`r`n`r`nThe gesture system was subsequently rebuilt from scratch rather than incrementally patching the earlier recognizer. The replacement isolates camera startup, MediaPipe initialization, frame scheduling, landmark recognition, and shutdown. It continues the animation loop while the model is loading, guards each detection call, and catches camera or tracker failures so the visualization remains usable with manual controls. The new recognizer keeps the same documented event contract for play/pause, orbit, zoom, scrubbing, tooltip review, speed changes, camera reset, expand/collapse, and timeline reset, while removing the prior implementation code.
