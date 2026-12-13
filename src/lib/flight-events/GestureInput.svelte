<script lang="ts">
	import { onDestroy } from 'svelte';

	type GestureName = 'tapPlane' | 'orbit' | 'zoom' | 'speedSlower' | 'speedFaster' | 'scrub' | 'tooltip' | 'rearView' | 'expand' | 'collapse' | 'resetTimeline';
	type GestureEvent = { name: GestureName; x?: number; y?: number; delta?: number };
	type Landmark = { x: number; y: number; z: number };

	let { enabled = false, onGesture = (_event: GestureEvent) => {} } = $props<{
		enabled?: boolean;
		onGesture?: (event: GestureEvent) => void;
	}>();

	let video = $state<HTMLVideoElement>();
	let stream: MediaStream | undefined;
	let landmarker: any;
	let animationFrame = 0;
	let loading = $state(false);
	let lastError = $state('');
	let previousPose = '';
	let previousPoint: { x: number; y: number } | undefined;
	let previousPinchDistance: number | undefined;
	let poseStartedAt = 0;
	let poseStartPoint: { x: number; y: number } | undefined;
	let lastDiscreteGesture = 0;
	let lastSpeedTap = 0;
	let lastSpeedSide = '';
	let lastFrameTime = 0;

	function distance(a: Landmark, b: Landmark): number {
		return Math.hypot(a.x - b.x, a.y - b.y);
	}

	function classify(landmarks: Landmark[]): { pose: string; index: Landmark; pinch: number } {
		const fingers = [
			landmarks[8].y < landmarks[6].y,
			landmarks[12].y < landmarks[10].y,
			landmarks[16].y < landmarks[14].y,
			landmarks[20].y < landmarks[18].y
		];
		const thumbOpen = distance(landmarks[4], landmarks[5]) > distance(landmarks[3], landmarks[5]) * 1.12;
		const count = fingers.filter(Boolean).length + (thumbOpen ? 1 : 0);
		const pose = `${thumbOpen ? 1 : 0}${fingers.map((finger) => (finger ? 1 : 0)).join('')}`;
		return { pose: count === 5 ? 'open' : count === 0 ? 'fist' : pose, index: landmarks[8], pinch: distance(landmarks[4], landmarks[8]) };
	}

	function emit(name: GestureName, payload: Omit<GestureEvent, 'name'> = {}): void {
		onGesture({ name, ...payload });
	}

	function recognize(landmarks: Landmark[], now: number): void {
		if (!landmarks[8] || !landmarks[12]) return;
		const { pose, index, pinch } = classify(landmarks);
		const middle = landmarks[12];
		const ring = landmarks[16];
		const pinky = landmarks[20];
		const indexOpen = landmarks[8].y < landmarks[6].y;
		const middleOpen = middle.y < landmarks[10].y;
		const ringOpen = ring.y < landmarks[14].y;
		const pinkyOpen = pinky.y < landmarks[18].y;
		const twoFinger = indexOpen && middleOpen && !ringOpen && !pinkyOpen;
		const threeFinger = indexOpen && middleOpen && ringOpen && !pinkyOpen;
		const pinkyOnly = pinkyOpen && !indexOpen && !middleOpen && !ringOpen;
		const oneFinger = indexOpen && !middleOpen && !ringOpen && !pinkyOpen;
		const poseChanged = pose !== previousPose;
		if (poseChanged) {
			previousPose = pose;
			poseStartedAt = now;
			poseStartPoint = { x: index.x, y: index.y };
			if (pose === 'open') emit('expand');
			if (pose === 'fist') emit('collapse');
			if (pinkyOnly) emit('resetTimeline');
			if (threeFinger) emit('rearView');
			if (twoFinger) emit('tooltip');
		}
		if (oneFinger && previousPoint) {
			const deltaX = index.x - previousPoint.x;
			const deltaY = index.y - previousPoint.y;
			if (Math.hypot(deltaX, deltaY) > 0.004) emit('orbit', { x: deltaX, y: deltaY });
		}
		if (twoFinger && previousPoint) {
			const deltaX = index.x - previousPoint.x;
			if (Math.abs(deltaX) > 0.006) emit('scrub', { delta: deltaX });
		}
		if (previousPinchDistance !== undefined && Math.abs(pinch - previousPinchDistance) > 0.008) emit('zoom', { delta: pinch - previousPinchDistance });
		if (oneFinger && poseChanged && now - lastDiscreteGesture > 280 && poseStartPoint) {
			const side = index.x < 0.5 ? 'left' : 'right';
			if (now - lastSpeedTap < 500 && side === lastSpeedSide) emit(side === 'left' ? 'speedSlower' : 'speedFaster');
			lastSpeedTap = now;
			lastSpeedSide = side;
			lastDiscreteGesture = now;
			const tapX = index.x;
			const tapY = index.y;
			window.setTimeout(() => {
				if (enabled && previousPose === pose && previousPoint && Math.hypot(previousPoint.x - tapX, previousPoint.y - tapY) < 0.045) emit('tapPlane', { x: tapX, y: tapY });
			}, 180);
		}
		previousPoint = { x: index.x, y: index.y };
		previousPinchDistance = pinch;
	}

	async function loadTracker(): Promise<void> {
		if (landmarker || loading) return;
		loading = true;
		lastError = '';
		try {
			const loadModule = new Function('url', 'return import(url)') as (url: string) => Promise<any>;
			const vision = await loadModule('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.22/+esm');
			const fileset = await vision.FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.22/wasm');
			landmarker = await vision.HandLandmarker.createFromOptions(fileset, {
				baseOptions: { modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task', delegate: 'GPU' },
				runningMode: 'VIDEO',
				numHands: 1,
				minHandDetectionConfidence: 0.65,
				minHandPresenceConfidence: 0.55,
				minTrackingConfidence: 0.55
			});
		} catch (error) {
			lastError = error instanceof Error ? error.message : 'Hand tracking could not load.';
		} finally {
			loading = false;
		}
	}

	async function startCamera(): Promise<void> {
		if (!enabled) return;
		if (!video || stream) return;
		try {
			stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: 640, height: 480 }, audio: false });
			video.srcObject = stream;
			await video.play();
			lastFrameTime = 0;
			animationFrame = requestAnimationFrame(trackFrame);
		} catch (error) {
			lastError = error instanceof Error ? error.message : 'Camera permission was denied.';
		}
	}

	function stopCamera(): void {
		if (animationFrame) cancelAnimationFrame(animationFrame);
		animationFrame = 0;
		stream?.getTracks().forEach((track) => track.stop());
		stream = undefined;
		if (video) video.srcObject = null;
		previousPose = '';
		previousPoint = undefined;
		previousPinchDistance = undefined;
	}

	function trackFrame(timestamp: number): void {
		if (!enabled || !video || !landmarker || video.readyState < 2) return;
		if (!lastFrameTime || timestamp - lastFrameTime > 45) {
			const result = landmarker.detectForVideo(video, timestamp);
			const landmarks = result.landmarks?.[0] as Landmark[] | undefined;
			if (landmarks) recognize(landmarks, timestamp);
			lastFrameTime = timestamp;
		}
		animationFrame = requestAnimationFrame(trackFrame);
	}

	$effect(() => {
		if (!enabled) {
			stopCamera();
			return;
		}
		void loadTracker().then(startCamera);
	});

	onDestroy(() => stopCamera());
</script>

<video bind:this={video} class="gesture-camera" muted playsinline aria-hidden="true"></video>
{#if enabled && (loading || lastError)}
	<span class="gesture-status" role="status">{loading ? 'Loading hand gestures…' : lastError}</span>
{/if}

<style>
	.gesture-camera{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
	.gesture-status{position:absolute;left:10px;bottom:8px;max-width:260px;padding:5px 8px;border-radius:4px;background:rgba(6,43,61,.82);color:#fff;font-size:10px;line-height:1.3;pointer-events:none}
</style>