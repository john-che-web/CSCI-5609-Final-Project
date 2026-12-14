<script lang="ts">
	import { onDestroy } from 'svelte';

	type GestureName =
		| 'tapPlane'
		| 'pause'
		| 'orbit'
		| 'zoom'
		| 'speedSlower'
		| 'speedFaster'
		| 'scrub'
		| 'tooltip'
		| 'rearView'
		| 'expand'
		| 'collapse'
		| 'resetTimeline';
	type GestureEvent = { name: GestureName; x?: number; y?: number; delta?: number };
	type Landmark = { x: number; y: number; z: number };

	let { enabled = false, showTips = false, onGesture = (_event: GestureEvent) => {} } = $props<{
		enabled?: boolean;
		showTips?: boolean;
		onGesture?: (event: GestureEvent) => void;
	}>();

	let video = $state<HTMLVideoElement>();
	let skeletonCanvas = $state<HTMLCanvasElement>();
	let stream: MediaStream | undefined;
	let landmarker: any;
	let frameRequest = 0;
	let loading = $state(false);
	let statusMessage = $state('');
	let trackerAttempted = $state(false);
	let previousPose = '';
	let previousPoint: { x: number; y: number } | undefined;
	let smoothedPoint: { x: number; y: number } | undefined;
	let dwellPose = '';
	let dwellStartedAt = 0;
	let dwellActionTriggered = false;
	let openPalmHoldStartedAt = 0;
	let openPalmLastSeenAt = 0;
	let openPalmTriggered = false;
	let scrubEngaged = false;
	let zoomEngaged = false;
	let orbitStartedAt = 0;
	let orbitArmed = false;
	let orbitAnchor: { x: number; y: number } | undefined;
	let lastOrbitOffset = { x: 0, y: 0 };
	let gestureState = $state('');
	let lastFrameTime = 0;
	const gestureDwellMs = 1000;
	const openPalmReleaseGraceMs = 220;

	function emit(name: GestureName, payload: Omit<GestureEvent, 'name'> = {}): void {
		onGesture({ name, ...payload });
	}

	function distance(first: Landmark, second: Landmark): number {
		return Math.hypot(first.x - second.x, first.y - second.y);
	}

	const handConnections: Array<[number, number]> = [
		[0, 1], [1, 2], [2, 3], [3, 4],
		[0, 5], [5, 6], [6, 7], [7, 8],
		[5, 9], [9, 10], [10, 11], [11, 12],
		[9, 13], [13, 14], [14, 15], [15, 16],
		[13, 17], [17, 18], [18, 19], [19, 20],
		[0, 17]
	];

	function drawHandSkeleton(landmarks?: Landmark[]): void {
		const canvas = skeletonCanvas;
		if (!canvas) return;
		const context = canvas.getContext('2d');
		if (!context) return;
		if (video && video.videoWidth && video.videoHeight && (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight)) {
			canvas.width = video.videoWidth;
			canvas.height = video.videoHeight;
		}
		context.clearRect(0, 0, canvas.width, canvas.height);
		if (!landmarks?.length) return;

		context.strokeStyle = '#65f6d2';
		context.lineWidth = Math.max(2, canvas.width / 320);
		context.lineCap = 'round';
		for (const [firstIndex, secondIndex] of handConnections) {
			const first = landmarks[firstIndex];
			const second = landmarks[secondIndex];
			if (!first || !second) continue;
			context.beginPath();
			context.moveTo(first.x * canvas.width, first.y * canvas.height);
			context.lineTo(second.x * canvas.width, second.y * canvas.height);
			context.stroke();
		}

		context.fillStyle = '#fff';
		context.strokeStyle = '#0b6b5b';
		context.lineWidth = Math.max(1, canvas.width / 640);
		for (const landmark of landmarks) {
			context.beginPath();
			context.arc(landmark.x * canvas.width, landmark.y * canvas.height, Math.max(3, canvas.width / 160), 0, Math.PI * 2);
			context.fill();
			context.stroke();
		}
	}

	function classifyHand(landmarks: Landmark[]): {
		pose: string;
		index: Landmark;
		controlPoint: { x: number; y: number };
		oneFinger: boolean;
		twoFinger: boolean;
		threeFinger: boolean;
		pinkyOnly: boolean;
	} {
		const indexOpen = landmarks[8].y < landmarks[6].y;
		const middleOpen = landmarks[12].y < landmarks[10].y;
		const ringOpen = landmarks[16].y < landmarks[14].y;
		const pinkyOpen = landmarks[20].y < landmarks[18].y;
		const thumbOpen = distance(landmarks[4], landmarks[5]) > distance(landmarks[3], landmarks[5]) * 1.12;
		const openCount = [thumbOpen, indexOpen, middleOpen, ringOpen, pinkyOpen].filter(Boolean).length;
		const pose = openCount === 5 ? 'open' : openCount === 0 ? 'fist' : `${Number(thumbOpen)}${Number(indexOpen)}${Number(middleOpen)}${Number(ringOpen)}${Number(pinkyOpen)}`;
		const palm = [landmarks[0], landmarks[5], landmarks[9], landmarks[13], landmarks[17]];
		const controlPoint = {
			x: palm.reduce((sum, landmark) => sum + landmark.x, 0) / palm.length,
			y: palm.reduce((sum, landmark) => sum + landmark.y, 0) / palm.length
		};
		return {
			pose,
			index: landmarks[8],
			controlPoint,
			oneFinger: indexOpen && !middleOpen && !ringOpen && !pinkyOpen,
			twoFinger: indexOpen && middleOpen && !ringOpen && !pinkyOpen,
			threeFinger: indexOpen && middleOpen && ringOpen && !pinkyOpen,
			pinkyOnly: pinkyOpen && !indexOpen && !middleOpen && !ringOpen
		};
	}

	function recognize(landmarks: Landmark[], timestamp: number): void {
		if (landmarks.length < 21) return;
		const hand = classifyHand(landmarks);
		const poseChanged = hand.pose !== previousPose;
		const currentPoint = smoothedPoint = smoothedPoint
			? {
				x: smoothedPoint.x * 0.8 + hand.controlPoint.x * 0.2,
				y: smoothedPoint.y * 0.8 + hand.controlPoint.y * 0.2
			}
			: { ...hand.controlPoint };

		if (poseChanged) {
			previousPose = hand.pose;
			previousPoint = { ...currentPoint };
			dwellPose = hand.pose;
			dwellStartedAt = timestamp;
			dwellActionTriggered = false;
			scrubEngaged = false;
			zoomEngaged = false;
			orbitStartedAt = hand.oneFinger ? timestamp : 0;
			orbitArmed = false;
			orbitAnchor = undefined;
			lastOrbitOffset = { x: 0, y: 0 };
			gestureState = hand.oneFinger ? 'Hold still to engage orbit' : '';
		}

		const dwellComplete = dwellPose === hand.pose && timestamp - dwellStartedAt >= gestureDwellMs;
		if (dwellComplete && !dwellActionTriggered && hand.pose === 'fist') {
			emit('resetTimeline');
			dwellActionTriggered = true;
		}

		if (hand.pose === 'open') {
			if (!openPalmHoldStartedAt || timestamp - openPalmLastSeenAt > openPalmReleaseGraceMs) {
				openPalmHoldStartedAt = timestamp;
				openPalmTriggered = false;
			}
			openPalmLastSeenAt = timestamp;
			if (!openPalmTriggered && timestamp - openPalmHoldStartedAt >= gestureDwellMs) {
				emit('tapPlane');
				openPalmTriggered = true;
			}
		} else if (openPalmLastSeenAt && timestamp - openPalmLastSeenAt > openPalmReleaseGraceMs) {
			openPalmHoldStartedAt = 0;
			openPalmLastSeenAt = 0;
			openPalmTriggered = false;
		}
		if (hand.twoFinger && dwellComplete && !scrubEngaged) {
			scrubEngaged = true;
			previousPoint = { ...currentPoint };
		}

		if (hand.threeFinger && dwellComplete && !zoomEngaged) {
			zoomEngaged = true;
			previousPoint = { ...currentPoint };
		}

		if (hand.threeFinger && zoomEngaged && previousPoint && !poseChanged) {
			const deltaY = currentPoint.y - previousPoint.y;
			if (Math.abs(deltaY) > 0.012) emit('zoom', { delta: -deltaY });
		}

		if (hand.oneFinger) {
			if (!orbitArmed) gestureState = 'Hold still to engage orbit';
			if (!orbitArmed && orbitStartedAt && timestamp - orbitStartedAt >= gestureDwellMs) {
				orbitArmed = true;
				orbitAnchor = { ...currentPoint };
				lastOrbitOffset = { x: 0, y: 0 };
				emit('pause');
				gestureState = 'Orbit ready';
			}
			if (orbitArmed && orbitAnchor && !poseChanged) {
				gestureState = 'Orbit active';
				const rawOffset = {
					x: Math.max(-0.22, Math.min(0.22, currentPoint.x - orbitAnchor.x)),
					y: Math.max(-0.18, Math.min(0.18, currentPoint.y - orbitAnchor.y))
				};
				const targetOffset = {
					x: Math.abs(rawOffset.x) < 0.035 ? 0 : rawOffset.x,
					y: Math.abs(rawOffset.y) < 0.035 ? 0 : rawOffset.y
				};
				const correction = {
					x: targetOffset.x - lastOrbitOffset.x,
					y: targetOffset.y - lastOrbitOffset.y
				};
				if (Math.hypot(correction.x, correction.y) > 0.004) emit('orbit', correction);
				lastOrbitOffset = targetOffset;
			}
		}

		if (hand.twoFinger && scrubEngaged && previousPoint) {
			const deltaX = currentPoint.x - previousPoint.x;
			if (Math.abs(deltaX) > 0.012) emit('scrub', { delta: deltaX });
		}

		previousPoint = { ...currentPoint };
	}

	async function loadTracker(): Promise<void> {
		if (landmarker || loading || trackerAttempted) return;
		trackerAttempted = true;
		loading = true;
		statusMessage = '';
		try {
			const importFromUrl = new Function('url', 'return import(url)') as (url: string) => Promise<any>;
			const visionVersion = '0.10.21';
			const vision = await importFromUrl('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@' + visionVersion + '/vision_bundle.mjs');
			const fileset = await vision.FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@' + visionVersion + '/wasm');
			landmarker = await vision.HandLandmarker.createFromOptions(fileset, {
				baseOptions: {
					modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
				},
				runningMode: 'VIDEO',
				numHands: 1,
				minHandDetectionConfidence: 0.65,
				minHandPresenceConfidence: 0.55,
				minTrackingConfidence: 0.55
			});
		} catch (error) {
			statusMessage = error instanceof Error ? error.message : 'Hand tracking unavailable. Manual controls remain active.';
		} finally {
			loading = false;
		}
	}

	async function startCamera(): Promise<void> {
		if (!enabled || !video || stream) return;
		if (!navigator.mediaDevices?.getUserMedia) {
			statusMessage = 'This browser does not provide webcam access. Manual controls remain active.';
			return;
		}
		try {
			stream = await navigator.mediaDevices.getUserMedia({
				video: { facingMode: 'user', width: 640, height: 480 },
				audio: false
			});
			video.srcObject = stream;
			await video.play();
			lastFrameTime = 0;
			if (!frameRequest) frameRequest = requestAnimationFrame(trackFrame);
		} catch (error) {
			statusMessage = error instanceof Error ? error.message : 'Camera permission was denied. Manual controls remain active.';
		}
	}

	function trackFrame(timestamp: number): void {
		if (!enabled || !video) return;
		if (landmarker && video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA && (!lastFrameTime || timestamp - lastFrameTime > 45)) {
			try {
				const result = landmarker.detectForVideo(video, timestamp);
				const landmarks = result.landmarks?.[0] as Landmark[] | undefined;
				drawHandSkeleton(landmarks);
				if (landmarks) {
					if (gestureState === 'No hand detected') gestureState = '';
					recognize(landmarks, timestamp);
				}
				else gestureState = 'No hand detected';
				lastFrameTime = timestamp;
			} catch (error) {
				statusMessage = error instanceof Error ? error.message : 'Hand tracking stopped. Manual controls remain active.';
				landmarker = undefined;
			}
		}
		frameRequest = requestAnimationFrame(trackFrame);
	}

	function stopCamera(): void {
		if (frameRequest) cancelAnimationFrame(frameRequest);
		frameRequest = 0;
		stream?.getTracks().forEach((track) => track.stop());
		stream = undefined;
		if (video) video.srcObject = null;
		drawHandSkeleton();
		previousPose = '';
		previousPoint = undefined;
		smoothedPoint = undefined;
		dwellPose = '';
		dwellStartedAt = 0;
		dwellActionTriggered = false;
		openPalmHoldStartedAt = 0;
		openPalmLastSeenAt = 0;
		openPalmTriggered = false;
		scrubEngaged = false;
		zoomEngaged = false;
		orbitStartedAt = 0;
		orbitArmed = false;
		orbitAnchor = undefined;
		lastOrbitOffset = { x: 0, y: 0 };
		gestureState = '';
	}

	$effect(() => {
		if (!enabled) {
			stopCamera();
			trackerAttempted = false;
			return;
		}
		void startCamera();
		void loadTracker();
	});

	onDestroy(stopCamera);
</script>

<div class="gesture-overlay">
	<div class="gesture-camera-preview" class:active={enabled}>
		<video bind:this={video} class="gesture-camera" muted playsinline aria-label="Live camera preview for gesture input"></video>
		<canvas bind:this={skeletonCanvas} class="gesture-skeleton" aria-hidden="true"></canvas>
		<span class="gesture-camera-label">Gesture camera</span>
		{#if gestureState}<span class="gesture-state" aria-live="polite">{gestureState}</span>{/if}
	</div>
	{#if enabled && showTips}
		<div class="gesture-help" role="region" aria-label="Gesture instructions">
			<strong>Gestures</strong>
			<ul>
				<li>Open palm, hold 1 sec: start/play; release and re-form</li>
				<li>Index finger, hold 1 sec: stop; then move your palm to orbit</li>
				<li>Two fingers, hold 1 sec + move horizontally: scrub</li>
				<li>Three fingers, hold 1 sec + move vertically: zoom up/down</li>
				<li>Fist, hold 1 sec: reset story and rear view</li>
			</ul>
		</div>
	{/if}
</div>

<style>
	.gesture-overlay{position:absolute;top:12px;right:12px;z-index:5;width:224px;pointer-events:none}
	.gesture-camera-preview{position:relative;width:100%;aspect-ratio:4 / 3;display:none;overflow:hidden;border:2px solid rgba(232,251,255,.9);border-radius:6px;background:rgba(6,43,61,.8);box-shadow:0 4px 14px rgba(6,43,61,.3)}
	.gesture-camera-preview.active{display:block}
	.gesture-camera{display:block;width:100%;height:100%;object-fit:cover;transform:scaleX(-1);opacity:.92}
	.gesture-skeleton{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scaleX(-1);pointer-events:none}
	.gesture-camera-label{position:absolute;top:5px;left:6px;padding:2px 5px;border-radius:3px;background:rgba(6,43,61,.78);color:#f7fbff;font:700 9px Arial;letter-spacing:.3px}
	.gesture-state{position:absolute;top:5px;right:6px;padding:2px 5px;border-radius:3px;background:rgba(255,255,255,.78);color:#062b3d;font:700 9px Arial;letter-spacing:.15px}
	.gesture-help{margin-top:8px;padding:9px 10px;border:1px solid rgba(6,43,61,.72);border-radius:6px;background:transparent;box-shadow:none;color:#062b3d;font:10px/1.35 Arial}
	.gesture-help strong{display:block;margin-bottom:5px;color:#062b3d;font-size:11px}
	.gesture-help ul{display:grid;gap:4px;margin:0;padding-left:15px}
	@media(max-width:700px){.gesture-overlay{right:8px;width:176px}}
</style>
