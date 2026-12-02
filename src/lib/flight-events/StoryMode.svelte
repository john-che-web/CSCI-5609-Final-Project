<script lang="ts">
	import { onMount } from 'svelte';
	import {
		buildStoryData,
		getStoryTimeline,
		storyAirlineNames,
		storyAirlines,
		storyEvents,
		storyMetrics,
		type StoryMetric,
		type StorySelection
	} from './storyMode';

	let section: HTMLElement;
	let chartScroller: HTMLElement;
	let timelineProgress = $state(0);
	let playbackProgress = $state(0);
	let planeProgress = $state(0);
	let playing = $state(false);
	let selection = $state<StorySelection>('AA');
	let metric = $state<StoryMetric>('recovery');
	let reducedMotion = $state(false);
	let lastFrame = 0;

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
	const maxValue = $derived(Math.max(120, Math.ceil(Math.max(...timeline.map((point) => point.normalized ?? 0)) / 20) * 20));
	const currentProgress = $derived(playing ? playbackProgress : timelineProgress);
	const currentIndex = $derived(Math.round(currentProgress * (timeline.length - 1)));
	const current = $derived(timeline[currentIndex] ?? timeline[0]);
	const currentEvent = $derived(storyEvents.find((event) => event.id === current.baselineEventId) ?? storyEvents[0]);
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

	const planeIndex = $derived(Math.round((playing ? playbackProgress : planeProgress) * (timeline.length - 1)));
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

	function resetPlayback() {
		playing = false;
		playbackProgress = 0;
		timelineProgress = 0;
		planeProgress = 0;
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
		timelineProgress = index / Math.max(1, timeline.length - 1);
		playbackProgress = timelineProgress;
		planeProgress = timelineProgress;
		scrollToPlane(index);
	}

	function goToEvent(id: string) {
		const target = document.getElementById(id);
		if (target) target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
	}

	function animate(timestamp: number) {
		if (playing) {
			if (!lastFrame) lastFrame = timestamp;
			playbackProgress = Math.min(1, playbackProgress + (timestamp - lastFrame) / 28000);
			timelineProgress = playbackProgress;
			planeProgress = playbackProgress;
			alignChartToPlane(Math.round(playbackProgress * (timeline.length - 1)));
			lastFrame = timestamp;
			if (playbackProgress >= 1) playing = false;
		} else {
			lastFrame = timestamp;
		}
		requestAnimationFrame(animate);
	}

	onMount(() => {
		const onScroll = () => {
			if (playing) playing = false;
		};
		const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
		const onMotionChange = () => {
			reducedMotion = motionQuery.matches;
			if (reducedMotion) playing = false;
		};
		onMotionChange();
		motionQuery.addEventListener('change', onMotionChange);
		if (!reducedMotion) requestAnimationFrame(animate);
		window.addEventListener('scroll', onScroll, { passive: true });
		window.addEventListener('resize', onScroll);
		return () => {
			window.removeEventListener('scroll', onScroll);
			window.removeEventListener('resize', onScroll);
			motionQuery.removeEventListener('change', onMotionChange);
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

		<div class="story-mode-controls" aria-label="Story Mode controls">
			<label>Airline<select bind:value={selection}>
				<option value="ALL">Primary five airlines</option>
				{#each storyAirlines as airline}<option value={airline}>{storyAirlineNames[airline]}</option>{/each}
			</select></label>
			<label>Measure<select bind:value={metric}>
				{#each Object.entries(storyMetrics) as [key, definition]}
					<option value={key}>{definition.label}</option>
				{/each}
			</select></label>
			<div class="playback-controls">
				<button type="button" onclick={togglePlayback} aria-pressed={playing}>{playing ? 'Pause' : 'Play'} timeline</button>
				<button type="button" onclick={resetPlayback}>Reset</button>
			</div>
		</div>
		<p id="story-mode-explanation" class="story-mode-description">{storyMetrics[metric].description} Values are normalized separately for each disruption: 100% is that event's baseline, not an industry-wide target. Scroll to move through time; playing the timeline pauses when you scroll.</p>
		<label class="timeline-slider">Timeline position
			<input type="range" min="0" max={timeline.length - 1} value={currentIndex} aria-label="Choose a month in the timeline" aria-valuetext={`${date(current.month)}: ${current.normalized === null ? 'no comparable data' : `${current.normalized.toFixed(1)}% of baseline`}`} oninput={(event) => seek(Number((event.currentTarget as HTMLInputElement).value))} />
		</label>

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

		<div class="story-mode-events" aria-label="Disruption chapters">
			{#each eventMarkers as event}
				<button type="button" onclick={() => { seek(event.index); goToEvent(event.id); }}>
					<strong>{event.label}</strong><span>{date(event.anchor)} · {event.baselineLabel}</span><em>Open spatial chapter →</em>
				</button>
			{/each}
		</div>
	</div>
</section>

<style>
	.story-mode-stage{height:300vh;position:relative}.story-mode-sticky{position:sticky;top:76px;min-height:calc(100vh - 76px);display:flex;flex-direction:column;justify-content:center;padding:38px 0 44px}.story-mode-heading{display:flex;justify-content:space-between;align-items:end;gap:24px}.story-mode-heading h3{font:clamp(30px,4vw,52px)/1.05 Georgia,serif;font-weight:400;letter-spacing:-1px;margin:12px 0}.story-mode-heading p:not(.eyebrow){max-width:700px;color:#5a6e70;line-height:1.7}.story-mode-readout{min-width:190px;border-top:2px solid #177b74;padding-top:10px;text-align:right}.story-mode-readout strong{display:block;font:28px Georgia,serif;font-weight:400}.story-mode-readout span,.story-mode-readout small{display:block;color:#627371;margin-top:5px}.story-mode-readout small{font-size:11px}.plane-palette{display:flex;align-items:center;justify-content:flex-end;gap:5px;color:#627371;font-size:10px;margin-top:6px}.plane-palette i{display:inline-block;width:9px;height:9px;border-radius:50%;border:1px solid rgba(23,62,76,.35)}.story-mode-controls{display:flex;align-items:end;gap:14px;flex-wrap:wrap;margin:22px 0 5px}.story-mode-controls label{display:grid;gap:5px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:#627371}.story-mode-controls select{min-width:190px;padding:9px 10px;border:1px solid #cbd6cd;background:#fff;color:#203f4b;font:14px Arial}.playback-controls{display:flex;gap:8px}.playback-controls button,.story-mode-events button{border:1px solid #b8c9be;background:#fff;color:#203f4b;padding:10px 12px;cursor:pointer}.playback-controls button:hover,.story-mode-events button:hover{border-color:#177b74;background:#e7eee5}.story-mode-description{font-size:12px;color:#71817e;margin:0 0 8px}.timeline-slider{display:grid;gap:4px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:#627371;margin:0 0 8px}.timeline-slider input{width:100%;accent-color:#177b74}.playback-controls button:focus-visible,.story-mode-events button:focus-visible,.story-mode-controls select:focus-visible,.timeline-slider input:focus-visible{outline:3px solid #d49b5a;outline-offset:2px}.story-mode-chart-wrap{min-width:0;width:100%;max-width:100%;overflow-x:auto;overflow-y:hidden;background-image:linear-gradient(rgba(247,250,249,.72),rgba(247,250,249,.78)),url("/sky-wallpaper.jpg");background-size:130% 130%;background-position:0% 50%;border:1px solid #d5ddd3;padding:12px 12px 0;animation:sky-shift 28s linear infinite alternate}.story-mode-chart-wrap svg{display:block;width:auto;max-width:none;height:auto;overflow:visible}.story-mode-chart-wrap{scrollbar-color:#177b74 rgba(255,255,255,.25);scrollbar-width:thin}@keyframes sky-shift{from{background-position:0% 50%}to{background-position:100% 50%}}.grid{stroke:#173e4c;stroke-width:1;opacity:.14}.axis-tick{fill:#173e4c;font-weight:600}.baseline-platform{fill:#173e4c;opacity:.08}.baseline-shadow{stroke:#8ce4d2;stroke-width:10;opacity:.1;filter:url(#soft-glow)}.baseline{stroke:#8ce4d2;stroke-dasharray:5 5;stroke-width:1.5;opacity:.8}.story-line-shadow{fill:none;stroke:#173e4c;stroke-width:9;opacity:.18}.story-line-depth{fill:none;stroke:#0b6f77;stroke-width:7;opacity:.42}.story-line-glow{fill:none;stroke:#087e7a;stroke-width:9;opacity:.14;filter:url(#soft-glow)}.story-line{fill:none;stroke:url(#line-sheen);stroke-width:3.5;filter:url(#soft-glow)}.story-line-highlight{fill:none;stroke:#fff;stroke-width:1;opacity:.55}.event-wall{fill:url(#event-wall-gradient);stroke:#d49b5a;stroke-width:1;opacity:.8}.event-line{stroke:#f0c47a;stroke-dasharray:3 4;stroke-width:1.5}.event-label{font-size:12px;fill:#173e4c;font-weight:700}.axis-title{font-size:12px;fill:#173e4c;font-weight:600}.axis-date{fill:#173e4c;font-weight:600}.plane-aura{fill:var(--plane-glow);opacity:.3;filter:url(#plane-glow)}.plane-shadow{fill:#173e4c;opacity:.22;filter:url(#soft-glow)}.plane-depth{fill:var(--plane-depth);stroke:#173e4c;stroke-width:1}.contrail{stroke:#f0c47a;stroke-width:2;stroke-linecap:round;opacity:.65;stroke-dasharray:2 7}.plane{fill:var(--plane-main);stroke:#173e4c;stroke-width:1.2;filter:url(#plane-glow)}.plane-point{fill:var(--plane-glow);stroke:#fff;stroke-width:2}.story-mode-events{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}.story-mode-events button{text-align:left;display:grid;gap:5px}.story-mode-events strong{font:18px Georgia,serif;font-weight:400}.story-mode-events span,.story-mode-events em{font-size:11px;color:#627371;font-style:normal;line-height:1.4}.story-mode-events em{color:#177b74}@media(max-width:700px){.story-mode-stage{height:250vh}.story-mode-sticky{padding:25px 0}.story-mode-heading{display:block}.story-mode-readout{text-align:left;margin-top:18px}.story-mode-controls{display:grid;grid-template-columns:1fr 1fr}.story-mode-controls select{min-width:0;width:100%}.playback-controls{grid-column:1/-1}.story-mode-chart-wrap{overflow-x:auto}.story-mode-chart-wrap svg{min-width:760px}.story-mode-events{grid-template-columns:1fr 1fr}.story-mode-events strong{font-size:15px}}@media(prefers-reduced-motion:reduce){.story-mode-chart-wrap{animation:none}.story-mode-stage{height:auto}.story-mode-sticky{position:relative}.story-mode-events button{scroll-behavior:auto}}
</style>
