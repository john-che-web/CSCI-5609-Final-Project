<script lang="ts">
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';

	import FlightChaseScene from './FlightChaseScene.svelte';
	import GestureInput from './GestureInput.svelte';
	import { aircraftAssets } from './aircraftAssets';
	import {
		buildStoryData,
		getStoryTimeline,
		flightTiming,
		flightPhases,
		storyAirlineNames,
		storyAirlines,
		storyEvents,
		storyMetrics,
		flightProgressFromGraphProgress,
		graphProgressFromFlightProgress,
		type StoryMetric,
		type StorySelection
	} from './storyMode';
	import {
		dispatchStoryAction,
		type StoryAction,
		type StoryActionHandlers,
	} from './storyActions';

	let section: HTMLElement;
	let chartScroller: HTMLElement;
	let timelineProgress = $state(0);
	let playbackProgress = $state(0);
	let planeProgress = $state(0);
	let playing = $state(false);
	let selection = $state<StorySelection>('AA');
	let metric = $state<StoryMetric>('recovery');
	let playbackRate = $state(1);
	let cameraModeEnabled = $state(false);
	let gestureOrbitX = $state(0);
	let gestureOrbitY = $state(0);
	let gestureZoomDelta = $state(0);
	let gestureTooltipRequest = $state(0);
	let threeDPanePercent = $state(60);
	let visualizationExpanded = $state(false);
	let cameraResetRequest = $state(0);
	let inspectedEvent = $state<string | null>(null);
	let reducedMotion = $state(false);
	let lastFrame = 0;
	let animationFrame: number | undefined;

	const eventSpatialPaths: Record<string, string> = {
		september11: '/september11-spatial-glyph',
		'financial-crisis': '/financial-crisis-spatial-glyph',
		covid: '/covid-spatial-glyph',
		crowdstrike: '/crowdstrike-spatial-glyph'
	};

	const planePalettes: Record<StorySelection, { main: string; depth: string; glow: string }> = {
		ALL: { main: '#123b66', depth: '#071f3d', glow: '#6ea8d8' },
		AA: { main: '#d62828', depth: '#8b1e1e', glow: '#ffb3b3' },
		AS: { main: '#2e8b57', depth: '#14532d', glow: '#a7f3d0' },
		DL: { main: '#2563eb', depth: '#1e3a8a', glow: '#93c5fd' },
		UA: { main: '#f2c94c', depth: '#9a6b00', glow: '#fff1a8' },
		WN: { main: '#ffffff', depth: '#94a3b8', glow: '#ffffff' }
	};
	const data = $derived(buildStoryData(selection));
	const timeline = $derived(getStoryTimeline(data, metric));
	const normalizedSeries = $derived(timeline.map((point) => point.normalized));
	const maxValue = $derived(Math.max(120, Math.ceil(Math.max(...timeline.map((point) => point.normalized ?? 0)) / 20) * 20));
	const currentProgress = $derived(playing ? playbackProgress : timelineProgress);
	const graphProgress = $derived(graphProgressFromFlightProgress(currentProgress));
	const currentIndex = $derived(Math.round(graphProgress * (timeline.length - 1)));
	const current = $derived(timeline[currentIndex] ?? timeline[0]);
	const currentEvent = $derived(storyEvents.find((event) => event.id === current.baselineEventId) ?? storyEvents[0]);
	const currentEventMarker = $derived(storyEvents.find((event) => event.anchor === current.month));
	const tooltipStateLabel = $derived.by(() => {
		if (currentEventMarker) return currentEventMarker.label;
		if (currentProgress < flightPhases.graphBegins) return 'Pre-event context';
		if (currentProgress < flightPhases.graphEnds) return current.month < storyEvents[0].anchor ? 'Timeline comparison' : `Recovery after ${currentEvent.label}`;
		return 'Post-event context';
	});
	const tooltipComparisonLabel = $derived(current.normalized !== null && current.normalized < 95 ? 'Compared with: pre-event baseline' : `Baseline: ${currentEvent.baselineLabel} average`);
	const planePalette = $derived(planePalettes[selection]);
	const planeStyle = $derived(`--plane-main:${planePalette.main};--plane-depth:${planePalette.depth};--plane-glow:${planePalette.glow}`);

	const chart = { left: 78, top: 62, bottom: 318, height: 256 };
	const monthWidth = 18;
	const plotWidth = $derived(Math.max(960, (timeline.length - 1) * monthWidth));
	const chartRight = $derived(chart.left + plotWidth);
	const svgWidth = $derived(chartRight + 36);
	const dateTickIndexes = $derived(timeline.map((_, index) => index).filter((index) => index % 12 === 0 || index === timeline.length - 1));
	const x = (index: number) => chart.left + index * monthWidth;
	const y = (value: number) => chart.bottom - (value / maxValue) * chart.height;
	const date = (month: string) =>
		new Date(`${month}-02T12:00:00`).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
	const rawValue = (point: (typeof timeline)[number]) => {
		const value = point.raw[metric === 'cancellations' ? 'cancelled' : metric === 'records' ? 'flights' : metric === 'recovery' ? 'nonCancelled' : metric === 'cancellationRate' ? 'cancellationRate' : 'diversionRate'];
		return value === null ? 'No data' : `${value.toLocaleString(undefined, { maximumFractionDigits: 2 })}${storyMetrics[metric].unit === '%' ? '%' : ''}`;
	};

	const path = $derived(
		timeline
			.map((point, index) => {
				if (point.normalized === null) return '';
				const command = index && timeline[index - 1].normalized !== null ? 'L' : 'M';
				return `${command}${x(index)},${y(point.normalized)}`;
			})
			.filter(Boolean)
			.join(' ')
	);

	const eventMarkers = $derived(
		storyEvents.map((event) => ({
			...event,
			index: data.months.indexOf(event.anchor),
			x: x(data.months.indexOf(event.anchor))
		}))
	);

	const planeIndex = $derived(Math.round(graphProgressFromFlightProgress(playing ? playbackProgress : planeProgress) * (timeline.length - 1)));
	const planePoint = $derived(timeline[planeIndex] ?? timeline[0]);
	const planeX = $derived(x(planeIndex));
	const planeY = $derived(y(planePoint.normalized ?? 100));
	const planePrevious = $derived(timeline[Math.max(0, planeIndex - 1)] ?? planePoint);
	const planeNext = $derived(timeline[Math.min(timeline.length - 1, planeIndex + 1)] ?? planePoint);
	const angle = $derived(Math.atan2(y(planeNext.normalized ?? planePoint.normalized ?? 100) - y(planePrevious.normalized ?? planePoint.normalized ?? 100), x(Math.min(timeline.length - 1, planeIndex + 1)) - x(Math.max(0, planeIndex - 1))) * (180 / Math.PI));
	function togglePlayback() {
		if (reducedMotion) return;
		playing = !playing;
		if (playing && playbackProgress >= 1) playbackProgress = 0;
	}

	function stepStory(direction: -1 | 1) {
		seek(Math.max(0, Math.min(timeline.length - 1, currentIndex + direction)));
	}

	function scrubTo(progress: number) {
		seek(Math.max(0, Math.min(1, progress)) * Math.max(1, timeline.length - 1));
	}

	function inspectEvent(id: string) {
		const event = storyEvents.find((candidate) => candidate.id === id);
		if (!event) return;
		inspectedEvent = id;
		seek(data.months.indexOf(event.anchor));
		goToEvent(event.sectionId);
	}

	function adjustPlaybackRate(direction: -1 | 1) {
		playbackRate = Math.max(0.125, Math.min(8, playbackRate * (direction === 1 ? 2 : 0.5)));
	}

		function handleGesture(event: { name: string; x?: number; y?: number; delta?: number }): void {
		switch (event.name) {
			case 'tapPlane': togglePlayback(); break;
			case 'orbit': gestureOrbitX += event.x ?? 0; gestureOrbitY += event.y ?? 0; break;
			case 'zoom': gestureZoomDelta += event.delta ?? 0; break;
			case 'speedSlower': adjustPlaybackRate(-1); break;
			case 'speedFaster': adjustPlaybackRate(1); break;
			case 'scrub': scrubTo(currentProgress + (event.delta ?? 0) * 0.8); break;
			case 'tooltip': gestureTooltipRequest += 1; break;
			case 'rearView': resetSceneCamera(); break;
			case 'expand': if (!visualizationExpanded) setVisualizationExpanded(true); break;
			case 'collapse': if (visualizationExpanded) setVisualizationExpanded(false); break;
			case 'resetTimeline': resetStory(); break;
		}
	}
function toggleCameraMode() {
		cameraModeEnabled = !cameraModeEnabled;
	}

	function resetSceneCamera() {
		cameraResetRequest += 1;
	}

	function setVisualizationExpanded(expanded: boolean) {
		visualizationExpanded = expanded;
		document.body.style.overflow = expanded ? 'hidden' : '';
	}

	function toggleVisualizationExpanded() {
		setVisualizationExpanded(!visualizationExpanded);
	}

	function setThreeDPanePercent(value: number) {
		threeDPanePercent = Math.max(45, Math.min(85, value));
	}

	function resizePanesByKeyboard(event: KeyboardEvent) {
		if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
			event.preventDefault();
			setThreeDPanePercent(threeDPanePercent + (event.key === 'ArrowUp' ? -5 : 5));
		} else if (event.key === 'Home') {
			event.preventDefault();
			setThreeDPanePercent(45);
		} else if (event.key === 'End') {
			event.preventDefault();
			setThreeDPanePercent(85);
		}
	}

	function startPaneResize(event: PointerEvent) {
		if (!visualizationExpanded) return;
		const divider = event.currentTarget as HTMLElement;
		divider.setPointerCapture(event.pointerId);
		divider.dataset.resizeStartY = String(event.clientY);
		divider.dataset.resizeStartPercent = String(threeDPanePercent);
		divider.dataset.resizeHeight = String(divider.parentElement?.clientHeight || window.innerHeight);
	}

	function movePaneResize(event: PointerEvent) {
		const divider = event.currentTarget as HTMLElement;
		if (!divider.hasPointerCapture(event.pointerId)) return;
		const startY = Number(divider.dataset.resizeStartY);
		const startPercent = Number(divider.dataset.resizeStartPercent);
		const containerHeight = Math.max(1, Number(divider.dataset.resizeHeight));
		setThreeDPanePercent(startPercent + ((event.clientY - startY) / containerHeight) * 100);
	}

	function endPaneResize(event: PointerEvent) {
		const divider = event.currentTarget as HTMLElement;
		if (divider.hasPointerCapture(event.pointerId)) divider.releasePointerCapture(event.pointerId);
	}

	function resetPaneSplit() {
		setThreeDPanePercent(60);
	}

	function resetStory() {
		playing = false;
		playbackProgress = 0;
		timelineProgress = 0;
		planeProgress = 0;
		selection = 'AA';
		metric = 'recovery';
		playbackRate = 1;
		inspectedEvent = null;
		lastFrame = 0;
		if (chartScroller) chartScroller.scrollLeft = 0;
	}

	const actionHandlers: StoryActionHandlers = {
		togglePlayback,
		stepStory,
		scrubTo,
		inspectEvent,
		adjustPlaybackRate,
		resetStory,
		toggleCameraMode
	};

	function dispatch(action: StoryAction) {
		dispatchStoryAction(action, actionHandlers);
	}

	function alignChartToPlane(index: number) {
		if (!chartScroller) return;
		const target = x(index) - chartScroller.clientWidth / 2;
		chartScroller.scrollLeft = Math.max(0, target);
	}

	function scrollToPlane(index: number) {
		requestAnimationFrame(() => alignChartToPlane(index));
	}

	function seek(index: number) {
		playing = false;
		const clampedIndex = Math.max(0, Math.min(timeline.length - 1, Math.round(index)));
		const graphPosition = clampedIndex / Math.max(1, timeline.length - 1);
		const flightPosition = flightProgressFromGraphProgress(graphPosition);
		timelineProgress = flightPosition;
		playbackProgress = flightPosition;
		planeProgress = flightPosition;
		scrollToPlane(clampedIndex);
	}

	function goToEvent(id: string) {
		const target = document.getElementById(id);
		if (target) target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
	}

	function animate(timestamp: number) {
		animationFrame = undefined;
		if (playing) {
			if (!lastFrame) lastFrame = timestamp;
			playbackProgress = Math.min(1, playbackProgress + ((timestamp - lastFrame) * playbackRate) / (flightTiming.totalSeconds * 1000));
			timelineProgress = playbackProgress;
			planeProgress = playbackProgress;
			alignChartToPlane(Math.round(playbackProgress * (timeline.length - 1)));
			lastFrame = timestamp;
			if (playbackProgress >= 1) playing = false;
		} else {
			lastFrame = timestamp;
		}
		if (!reducedMotion) animationFrame = requestAnimationFrame(animate);
	}

	function startAnimation() {
		if (!reducedMotion && animationFrame === undefined) animationFrame = requestAnimationFrame(animate);
	}

	onMount(() => {
		const storyMonth = new URLSearchParams(window.location.search).get('storyMonth');
		if (storyMonth) {
			const targetIndex = data.months.indexOf(storyMonth);
			if (targetIndex >= 0) seek(targetIndex);
		}
		const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
		const onKeydown = (event: KeyboardEvent) => {
			if (event.key === 'Escape' && visualizationExpanded) setVisualizationExpanded(false);
		};
		const onMotionChange = () => {
			reducedMotion = motionQuery.matches;
			if (reducedMotion) {
				playing = false;
				if (animationFrame !== undefined) cancelAnimationFrame(animationFrame);
				animationFrame = undefined;
			} else {
				startAnimation();
			}
		};
		onMotionChange();
		motionQuery.addEventListener('change', onMotionChange);
		window.addEventListener('keydown', onKeydown);
		startAnimation();
		return () => {
			if (animationFrame !== undefined) cancelAnimationFrame(animationFrame);
			animationFrame = undefined;
			motionQuery.removeEventListener('change', onMotionChange);
			window.removeEventListener('keydown', onKeydown);
			document.body.style.overflow = '';
		};
	});
</script>

<section bind:this={section} id="story-mode-chart" class="story-mode-stage" aria-label="Continuous airline disruption timeline">
	<div class="story-mode-sticky">
		<div class="story-mode-heading">
			<div>
				<p class="eyebrow">STORY MODE / 2000–2025</p>
				<h3>One timeline. Four disruptions. Uneven recovery.</h3>
				<p>
					Explore {storyMetrics[metric].label.toLowerCase()} for {storyAirlineNames[selection]}.
					Each event’s pre-event reference equals 100%.
				</p>
			</div>
			<div class="story-mode-readout" aria-live="polite">
				<strong>{date(current.month)}</strong>
				<span>{current.normalized === null ? 'No comparable data' : `${current.normalized.toFixed(1)}% of baseline`}</span>
				<small>{rawValue(current)} raw · {currentEvent.label} baseline</small>
				<span class="plane-palette"><i style={`background:${planePalette.main}`}></i>{storyAirlineNames[selection]} aircraft palette</span>
			</div>
		</div>

		<p id="story-mode-explanation" class="story-mode-description">{storyMetrics[metric].description} Each event baseline equals 100%; scroll or use the controls to move through time.</p>
		<details class="story-mode-details">
			<summary>About view</summary>
			<p>Story Mode synchronizes the aircraft's position in the 3D scene with the selected measure and time point in the 2D timeline; the aircraft represents movement through the timeline, not a literal airport-to-airport route. The normalized value expresses the selected measure as a percentage of the relevant event baseline, where 100% is baseline, while the raw value shows the recorded count or rate behind that percentage.</p>
			<p>When Gesture input is enabled:</p>
			<ul class="gesture-description">
				<li><strong>Index tap:</strong> play/pause</li>
				<li><strong>Index drag:</strong> camera orbit</li>
				<li><strong>Thumb/index pinch:</strong> zoom</li>
				<li><strong>Two-finger movement:</strong> timeline scrubbing</li>
				<li><strong>Two-finger tap:</strong> tooltip review</li>
				<li><strong>Double tap with index finger on the left/right side:</strong> slower/faster playback</li>
				<li><strong>Three-finger tap:</strong> rear-view camera reset</li>
				<li><strong>Open palm:</strong> expand visualization</li>
				<li><strong>Closed fist:</strong> collapse visualization</li>
				<li><strong>Raised pinky:</strong> reset timeline</li>
			</ul>
			<p>Manual buttons remain available as a fallback.</p>
			<ul>
				<li><strong>Airline:</strong> Selects the airline or combined airline view represented by the aircraft and chart.</li>
				<li><strong>Measure:</strong> Selects the flight measure used by both synchronized visualizations.</li>
				<li><strong>Play/Pause timeline:</strong> Starts or pauses the animated timeline.</li>
				<li><strong>Previous:</strong> Moves one time step backward.</li>
				<li><strong>Next:</strong> Moves one time step forward.</li>
				<li><strong>Reset:</strong> Returns the story to its starting time.</li>
				<li><strong>Slower:</strong> Decreases the timeline playback speed.</li>
				<li><strong>Faster:</strong> Increases the timeline playback speed.</li>
				<li><strong>Rear view:</strong> Restores the default rear-facing 3D camera position.</li>
				<li><strong>Expand Story Mode / Collapse visualization:</strong> Opens or closes the visualization-focused full-screen layout; press Escape to leave expanded mode.</li>
				<li><strong>Timeline slider:</strong> Jumps directly to a month in the 2D timeline.</li>
				<li><strong>Event markers:</strong> Selects a disruption chapter to inspect its position in the timeline.</li>
				<li><strong>Resizable divider:</strong> Drag the boundary between the 3D and 2D views to change their relative heights; double-click it to restore the default split.</li>
				<li><strong>3D camera:</strong> Drag to orbit around the scene and scroll to zoom.</li>
				<li><strong>Aircraft tooltip:</strong> Hover over the plane to see the date, event state, selected metric, normalized value, raw value, and comparison baseline; it also appears when the timeline is paused at an event.</li>
			</ul>
		</details>
		<div class="story-mode-guide-actions"><button type="button" class="story-mode-guide-toggle" onclick={toggleVisualizationExpanded} aria-expanded={visualizationExpanded} aria-controls="story-mode-visualization">Expand Story Mode</button><button type="button" class="story-mode-guide-toggle gesture-guide-toggle" onclick={() => dispatch({ type: 'toggleCameraMode' })} aria-pressed={cameraModeEnabled}>Gesture input: {cameraModeEnabled ? 'On' : 'Off'}</button></div>
		<div id="story-mode-visualization" class="story-mode-visualization" class:expanded={visualizationExpanded} aria-label="Synchronized 3D and 2D Story Mode visualizations">
			<div class="visualization-focus-toolbar">
				<div>
					<strong>Story Mode visualization</strong>
					<span>{date(current.month)} · {storyMetrics[metric].label}</span>
				</div>
			</div>
			<GestureInput enabled={cameraModeEnabled} onGesture={handleGesture} />
			<div class="visualization-resize-area" style={`--three-d-pane:${threeDPanePercent}%`}>
			<div class="visualization-focus-upper">
				<div class="visualization-focus-controls" aria-label="Story Mode controls">
					<div class="manual-control-group">
					<label>Airline<select bind:value={selection}>
						<option value="ALL">Primary five airlines</option>
						{#each storyAirlines as airline}<option value={airline}>{storyAirlineNames[airline]}</option>{/each}
					</select></label>
					<label>Measure<select bind:value={metric}>
						{#each Object.entries(storyMetrics) as [key, definition]}
							<option value={key}>{definition.label}</option>
						{/each}
					</select></label></div>
	<div class="gesture-control-group">
	<button type="button" onclick={() => dispatch({ type: 'togglePlayback' })} aria-pressed={playing}>{playing ? 'Pause' : 'Play'} timeline</button>
					<button type="button" onclick={() => dispatch({ type: 'stepStory', direction: -1 })}>Previous</button>
					<button type="button" onclick={() => dispatch({ type: 'stepStory', direction: 1 })}>Next</button>
					<button type="button" onclick={() => dispatch({ type: 'resetStory' })}>Reset</button>
					<div class="visualization-focus-speed">
						<button type="button" onclick={() => dispatch({ type: 'adjustPlaybackRate', direction: -1 })} disabled={playbackRate === 0.125} aria-label="Halve timeline speed">Slower</button>
						<span class="playback-rate" aria-live="polite">{playbackRate}×</span>
						<button type="button" onclick={() => dispatch({ type: 'adjustPlaybackRate', direction: 1 })} disabled={playbackRate === 8} aria-label="Double timeline speed">Faster</button>
					</div>
					{#if visualizationExpanded}<button type="button" onclick={() => dispatch({ type: 'toggleCameraMode' })} aria-pressed={cameraModeEnabled}>Gesture input: {cameraModeEnabled ? 'On' : 'Off'}</button>{/if}
					<button type="button" onclick={resetSceneCamera}>Rear view</button>
					{#if visualizationExpanded}
						<button type="button" class="collapse-visualization-button" onclick={toggleVisualizationExpanded} aria-expanded={visualizationExpanded} aria-controls="story-mode-visualization">Collapse visualization</button>
					{/if}
					</div>
				</div>
				<FlightChaseScene
						progress={currentProgress}
						timelineLength={timeline.length}
						eventMarkers={eventMarkers}
						normalizedSeries={normalizedSeries}
						dateLabel={date(current.month)}
						eventLabel={currentEvent.label}
					metricLabel={storyMetrics[metric].label}
					normalizedValue={current.normalized}
					rawValueLabel={rawValue(current)}
					tooltipStateLabel={tooltipStateLabel}
					comparisonLabel={tooltipComparisonLabel}
					playing={playing}
					pausedAtEvent={!playing && eventMarkers.some((event) => event.index === currentIndex)}
					reducedMotion={reducedMotion}
						planeMain={planePalette.main}
					planeDepth={planePalette.depth}
					planeGlow={planePalette.glow}
					aircraftAsset={aircraftAssets[selection]}
					cameraResetRequest={cameraResetRequest}
					gestureOrbitX={gestureOrbitX}
					gestureOrbitY={gestureOrbitY}
					gestureZoomDelta={gestureZoomDelta}
					gestureTooltipRequest={gestureTooltipRequest}
				/>
</div>
			<button type="button" class="visualization-pane-divider" role="separator" aria-label="Resize 3D and 2D visualization panes" aria-valuemin="45" aria-valuemax="85" aria-valuenow={threeDPanePercent} aria-valuetext={`${threeDPanePercent}% 3D pane, ${100 - threeDPanePercent}% 2D pane`} onpointerdown={startPaneResize} onpointermove={movePaneResize} onpointerup={endPaneResize} onpointercancel={endPaneResize} onkeydown={resizePanesByKeyboard} ondblclick={resetPaneSplit}>
				<span aria-hidden="true"></span>
			</button>

			<div bind:this={chartScroller} class="story-mode-chart-wrap">
			<svg viewBox={`0 0 ${svgWidth} 390`} width={svgWidth} role="img" aria-describedby="story-mode-explanation" aria-label={`${storyMetrics[metric].label} timeline with event markers`}>
				<defs>
					<linearGradient id="chart-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#142f42" /><stop offset="100%" stop-color="#244d5a" /></linearGradient>
					<linearGradient id="line-sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#087e7a" /><stop offset="50%" stop-color="#173e4c" /><stop offset="100%" stop-color="#0b6f77" /></linearGradient>
					<linearGradient id="event-wall-gradient" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#d49b5a" stop-opacity=".05" /><stop offset="50%" stop-color="#d49b5a" stop-opacity=".25" /><stop offset="100%" stop-color="#d49b5a" stop-opacity=".05" /></linearGradient>
					<linearGradient id="plane-body" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fff8df" /><stop offset="45%" stop-color="#f0c47a" /><stop offset="100%" stop-color="#a66d35" /></linearGradient>
					<filter id="soft-glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
					<filter id="plane-glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="7" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
				</defs>
				{#each eventMarkers as event}
					<rect x={event.x - 28} y={chart.top} width="56" height={chart.height} class="event-wall" />
				{/each}
				{#each [0, 50, 100, 150, 200] as tick}
					{#if tick <= maxValue}<line x1={chart.left} x2={chartRight} y1={y(tick)} y2={y(tick)} class="grid" /><text x={chart.left - 12} y={y(tick) + 4} text-anchor="end" class="axis-tick">{tick}%</text>{/if}
				{/each}
				<rect x={chart.left} y={y(100) - 5} width={plotWidth} height="10" class="baseline-platform" />
				<line x1={chart.left} x2={chartRight} y1={y(100) + 6} y2={y(100) + 6} class="baseline-shadow" />
				<line x1={chart.left} x2={chartRight} y1={y(100)} y2={y(100)} class="baseline" />
				<text x={chart.left} y={y(maxValue) - 12} class="axis-title">Normalized index (event baseline = 100%)</text>
				<path d={path} class="story-line-shadow" transform="translate(0 12)" />
				<path d={path} class="story-line-depth" transform="translate(0 6)" />
				<path d={path} class="story-line-glow" />
				<path d={path} class="story-line" />
				<path d={path} class="story-line-highlight" transform="translate(0 -1)" />
				{#each eventMarkers as event, index}
					<line x1={event.x} x2={event.x} y1={chart.top} y2={chart.bottom} class="event-line" />
					<text x={event.x} y={index % 2 === 0 ? 28 : 45} text-anchor="middle" class="event-label">{event.label}</text>
				{/each}
				<line x1={Math.max(chart.left, planeX - 62)} x2={planeX - 20} y1={planeY} y2={planeY} class="contrail" />
				<circle cx={planeX} cy={planeY} r="15" class="plane-aura" style={`--plane-glow:${planePalette.glow}`} />
				<g transform={`translate(${planeX} ${planeY + 8}) rotate(${angle}) scale(2.1 1.55)`} class="plane-shadow" aria-hidden="true">
					<path d="M-31 1 C-20 0 -8 0 8 0 L27 -3 L15 3 C3 4 -16 4 -31 2 Z" /><path d="M-4 1 L-17 14 L-11 11 L4 2 Z" /><path d="M-17 1 L-25 -8 L-21 -6 L-12 1 Z" /><path d="M-20 1 L-23 -12 L-19 -8 L-14 1 Z" /><ellipse cx="-7" cy="4" rx="3.2" ry="1.4" /><ellipse cx="1" cy="3" rx="3.2" ry="1.4" />
				</g>
				<g transform={`translate(${planeX} ${planeY + 4}) rotate(${angle}) scale(2.1 1.55)`} class="plane-depth" style={planeStyle} aria-hidden="true">
					<path d="M-31 1 C-20 0 -8 0 8 0 L27 -3 L15 3 C3 4 -16 4 -31 2 Z" />
					<path d="M-4 1 L-17 14 L-11 11 L4 2 Z" />
					<path d="M-17 1 L-25 -8 L-21 -6 L-12 1 Z" /><path d="M-20 1 L-23 -12 L-19 -8 L-14 1 Z" /><ellipse cx="-7" cy="4" rx="3.2" ry="1.4" /><ellipse cx="1" cy="3" rx="3.2" ry="1.4" />
				</g>
				<g transform={`translate(${planeX} ${planeY}) rotate(${angle}) scale(2.1 1.55)`} class="plane" style={planeStyle} aria-hidden="true">
					<path d="M-31 1 C-20 0 -8 0 8 0 L27 -3 L15 3 C3 4 -16 4 -31 2 Z" /><path d="M-4 1 L-17 14 L-11 11 L4 2 Z" /><path d="M-17 1 L-25 -8 L-21 -6 L-12 1 Z" /><path d="M-20 1 L-23 -12 L-19 -8 L-14 1 Z" /><ellipse cx="-7" cy="4" rx="3.2" ry="1.4" /><ellipse cx="1" cy="3" rx="3.2" ry="1.4" />
				</g>
				<circle cx={planeX} cy={planeY} r="5" class="plane-point" />
				{#each dateTickIndexes as index}<text x={x(index)} y="350" text-anchor="middle" class="axis-date">{date(timeline[index].month)}</text>{/each}
			</svg>
			</div>
			</div>
			<label class="timeline-slider">Timeline position
				<input type="range" min="0" max={timeline.length - 1} value={currentIndex} aria-label="Choose a month in the timeline" aria-valuetext={`${date(current.month)}: ${current.normalized === null ? 'no comparable data' : `${current.normalized.toFixed(1)}% of baseline`}`} oninput={(event) => dispatch({ type: 'scrubTo', progress: Number((event.currentTarget as HTMLInputElement).value) / Math.max(1, timeline.length - 1) })} />
			</label>
		</div>

		<div class="story-mode-events" aria-label="Disruption chapters">
			{#each eventMarkers as event}
				<div class="story-event-card">
					<button type="button" class:inspected={inspectedEvent === event.id} onclick={() => dispatch({ type: 'inspectEvent', eventId: event.id })}>
						<strong>{event.label}</strong><span>{date(event.anchor)} · {event.baselineLabel}</span>
						<small>{event.shortClaim}</small>
					</button>
					<a href={resolve(eventSpatialPaths[event.id] as any)}>Open spatial evidence →</a>
				</div>
			{/each}
		</div>
	</div>
</section>

<style>
	/* svelte-ignore css_unused_selector */
	.story-mode-stage{height:300vh;position:relative}.story-mode-sticky{position:sticky;top:76px;min-height:calc(100vh - 76px);display:flex;flex-direction:column;justify-content:center;padding:38px 0 44px}.story-mode-heading{display:flex;justify-content:space-between;align-items:end;gap:24px}.story-mode-heading h3{font:clamp(30px,4vw,52px)/1.05 Georgia,serif;font-weight:400;letter-spacing:-1px;margin:12px 0}.story-mode-heading p:not(.eyebrow){max-width:700px;color:#5a6e70;line-height:1.7}.story-mode-readout{min-width:190px;border-top:2px solid #177b74;padding-top:10px;text-align:right}.story-mode-readout strong{display:block;font:28px Georgia,serif;font-weight:400}.story-mode-readout span,.story-mode-readout small{display:block;color:#627371;margin-top:5px}.story-mode-readout small{font-size:11px}.plane-palette{display:flex;align-items:center;justify-content:flex-end;gap:5px;color:#627371;font-size:10px;margin-top:6px}.plane-palette i{display:inline-block;width:9px;height:9px;border-radius:50%;border:1px solid rgba(23,62,76,.35)}.story-mode-controls{display:flex;align-items:end;gap:14px;flex-wrap:wrap;margin:22px 0 5px}.story-mode-controls label{display:grid;gap:5px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:#627371}.story-mode-controls select{min-width:190px;padding:9px 10px;border:1px solid #cbd6cd;background:#fff;color:#203f4b;font:14px Arial}.playback-controls{display:flex;gap:8px}.playback-controls button,.story-mode-events button{border:1px solid #b8c9be;background:#fff;color:#203f4b;padding:10px 12px;cursor:pointer}.playback-controls button:hover,.story-mode-events button:hover{border-color:#177b74;background:#e7eee5}.story-mode-description{font-size:12px;color:#71817e;margin:0 0 8px}.story-mode-details{margin:0 0 12px;padding:12px 16px;border:1px solid rgba(23,62,76,.24);border-radius:10px;background:rgba(225,243,245,.64);color:#173e4c}.story-mode-details summary{padding:2px 0;color:#104f65;font-size:clamp(20px,2.2vw,28px);font-weight:800;line-height:1.2;cursor:pointer}.story-mode-details p{max-width:1000px;margin:14px 0 10px;color:#315f6d;font-size:14px;line-height:1.6}.story-mode-details ul{display:grid;gap:7px;margin:0;padding:0 0 2px 22px;color:#315f6d;font-size:14px;line-height:1.45}.story-mode-details li::marker{color:#177b74}.story-mode-details strong{color:#173e4c}.story-mode-guide-actions{display:flex;justify-content:flex-end;gap:8px;margin:0 0 12px}.story-mode-guide-toggle{display:block;margin:0;border:1px solid #177b74;border-radius:4px;padding:9px 14px;background:#70bad5;color:#062b3d;font:700 14px Arial;cursor:pointer}.story-mode-guide-toggle:hover{background:#62aecc}.story-mode-guide-toggle:focus-visible{outline:3px solid #d49b5a;outline-offset:2px}.timeline-slider{display:grid;gap:4px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:#627371;margin:0 0 8px}.timeline-slider input{width:100%;accent-color:#177b74}.playback-controls button:focus-visible,.story-mode-events button:focus-visible,.story-mode-controls select:focus-visible,.timeline-slider input:focus-visible{outline:3px solid #d49b5a;outline-offset:2px}.story-mode-chart-wrap{min-width:0;width:100%;max-width:100%;overflow-x:auto;overflow-y:hidden;background-image:linear-gradient(rgba(247,250,249,.72),rgba(247,250,249,.78)),url("/sky-wallpaper.jpg");background-size:130% 130%;background-position:0% 50%;border:1px solid #d5ddd3;padding:12px 12px 0;animation:sky-shift 28s linear infinite alternate}.story-mode-chart-wrap svg{display:block;width:auto;max-width:none;height:auto;overflow:visible}.story-mode-chart-wrap{scrollbar-color:#177b74 rgba(255,255,255,.25);scrollbar-width:thin}@keyframes sky-shift{from{background-position:0% 50%}to{background-position:100% 50%}}.grid{stroke:#173e4c;stroke-width:1;opacity:.14}.axis-tick{fill:#173e4c;font-weight:600}.baseline-platform{fill:#173e4c;opacity:.08}.baseline-shadow{stroke:#8ce4d2;stroke-width:10;opacity:.1;filter:url(#soft-glow)}.baseline{stroke:#8ce4d2;stroke-dasharray:5 5;stroke-width:1.5;opacity:.8}.story-line-shadow{fill:none;stroke:#173e4c;stroke-width:9;opacity:.18}.story-line-depth{fill:none;stroke:#0b6f77;stroke-width:7;opacity:.42}.story-line-glow{fill:none;stroke:#087e7a;stroke-width:9;opacity:.14;filter:url(#soft-glow)}.story-line{fill:none;stroke:url(#line-sheen);stroke-width:5;filter:url(#soft-glow)}.story-line-highlight{fill:none;stroke:#fff;stroke-width:1;opacity:.55}.event-wall{fill:url(#event-wall-gradient);stroke:#d49b5a;stroke-width:1;opacity:.8}.event-line{stroke:#f0c47a;stroke-dasharray:3 4;stroke-width:1.5}.event-label{font-size:12px;fill:#173e4c;font-weight:700}.axis-title{font-size:12px;fill:#173e4c;font-weight:600}.axis-date{fill:#173e4c;font-weight:600}.plane-aura{fill:var(--plane-glow);opacity:.3;filter:url(#plane-glow)}.plane-shadow{fill:#173e4c;opacity:.22;filter:url(#soft-glow)}.plane-depth{fill:var(--plane-depth);stroke:#173e4c;stroke-width:1}.contrail{stroke:#f0c47a;stroke-width:2;stroke-linecap:round;opacity:.65;stroke-dasharray:2 7}.plane{fill:var(--plane-main);stroke:#173e4c;stroke-width:1.2;filter:url(#plane-glow)}.plane-point{fill:var(--plane-glow);stroke:#fff;stroke-width:2}.story-mode-events{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}.story-mode-events button{text-align:left;display:grid;gap:5px}.story-event-card{display:grid;gap:7px}.story-event-card>a{font-size:11px;color:#177b74;text-decoration:none}.story-event-card>a:hover{text-decoration:underline}.story-mode-events strong{font:18px Georgia,serif;font-weight:400}.story-mode-events span{font-size:11px;color:#627371;font-style:normal;line-height:1.4}@media(max-width:700px){.story-mode-stage{height:250vh}.story-mode-sticky{padding:25px 0}.story-mode-heading{display:block}.story-mode-readout{text-align:left;margin-top:18px}.story-mode-controls{display:grid;grid-template-columns:1fr 1fr}.story-mode-controls select{min-width:0;width:100%}.playback-controls{grid-column:1/-1}.story-mode-chart-wrap{overflow-x:auto}.story-mode-chart-wrap svg{min-width:760px}.story-mode-events{grid-template-columns:1fr 1fr}.story-mode-events strong{font-size:15px}}@media(prefers-reduced-motion:reduce){.story-mode-chart-wrap{animation:none}.story-mode-stage{height:auto}.story-mode-sticky{position:relative}.story-mode-events button{scroll-behavior:auto}}
 	.flight-scene{position:relative;overflow:hidden;margin:16px 0 10px;border:1px solid #b8cfc7;background:#d9edf0;box-shadow:0 12px 28px rgba(23,62,76,.12)}.flight-scene.disrupted{box-shadow:0 12px 28px rgba(166,93,58,.18)}.flight-scene svg{display:block;width:100%;height:auto}.flight-scene-hud{position:absolute;z-index:1;top:14px;left:16px;display:grid;gap:3px;color:#173e4c;text-shadow:0 1px rgba(255,255,255,.7)}.flight-scene-hud span{font-size:10px;letter-spacing:1.4px;font-weight:700}.flight-scene-hud strong{font:20px Georgia,serif;font-weight:400}.flight-scene-hud small{font-size:11px}.flight-scene-caption{position:absolute;right:16px;bottom:10px;max-width:280px;margin:0;color:#173e4c;font-size:10px;line-height:1.45;text-align:right;text-shadow:0 1px rgba(255,255,255,.7)}.scene-clouds{fill:#fff;opacity:.58;animation:cloud-drift 32s linear infinite alternate}.scene-buildings{fill:#557567;opacity:.78}.scene-plane-shadow{fill:#173e4c;opacity:.28;filter:url(#scene-glow)}.scene-plane-wing,.scene-plane-body,.scene-plane-tail{fill:var(--plane-main);stroke:#173e4c;stroke-width:1}.scene-plane-body{fill:var(--plane-depth)}.scene-plane-window{fill:var(--plane-glow);stroke:#fff;stroke-width:1}.scene-plane-aura{fill:var(--plane-glow);opacity:.2;filter:url(#scene-glow)}@keyframes cloud-drift{from{transform:translateX(-8px)}to{transform:translateX(16px)}}@media(prefers-reduced-motion:reduce){.scene-clouds{animation:none}}@media(max-width:700px){.flight-scene-hud{top:10px;left:10px}.flight-scene-hud strong{font-size:16px}.flight-scene-caption{right:10px;bottom:7px;max-width:220px;font-size:9px}}
	.playback-controls{align-items:center}.playback-controls button:disabled{opacity:.45;cursor:default}.playback-rate{min-width:28px;text-align:center;font-size:12px;font-weight:700;color:#177b74}
	.visualization-expand-button{align-self:flex-start;margin:0 0 8px;border:1px solid #177b74;border-radius:3px;padding:9px 13px;background:#e7eee5;color:#173e4c;font:700 11px Arial;letter-spacing:.3px;cursor:pointer}
	.visualization-expand-button:hover{background:#d8e8dc}
	.visualization-expand-button:focus-visible,.visualization-focus-toolbar button:focus-visible{outline:3px solid #d49b5a;outline-offset:2px}
	.story-mode-visualization{position:relative;min-width:0}
	.visualization-focus-toolbar{display:none}
	.visualization-focus-upper{display:contents}
	.visualization-resize-area{display:contents}
	.visualization-pane-divider{display:none}
	.visualization-focus-controls{display:none}
	.story-mode-visualization.expanded{position:fixed;inset:0;z-index:1000;display:flex;flex-direction:column;gap:10px;padding:16px 20px 20px;background:#a9def5;overflow:hidden}
	.story-mode-visualization.expanded .visualization-focus-toolbar{display:flex;align-items:center;justify-content:space-between;flex:0 0 auto;gap:16px;color:#f7fbff}
	.visualization-focus-toolbar strong{display:block;font:20px Georgia,serif;font-weight:400}
	.visualization-focus-toolbar span{display:block;margin-top:4px;color:#aabbd1;font:12px Arial}
	.story-mode-visualization.expanded .visualization-resize-area{display:flex;flex:1 1 0;min-height:0;flex-direction:column}
	.story-mode-visualization.expanded .visualization-focus-upper{display:flex;flex:0 0 var(--three-d-pane);min-height:0;gap:12px}
	.story-mode-visualization.expanded .visualization-focus-controls{display:flex;flex:0 0 150px;flex-direction:column;gap:6px;min-width:0;overflow-y:auto;padding:10px 8px 10px 10px;background:transparent;border:1px solid transparent;border-radius:6px;box-shadow:none}
	.visualization-focus-controls label{display:grid;gap:4px;color:#e5faff;font:10px Arial;text-transform:uppercase;letter-spacing:.7px}
	.visualization-focus-controls select{width:100%;min-width:0;padding:7px 6px;border:1px solid #e8fbff;border-radius:3px;background:#7fc6df;color:#062b3d;font:11px Arial}
	.visualization-focus-controls button{width:100%;border:1px solid #e8fbff;border-radius:3px;padding:8px 6px;background:#7fc6df;color:#062b3d;font:700 10px Arial;cursor:pointer;box-shadow:0 1px 3px rgba(23,62,76,.22)}
	.visualization-focus-controls button:hover{background:#70bad5;border-color:#fff}
	.visualization-focus-controls button:disabled{cursor:default;opacity:.45}
	.manual-control-group{display:grid;gap:6px;padding-bottom:10px;border-bottom:1px solid rgba(23,62,76,.2)}.gesture-control-group{display:grid;gap:6px;padding-top:10px}.visualization-focus-controls .collapse-visualization-button{margin-top:auto;border-color:#f6d27d;background:#70bad5;color:#062b3d}
	.visualization-focus-controls .collapse-visualization-button:hover{background:#62aecc}
	.visualization-focus-speed{display:grid;grid-template-columns:1fr auto 1fr;gap:4px;align-items:center}
	.visualization-focus-speed button{padding:7px 3px}
	.visualization-focus-speed .playback-rate{color:#062b3d;font-size:10px;text-align:center}
	.story-mode-visualization.expanded :global(.flight-scene){flex:1 1 auto;min-width:0;min-height:0;margin:0;border-color:transparent;box-shadow:none}
	.story-mode-visualization.expanded :global(.flight-scene canvas){height:100%;min-height:0;aspect-ratio:auto}
	.story-mode-visualization.expanded :global(.flight-scene-fallback){height:100%;min-height:0}
	.story-mode-visualization.expanded .visualization-pane-divider{display:flex;flex:0 0 16px;align-items:center;justify-content:center;margin:4px 0;border:0;border-radius:4px;background:transparent;cursor:ns-resize;touch-action:none}
	.story-mode-visualization.expanded .visualization-pane-divider span{display:block;width:72px;height:5px;border-radius:999px;background:rgba(23,62,76,.42);box-shadow:0 0 0 1px rgba(255,255,255,.3)}
	.story-mode-visualization.expanded .visualization-pane-divider:hover span,.story-mode-visualization.expanded .visualization-pane-divider:focus-visible span{background:#177b74;box-shadow:0 0 0 2px rgba(255,255,255,.8)}
	.story-mode-visualization.expanded .timeline-slider{flex:0 0 auto;margin:0;padding:7px 10px;color:#173e4c;background:transparent;border-top:1px solid transparent;border-bottom:1px solid transparent;border-radius:4px}
	.story-mode-visualization.expanded .timeline-slider input{accent-color:#ffc857}
	.story-mode-visualization.expanded .story-mode-chart-wrap{flex:1 1 0;min-height:0;padding:6px 10px 0;border-color:transparent;background-image:linear-gradient(rgba(247,250,249,.72),rgba(247,250,249,.78)),url("/sky-wallpaper.jpg")}
	.story-mode-visualization.expanded .story-mode-chart-wrap svg{height:100%;min-height:0}
	@media(max-width:700px){.story-mode-visualization.expanded{padding:10px;gap:7px}.visualization-focus-toolbar strong{font-size:17px}.visualization-focus-toolbar span{font-size:10px}.story-mode-visualization.expanded .visualization-focus-upper{gap:7px}.story-mode-visualization.expanded .visualization-focus-controls{flex-basis:118px}.visualization-focus-controls button{font-size:9px;padding:7px 3px}.story-mode-visualization.expanded .visualization-pane-divider{flex-basis:14px}.story-mode-visualization.expanded .story-mode-chart-wrap{overflow-x:auto}.story-mode-visualization.expanded .story-mode-chart-wrap svg{height:100%;min-width:760px}}
	.axis-date{font-size:18px !important;font-weight:700}
	.story-mode-visualization{position:relative;display:flex;flex-direction:column;min-width:0;padding:12px;background:#a9def5;border-radius:6px}
	.story-mode-visualization .visualization-resize-area{display:flex;flex:0 0 800px;min-height:800px;flex-direction:column}
	.story-mode-visualization .visualization-focus-upper{display:flex;flex:0 0 var(--three-d-pane);min-height:0;gap:12px}
	.story-mode-visualization .visualization-focus-controls{display:flex;flex:0 0 150px;flex-direction:column;gap:6px;min-width:0;overflow-y:auto;padding:10px 8px 10px 10px;background:transparent;border:1px solid transparent;border-radius:6px;box-shadow:none}
	.story-mode-visualization .visualization-pane-divider{display:flex;flex:0 0 16px;align-items:center;justify-content:center;margin:4px 0;border:0;border-radius:4px;background:transparent;cursor:ns-resize;touch-action:none}
	.story-mode-visualization .visualization-pane-divider span{display:block;width:72px;height:5px;border-radius:999px;background:rgba(23,62,76,.42);box-shadow:0 0 0 1px rgba(255,255,255,.3)}
	.story-mode-visualization .visualization-pane-divider:hover span,.story-mode-visualization .visualization-pane-divider:focus-visible span{background:#177b74;box-shadow:0 0 0 2px rgba(255,255,255,.8)}
	.story-mode-visualization :global(.flight-scene){flex:1 1 auto;min-width:0;min-height:0;margin:0;border-color:transparent;box-shadow:none}
	.story-mode-visualization :global(.flight-scene canvas){height:100%;min-height:0;aspect-ratio:auto}
	.story-mode-visualization :global(.flight-scene-fallback){height:100%;min-height:0}
	.story-mode-visualization .story-mode-chart-wrap{flex:1 1 auto;min-height:300px;border-color:transparent}
	.story-mode-visualization .story-mode-chart-wrap svg{height:100%;min-height:0}
	.story-mode-visualization .timeline-slider{flex:0 0 auto;margin:8px 0 0;padding:7px 10px;color:#173e4c;background:transparent;border-top:1px solid transparent;border-bottom:1px solid transparent;border-radius:4px}
	.story-mode-visualization{width:100%;max-width:100%;box-sizing:border-box;margin-right:0}
	@media(max-width:700px){.story-mode-visualization{width:100%;padding:8px}.story-mode-visualization .visualization-resize-area{flex-basis:640px;min-height:640px}.story-mode-visualization .visualization-focus-upper{gap:7px}.story-mode-visualization .visualization-focus-controls{flex-basis:118px}.story-mode-visualization .visualization-pane-divider{flex-basis:14px}.visualization-focus-controls button{font-size:9px;padding:7px 3px}.story-mode-visualization .story-mode-chart-wrap{min-height:250px}}
</style>
