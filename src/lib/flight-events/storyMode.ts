import source from '../../../data-preprocess/processed_data/explore_browser.json';

export const storyAirlines = ['AA', 'AS', 'DL', 'UA', 'WN'] as const;
export type StoryAirline = (typeof storyAirlines)[number];
export type StorySelection = StoryAirline | 'ALL';

export type StoryMetric =
	| 'cancellationRate'
	| 'cancellations'
	| 'records'
	| 'recovery'
	| 'diversionRate';

export const storyAirlineNames: Record<StorySelection, string> = {
	ALL: 'Primary five airlines',
	AA: 'American',
	AS: 'Alaska',
	DL: 'Delta',
	UA: 'United',
	WN: 'Southwest'
};

export const storyMetrics: Record<StoryMetric, { label: string; unit: string; description: string }> = {
	cancellationRate: {
		label: 'Cancellation intensity',
		unit: '%',
		description: 'Cancelled records as a share of all recorded flights.'
	},
	cancellations: {
		label: 'Absolute cancellations',
		unit: 'flights',
		description: 'The number of records marked as cancelled.'
	},
	records: {
		label: 'Total recorded flight volume',
		unit: 'flights',
		description: 'All recorded flights, including cancellations.'
	},
	recovery: {
		label: 'Relative flight-volume recovery',
		unit: '%',
		description: 'Non-cancelled records relative to the selected event baseline.'
	},
	diversionRate: {
		label: 'Diversion intensity',
		unit: '%',
		description: 'Diverted records as a share of all recorded flights.'
	}
};

export const flightTiming = {
	departureSeconds: 5,
	ascentSeconds: 3,
	graphSeconds: 90,
	descentSeconds: 4,
	arrivalSeconds: 5,
	totalSeconds: 107
} as const;

export const flightPhases = {
	departureEnd: flightTiming.departureSeconds / flightTiming.totalSeconds,
	graphBegins: (flightTiming.departureSeconds + flightTiming.ascentSeconds) / flightTiming.totalSeconds,
	graphEnds: (flightTiming.departureSeconds + flightTiming.ascentSeconds + flightTiming.graphSeconds) / flightTiming.totalSeconds,
	descentEnd: (flightTiming.departureSeconds + flightTiming.ascentSeconds + flightTiming.graphSeconds + flightTiming.descentSeconds) / flightTiming.totalSeconds,
	arrivalEnd: 1
} as const;

export function graphProgressFromFlightProgress(progress: number): number {
	const clamped = Math.max(0, Math.min(1, progress));
	return Math.max(0, Math.min(1, (clamped - flightPhases.graphBegins) / (flightPhases.graphEnds - flightPhases.graphBegins)));
}

export function flightProgressFromGraphProgress(progress: number): number {
	const clamped = Math.max(0, Math.min(1, progress));
	return flightPhases.graphBegins + clamped * (flightPhases.graphEnds - flightPhases.graphBegins);
}

export const storyEvents = [
	{
		id: 'september11',
		sectionId: 'september11',
		label: '9/11 attacks',
		shortClaim: 'Grounding was national; reopening was uneven.',
		anchor: '2001-09',
		baselineMonths: ['2001-06', '2001-07', '2001-08'],
		baselineLabel: 'Average of June–August 2001'
	},
	{
		id: 'financial-crisis',
		sectionId: 'financial',
		label: 'Financial crisis',
		shortClaim: 'Service contracted more gradually than it failed.',
		anchor: '2008-09',
		baselineMonths: Array.from({ length: 12 }, (_, index) => `2006-${String(index + 1).padStart(2, '0')}`),
		baselineLabel: 'Full-year 2006 average'
	},
	{
		id: 'covid',
		sectionId: 'covid',
		label: 'COVID-19',
		shortClaim: 'The network collapsed everywhere, then returned unevenly.',
		anchor: '2020-03',
		baselineMonths: ['2019-12', '2020-01', '2020-02'],
		baselineLabel: 'Average of December 2019–February 2020'
	},
	{
		id: 'crowdstrike',
		sectionId: 'crowdstrike',
		label: 'CrowdStrike outage',
		shortClaim: 'One outage exposed different airport vulnerabilities.',
		anchor: '2024-07',
		baselineMonths: ['2024-04', '2024-05', '2024-06'],
		baselineLabel: 'Average of April–June 2024'
	}
] as const;

type SourceRow = (typeof source.rows)[number];

export interface StoryRawValues {
	flights: number;
	cancelled: number;
	diverted: number;
	nonCancelled: number;
	cancellationRate: number | null;
	diversionRate: number | null;
}

export interface StoryMetricValues {
	cancellationRate: number | null;
	cancellations: number | null;
	records: number | null;
	recovery: number | null;
	diversionRate: number | null;
}

export interface StoryPoint {
	month: string;
	raw: StoryRawValues;
}

export interface StoryBaseline {
	eventId: (typeof storyEvents)[number]['id'];
	label: string;
	months: readonly string[];
	raw: StoryRawValues;
}

export interface StoryEventSeries {
	event: (typeof storyEvents)[number];
	baseline: StoryBaseline;
	points: Array<StoryPoint & { normalized: StoryMetricValues }>;
}

export interface StoryData {
	selection: StorySelection;
	months: readonly string[];
	timeline: StoryPoint[];
	events: StoryEventSeries[];
}

function rowsFor(month: string, selection: StorySelection): SourceRow[] {
	return source.rows.filter(
		(row) => row.month === month && (selection === 'ALL' ? storyAirlines.includes(row.code as StoryAirline) : row.code === selection)
	);
}

function aggregate(rows: SourceRow[]): StoryRawValues {
	const flights = rows.reduce((sum, row) => sum + row.flights, 0);
	const cancelled = rows.reduce((sum, row) => sum + row.cancelled, 0);
	const diverted = rows.reduce((sum, row) => sum + row.diverted, 0);
	const nonCancelled = flights - cancelled;

	return {
		flights,
		cancelled,
		diverted,
		nonCancelled,
		cancellationRate: flights ? (cancelled / flights) * 100 : null,
		diversionRate: flights ? (diverted / flights) * 100 : null
	};
}

function average(values: number[]): number {
	return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
}

function averageRaw(points: StoryPoint[]): StoryRawValues {
	return {
		flights: average(points.map((point) => point.raw.flights)),
		cancelled: average(points.map((point) => point.raw.cancelled)),
		diverted: average(points.map((point) => point.raw.diverted)),
		nonCancelled: average(points.map((point) => point.raw.nonCancelled)),
		cancellationRate: average(points.flatMap((point) => (point.raw.cancellationRate === null ? [] : [point.raw.cancellationRate]))),
		diversionRate: average(points.flatMap((point) => (point.raw.diversionRate === null ? [] : [point.raw.diversionRate])))
	};
}

function metricValues(raw: StoryRawValues): StoryMetricValues {
	return {
		cancellationRate: raw.cancellationRate,
		cancellations: raw.cancelled,
		records: raw.flights,
		recovery: raw.nonCancelled,
		diversionRate: raw.diversionRate
	};
}

function normalize(raw: StoryRawValues, baseline: StoryRawValues): StoryMetricValues {
	const current = metricValues(raw);
	const reference = metricValues(baseline);
	const normalized = {} as StoryMetricValues;

	for (const metric of Object.keys(storyMetrics) as StoryMetric[]) {
		const value = current[metric];
		const base = reference[metric];
		normalized[metric] = value === null || base === null || base === 0 ? null : (value / base) * 100;
	}

	return normalized;
}

export function buildStoryData(selection: StorySelection = 'AA'): StoryData {
	const timeline = source.months.map((month) => ({ month, raw: aggregate(rowsFor(month, selection)) }));
	const events = storyEvents.map((event) => {
		const baselinePoints = event.baselineMonths.map((month) => timeline.find((point) => point.month === month)).filter(
			(point): point is StoryPoint => point !== undefined
		);
		const baselineRaw = averageRaw(baselinePoints);
		const baseline: StoryBaseline = {
			eventId: event.id,
			label: event.baselineLabel,
			months: event.baselineMonths,
			raw: baselineRaw
		};

		return {
			event,
			baseline,
			points: timeline.map((point) => ({ ...point, normalized: normalize(point.raw, baselineRaw) }))
		};
	});

	return { selection, months: source.months, timeline, events };
}

export interface StoryTimelinePoint extends StoryPoint {
	normalized: number | null;
	baselineEventId: (typeof storyEvents)[number]['id'];
}

export function getStoryTimeline(data: StoryData, metric: StoryMetric): StoryTimelinePoint[] {
	return data.timeline.map((point, index) => {
		let eventIndex = 0;
		for (let candidate = 0; candidate < storyEvents.length; candidate += 1) {
			if (point.month >= storyEvents[candidate].anchor) eventIndex = candidate;
		}
		const eventSeries = data.events[eventIndex];
		return {
			...point,
			normalized: eventSeries.points[index].normalized[metric],
			baselineEventId: eventSeries.event.id
		};
	});
}
