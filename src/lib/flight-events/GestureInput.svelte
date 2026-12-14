<script lang="ts">
	import { onDestroy } from 'svelte';

	type GestureName =
		| 'tapPlane'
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

	let { enabled = false, onGesture = (_event: GestureEvent) => {} } = $props<{
		enabled?: boolean;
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
	let previousPinchDistance: number | undefined;
	let pinchActive = false;
	let lastFrameTime = 0;
	let lastTapTime = 0;
	let lastTapSide = '';
	let lastGestureTime = 0;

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
		pinchDistance: number;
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
		return {
			pose,
			index: landmarks[8],
			pinchDistance: distance(landmarks[4], landmarks[8]),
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
				x: smoothedPoint.x * 0.8 + hand.index.x * 0.2,
				y: smoothedPoint.y * 0.8 + hand.index.y * 0.2
			}
			: { x: hand.index.x, y: hand.index.y };

		if (poseChanged) {
			previousPose = hand.pose;
			previousPoint = { ...currentPoint };
			previousPinchDistance = hand.pinchDistance;
			pinchActive = false;
			if (hand.pose === 'open') emit('expand');
			if (hand.pose === 'fist') emit('collapse');
			if (hand.pinkyOnly) emit('resetTimeline');
			if (hand.threeFinger) emit('rearView');
			if (hand.twoFinger) emit('tooltip');
		}

		if (hand.oneFinger && previousPoint && !poseChanged) {
			const deltaX = currentPoint.x - previousPoint.x;
			const deltaY = currentPoint.y - previousPoint.y;
			if (Math.hypot(deltaX, deltaY) > 0.012) emit('orbit', { x: deltaX, y: deltaY });
		}

		if (hand.twoFinger && previousPoint) {
			const deltaX = currentPoint.x - previousPoint.x;
			if (Math.abs(deltaX) > 0.006) emit('scrub', { delta: deltaX });
		}

		const pinchDetected = hand.pinchDistance < 0.14;
		if (pinchDetected && !pinchActive) {
			pinchActive = true;
			previousPinchDistance = hand.pinchDistance;
		} else if (pinchDetected && pinchActive && previousPinchDistance !== undefined) {
			const pinchDelta = hand.pinchDistance - previousPinchDistance;
			if (Math.abs(pinchDelta) > 0.012) emit('zoom', { delta: pinchDelta });
			previousPinchDistance = hand.pinchDistance;
		} else if (!pinchDetected) {
			pinchActive = false;
			previousPinchDistance = hand.pinchDistance;
		}

		if (hand.oneFinger && poseChanged && timestamp - lastGestureTime > 280) {
			const side = hand.index.x < 0.5 ? 'left' : 'right';
			if (timestamp - lastTapTime < 500 && side === lastTapSide) {
				emit(side === 'left' ? 'speedSlower' : 'speedFaster');
			} else {
				const tapPoint = { x: hand.index.x, y: hand.index.y };
				window.setTimeout(() => {
					if (!enabled || previousPose !== hand.pose || !previousPoint) return;
					if (Math.hypot(previousPoint.x - tapPoint.x, previousPoint.y - tapPoint.y) < 0.045) {
						emit('tapPlane', tapPoint);
					}
				}, 180);
			}
			lastTapTime = timestamp;
			lastTapSide = side;
			lastGestureTime = timestamp;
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
				if (landmarks) recognize(landmarks, timestamp);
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
		previousPinchDistance = undefined;
		pinchActive = false;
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

<div class="gesture-camera-preview" class:active={enabled}>
	<video bind:this={video} class="gesture-camera" muted playsinline aria-label="Live camera preview for gesture input"></video>
	<canvas bind:this={skeletonCanvas} class="gesture-skeleton" aria-hidden="true"></canvas>
	<span class="gesture-camera-label">Gesture camera</span>
	{#if enabled && (loading || statusMessage)}
		<span class="gesture-status" role="status">{loading ? 'Loading hand gestures…' : statusMessage}</span>
	{/if}
</div>

<style>
	.gesture-camera-preview{position:absolute;top:12px;right:12px;z-index:5;width:224px;aspect-ratio:4 / 3;display:none;overflow:hidden;border:2px solid rgba(232,251,255,.9);border-radius:6px;background:rgba(6,43,61,.8);box-shadow:0 4px 14px rgba(6,43,61,.3);pointer-events:none}
	.gesture-camera-preview.active{display:block}
	.gesture-camera{display:block;width:100%;height:100%;object-fit:cover;transform:scaleX(-1);opacity:.92}
	.gesture-skeleton{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scaleX(-1);pointer-events:none}
	.gesture-camera-label{position:absolute;top:5px;left:6px;padding:2px 5px;border-radius:3px;background:rgba(6,43,61,.78);color:#f7fbff;font:700 9px Arial;letter-spacing:.3px}
	.gesture-status{position:absolute;right:5px;bottom:5px;left:5px;max-width:none;padding:5px 6px;border-radius:4px;background:rgba(6,43,61,.82);color:#fff;font-size:9px;line-height:1.3}
	@media(max-width:700px){.gesture-camera-preview{right:8px;width:176px}}
</style>
