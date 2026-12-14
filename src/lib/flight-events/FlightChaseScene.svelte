<script lang="ts">
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import * as THREE from 'three';
	import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
	import { clone as cloneSkeleton } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';
	import { flightPhases } from './storyMode';

	type EventMarker = { index: number; label: string };
	type SceneMarker = { phase: number; label: string };

	let {
		progress = 0,
		timelineLength = 1,
		timelineMonths = [],
		eventMarkers = [],
		normalizedSeries = [],
		dateLabel = '',
		eventLabel = '',
		metricLabel = '',
		normalizedValue = null,
		rawValueLabel = '',
		tooltipStateLabel = '',
		comparisonLabel = '',
		playing = false,
		pausedAtEvent = false,
		reducedMotion = false,
		planeMain = '#d62828',
		planeDepth = '#8b1e1e',
		planeGlow = '#ffb3b3',
		aircraftAsset = '',
		cameraResetRequest = 0,
		gestureOrbitX = 0,
		gestureOrbitY = 0,
		gestureZoomDelta = 0,
		gestureTooltipRequest = 0
	}: {
		progress?: number;
		timelineLength?: number;
		timelineMonths?: readonly string[];
		eventMarkers?: EventMarker[];
		normalizedSeries?: Array<number | null>;
		dateLabel?: string;
		eventLabel?: string;
		metricLabel?: string;
		normalizedValue?: number | null;
		rawValueLabel?: string;
		tooltipStateLabel?: string;
		comparisonLabel?: string;
		playing?: boolean;
		pausedAtEvent?: boolean;
		reducedMotion?: boolean;
		planeMain?: string;
		planeDepth?: string;
		planeGlow?: string;
		aircraftAsset?: string;
		cameraResetRequest?: number;
	gestureOrbitX?: number;
	gestureOrbitY?: number;
	gestureZoomDelta?: number;
	gestureTooltipRequest?: number;
	} = $props();

	let canvas = $state<HTMLCanvasElement>();
	let host: HTMLDivElement;
	let mounted = false;
	let rendererError = $state(false);
	let frame = 0;
	let resizeObserver: ResizeObserver | undefined;
	let renderer: THREE.WebGLRenderer;
	let camera: THREE.PerspectiveCamera;
	let scene: THREE.Scene;
	let plane: THREE.Group;
	let planeMaterials: THREE.Material[] = [];
	let aircraftAssetLoaded = false;
	let aircraftLoadToken = 0;
	let loadedAircraftAsset = '';
	let eventLabels: THREE.Sprite[] = [];
	let buildingObjects: THREE.Object3D[] = [];
	let cloudObjects: THREE.Group[] = [];
	let cloudDeckObjects: THREE.Object3D[] = [];
	let cloudDeckMaterials: THREE.MeshBasicMaterial[] = [];
	let distantCloudMaterials: THREE.MeshBasicMaterial[] = [];
	let sunRayObjects: THREE.Group[] = [];
	let birdObjects: THREE.Group[] = [];
	let birdMixers: THREE.AnimationMixer[] = [];
	let airportObjects: THREE.Object3D[] = [];
	let proceduralAirportObjects: THREE.Group[] = [];
	let parkedAircraftObjects: THREE.Group[] = [];
	let runwayObjects: THREE.Object3D[] = [];
	let regionalAirportLoadStarted = false;
	let regionalAirportsLoaded = false;
	let runwaySurfaceMaterials: THREE.MeshStandardMaterial[] = [];
	let concreteSurfaceMaterials: THREE.MeshStandardMaterial[] = [];
	let environmentTexture: THREE.Texture | undefined;
	let groundObject: THREE.Object3D;
	let trailLine: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
	let trajectoryLine: THREE.Line<THREE.BufferGeometry, THREE.LineBasicMaterial>;
	const desiredCameraPosition = new THREE.Vector3();
	const desiredCameraLookAt = new THREE.Vector3();
	let cameraInitialized = false;
	let desiredPlaneY = 0.16;
	let displayedPlaneY = 0.16;
	let desiredPlanePitch = 0;
	let displayedPlanePitch = 0;
	let lastRenderTimestamp = 0;
	let cameraOrbitYaw = 0;
	let cameraOrbitPitch = 0;
	let cameraZoom = 1;
	let cameraPointerId: number | null = null;
	let lastCameraResetRequest = cameraResetRequest;
	let lastGestureOrbitX = gestureOrbitX;
	let lastGestureOrbitY = gestureOrbitY;
	let lastGestureZoomDelta = gestureZoomDelta;
	let lastGestureTooltipRequest = gestureTooltipRequest;
	let planeHovered = $state(false);
	let tooltipX = $state(0);
	let tooltipY = $state(0);
	let tooltipAnchorX = $state(0);
	let tooltipAnchorY = $state(0);
	let tooltipLeaderWidth = $state(0);
	let tooltipLeaderAngle = $state(0);
	const raycaster = new THREE.Raycaster();
	const pointer = new THREE.Vector2();
	const projectedPlanePosition = new THREE.Vector3();
	const tooltipVisible = $derived(planeHovered || (pausedAtEvent && !playing));
	const tooltipDataVisible = $derived(progress >= graphBeginsProgress && progress < graphEndsProgress);
	let lastPointerX = 0;
	let lastPointerY = 0;
	let cameraDragging = $state(false);
	const aircraftLoader = new GLTFLoader();
	const birdLoader = new GLTFLoader();
	const birdAssetPromises = new Map<string, Promise<{ scene: THREE.Object3D; animations: THREE.AnimationClip[] }>>();
	let birdAssetLoadQueue = Promise.resolve();
	const migratoryBirdAssets = [assetPath('/assets/birds/canada-goose.glb'), assetPath('/assets/birds/greylag-goose.glb')];
	const environmentTextureLoader = new THREE.TextureLoader();
	const environmentHdrLoader = new RGBELoader();
	function assetPath(path: string): string {
		return resolve(path as any);
	}

	const aircraftTargetLength = 5.4;
	const aircraftGroundOffset = -0.34;
	const runwaySurfaceY = -0.52;
	const runwayPlaneY = runwaySurfaceY - aircraftGroundOffset + 0.45;
	const groundSurfaceY = -1.08;
	const cameraAircraftClearance = 0.35;
	const flightLaneX = 36;
	const pitchDeadband = THREE.MathUtils.degToRad(2.5);
	const pitchGain = 1.35;
	const parkedAircraftAssets = [
		assetPath('/assets/aircraft/American.glb'),
		assetPath('/assets/aircraft/United.glb'),
		assetPath('/assets/aircraft/SouthWest.glb'),
		assetPath('/assets/aircraft/Delta.glb'),
		assetPath('/assets/aircraft/Alaska.glb'),
		assetPath('/assets/aircraft/United.glb')
	];

	const airborneHeight = 5.6;
	const departureEndZ = -38;
	const graphEndZ = -128;
	const arrivalEndZ = -178;
	const graphBeginsProgress = flightPhases.graphBegins;
	const graphEndsProgress = flightPhases.graphEnds;
	const sceneEventMarkers = $derived<SceneMarker[]>([
		{ phase: graphBeginsProgress, label: 'Graph begins' },
		...eventMarkers
			.filter((event) => event.index > 0)
			.map((event) => ({
				phase: graphBeginsProgress + (event.index / Math.max(1, timelineLength - 1)) * (graphEndsProgress - graphBeginsProgress),
				label: event.label
			})),
		{ phase: graphEndsProgress, label: 'End of graph' }
	]);

	function color(value: string): THREE.Color {
		return new THREE.Color(value);
	}

	function material(value: string, roughness = 0.72): THREE.MeshStandardMaterial {
		return new THREE.MeshStandardMaterial({ color: value, roughness, metalness: 0.08 });
	}

	function makeEventLabel(label: string): THREE.Sprite {
		const labelTexture = makeLabelTexture(label);
		const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: labelTexture, transparent: true, depthWrite: false, opacity: 0.92 }));
		sprite.scale.set(3.8, 0.64, 1);
		return sprite;
	}

	function makeLabelTexture(text: string): THREE.CanvasTexture {
		const labelCanvas = document.createElement('canvas');
		labelCanvas.width = 768;
		labelCanvas.height = 128;
		const context = labelCanvas.getContext('2d');
		if (context) {
			context.fillStyle = 'rgba(23,62,76,.86)';
			context.roundRect(8, 8, 752, 112, 18);
			context.fill();
			context.strokeStyle = 'rgba(240,196,122,.8)';
			context.lineWidth = 3;
			context.stroke();
			context.fillStyle = '#fff8df';
			context.font = 'bold 28px Arial';
			context.textAlign = 'center';
			context.textBaseline = 'middle';
			context.fillText(text, 384, 64, 720);
		}
		return new THREE.CanvasTexture(labelCanvas);
	}

	function normalizeAircraftModel(model: THREE.Group): void {
		model.rotation.set(0, 0, 0);
		model.updateMatrixWorld(true);

		const initialBounds = new THREE.Box3().setFromObject(model);
		const initialSize = initialBounds.getSize(new THREE.Vector3());
		const dimensions = [initialSize.x, initialSize.y, initialSize.z];
		const lengthAxis = dimensions.indexOf(Math.max(...dimensions));

		if (lengthAxis === 0) model.rotation.y = Math.PI / 2;
		if (lengthAxis === 1) model.rotation.x = -Math.PI / 2;
		if (lengthAxis === 2) model.rotation.y = Math.PI;
		model.updateMatrixWorld(true);

		let orientedBounds = new THREE.Box3().setFromObject(model);
		let orientedSize = orientedBounds.getSize(new THREE.Vector3());
		if (orientedSize.x > orientedSize.z) {
			model.rotation.y += Math.PI / 2;
			model.updateMatrixWorld(true);
			orientedBounds = new THREE.Box3().setFromObject(model);
			orientedSize = orientedBounds.getSize(new THREE.Vector3());
		}
		if (orientedSize.z <= 0) return;

		model.scale.setScalar(aircraftTargetLength / orientedSize.z);
		model.updateMatrixWorld(true);

		const bounds = new THREE.Box3().setFromObject(model);
		const center = bounds.getCenter(new THREE.Vector3());
		model.position.x -= center.x;
		model.position.z -= center.z;
		model.position.y -= bounds.min.y - aircraftGroundOffset;
	}
	function configureTiledTexture(texture: THREE.Texture, repeatX: number, repeatY: number, colorTexture = false): THREE.Texture {
		texture.wrapS = THREE.RepeatWrapping;
		texture.wrapT = THREE.RepeatWrapping;
		texture.repeat.set(repeatX, repeatY);
		texture.anisotropy = renderer?.capabilities.getMaxAnisotropy() ?? 4;
		if (colorTexture) texture.colorSpace = THREE.SRGBColorSpace;
		return texture;
	}

	function applyPbrMaps(materials: THREE.MeshStandardMaterial[], prefix: string, repeatX: number, repeatY: number): void {
		const diffuse = configureTiledTexture(environmentTextureLoader.load(assetPath('/assets/environment/polyhaven/' + prefix + '_diff_2k.jpg')), repeatX, repeatY, true);
		const normal = configureTiledTexture(environmentTextureLoader.load(assetPath('/assets/environment/polyhaven/' + prefix + '_nor_gl_2k.jpg')), repeatX, repeatY);
		const roughness = configureTiledTexture(environmentTextureLoader.load(assetPath('/assets/environment/polyhaven/' + prefix + '_rough_2k.jpg')), repeatX, repeatY);
		for (const surfaceMaterial of materials) {
			surfaceMaterial.map = diffuse;
			surfaceMaterial.normalMap = normal;
			surfaceMaterial.roughnessMap = roughness;
			surfaceMaterial.needsUpdate = true;
		}
	}

	function loadEnvironmentAssets(): void {
		applyPbrMaps(runwaySurfaceMaterials, 'asphalt_02', 2.5, 7);
		applyPbrMaps(concreteSurfaceMaterials, 'concrete_floor_02', 4, 4);
		const cloudTexture = environmentTextureLoader.load(assetPath('/assets/environment/clouds/fx_cloudalpha09.png'), (texture) => {
			texture.colorSpace = THREE.NoColorSpace;
			texture.wrapS = THREE.RepeatWrapping;
			texture.wrapT = THREE.RepeatWrapping;
			for (const cloudMaterial of [...cloudDeckMaterials, ...distantCloudMaterials]) {
				cloudMaterial.alphaMap = texture;
				cloudMaterial.needsUpdate = true;
			}
		});
		cloudTexture.colorSpace = THREE.NoColorSpace;
		environmentHdrLoader.load(assetPath('/assets/environment/polyhaven/cloud_layers_1k.hdr'), (texture) => {
			texture.mapping = THREE.EquirectangularReflectionMapping;
			environmentTexture = texture;
			texture.colorSpace = THREE.SRGBColorSpace;
			// Keep the HDRI for natural lighting while using a brighter sky backdrop.
			scene.background = color('#a9def5');
			scene.environment = texture;
			scene.environmentIntensity = 0.58;
		});
	}
	function makeRunway(z: number): THREE.Group {
		const group = new THREE.Group();
		const runwayMaterial = new THREE.MeshStandardMaterial({ color: '#55585a', roughness: 0.96, metalness: 0.02 });
		runwaySurfaceMaterials.push(runwayMaterial);
		const runway = new THREE.Mesh(new THREE.PlaneGeometry(18, 48), runwayMaterial);
		runway.rotation.x = -Math.PI / 2;
		runway.position.y = -1.05;
		group.add(runway);

		const edgeMaterial = material('#d7b66b', 0.65);
		for (const x of [-8.4, 8.4]) {
			const edge = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.04, 48), edgeMaterial);
			edge.position.set(x, -1.01, 0);
			group.add(edge);
		}
		for (let index = 0; index < 6; index += 1) {
			const mark = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.04, 3.2), edgeMaterial);
			mark.position.set(0, -1.01, -20 + index * 7.5);
			group.add(mark);
		}
		const shoulderMaterial = new THREE.MeshStandardMaterial({ color: '#85888a', roughness: 0.94, metalness: 0.01 });
		concreteSurfaceMaterials.push(shoulderMaterial);
		for (const x of [-10.2, 10.2]) {
			const shoulder = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 48), shoulderMaterial);
			shoulder.rotation.x = -Math.PI / 2;
			shoulder.position.set(x, -1.045, 0);
			group.add(shoulder);
		}
		const lightMaterial = new THREE.MeshStandardMaterial({ color: '#f8df9b', emissive: '#f8df9b', emissiveIntensity: 0.8 });
		for (let index = 0; index < 8; index += 1) {
			for (const x of [-8.9, 8.9]) {
				const light = new THREE.Mesh(new THREE.SphereGeometry(0.08, 8, 6), lightMaterial);
				light.position.set(x, -0.88, -21 + index * 6);
				group.add(light);
			}
		}
		group.position.z = z;
		return group;
	}

	function makeAirport(z: number, side: number): THREE.Group {
		const group = new THREE.Group();
		const apronMaterial = new THREE.MeshStandardMaterial({ color: '#777b7b', roughness: 0.92, metalness: 0.01 });
		const taxiwayMaterial = new THREE.MeshStandardMaterial({ color: '#4f595b', roughness: 0.94, metalness: 0.01 });
		const parkingMaterial = new THREE.MeshStandardMaterial({ color: '#343b3d', roughness: 0.95, metalness: 0.01 });
		concreteSurfaceMaterials.push(apronMaterial, taxiwayMaterial, parkingMaterial);

		const addGround = (mesh: THREE.Mesh, x: number, y = -1.045, localZ = 0): void => {
			mesh.rotation.x = -Math.PI / 2;
			mesh.position.set(x, y, localZ);
			group.add(mesh);
		};
		const addBox = (mesh: THREE.Mesh, x: number, y: number, localZ: number): void => {
			mesh.position.set(x, y, localZ);
			group.add(mesh);
		};
		const apronLineMaterial = new THREE.MeshStandardMaterial({ color: '#e2c86e', roughness: 0.78, metalness: 0.01 });
		const whiteMarkMaterial = new THREE.MeshStandardMaterial({ color: '#f2eee0', roughness: 0.78, metalness: 0.01 });
		const lightMaterial = new THREE.MeshStandardMaterial({ color: '#f8df9b', emissive: '#f8df9b', emissiveIntensity: 0.75 });
		const blueLightMaterial = new THREE.MeshStandardMaterial({ color: '#8ed7ff', emissive: '#58b9ef', emissiveIntensity: 0.65 });

		addGround(new THREE.Mesh(new THREE.PlaneGeometry(24, 31), apronMaterial), side * 13.8, -1.04, 0);
		addGround(new THREE.Mesh(new THREE.PlaneGeometry(5.2, 46), taxiwayMaterial), side * 10.8, -1.035, -1);
		addGround(new THREE.Mesh(new THREE.PlaneGeometry(7, 18), parkingMaterial), side * 19.8, -1.03, 1.5);

		for (let index = 0; index < 4; index += 1) {
			const centerX = side * (11.4 + index * 2.7);
			const standLine = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.025, 9.5), apronLineMaterial);
			addBox(standLine, centerX, -1.0, 1.2);
			const leadIn = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.025, 4.2), apronLineMaterial);
			addBox(leadIn, side * 10.9, -0.998, -1.3 + index * 2.2);
			const standRing = new THREE.Mesh(new THREE.RingGeometry(1.65, 1.72, 32), apronLineMaterial);
			standRing.rotation.x = -Math.PI / 2;
			standRing.position.set(centerX, -0.99, -0.3 + index * 2.2);
			group.add(standRing);
		}
		for (let index = 0; index < 9; index += 1) {
			const taxiLight = new THREE.Mesh(new THREE.SphereGeometry(0.075, 8, 6), blueLightMaterial);
			addBox(taxiLight, side * 8.35, -0.88, -22 + index * 5.2);
			const apronLight = new THREE.Mesh(new THREE.SphereGeometry(0.065, 8, 6), lightMaterial);
			addBox(apronLight, side * 9.1, -0.88, -13 + index * 3.2);
		}

		const terminalBody = material('#aab7b1', 0.78);
		const terminalGlass = new THREE.MeshStandardMaterial({ color: '#78aeb7', roughness: 0.26, metalness: 0.12, transparent: true, opacity: 0.78 });
		const terminalRoof = material('#49585a', 0.6);
		const terminal = new THREE.Group();
		terminal.position.set(side * 13.8, -1.04, -1.5);
		group.add(terminal);
		const hall = new THREE.Mesh(new THREE.BoxGeometry(7.2, 2.7, 5.2), terminalBody);
		hall.position.y = 1.35;
		terminal.add(hall);
		const wing = new THREE.Mesh(new THREE.BoxGeometry(4.5, 2.05, 3.8), terminalBody);
		wing.position.set(side * 4.8, 1.02, 0.15);
		terminal.add(wing);
		const oppositeWing = wing.clone();
		oppositeWing.position.x *= -1;
		terminal.add(oppositeWing);
		const roof = new THREE.Mesh(new THREE.BoxGeometry(17, 0.35, 6.2), terminalRoof);
		roof.position.y = 2.92;
		terminal.add(roof);
		const canopy = new THREE.Mesh(new THREE.BoxGeometry(18, 0.22, 1.15), material('#d5b46b', 0.5));
		canopy.position.set(0, 1.5, -3.15);
		terminal.add(canopy);
		const facade = new THREE.Mesh(new THREE.BoxGeometry(6.8, 1.65, 0.12), terminalGlass);
		facade.position.set(0, 1.35, -2.66);
		terminal.add(facade);
		for (let index = -3; index <= 3; index += 1) {
			const window = new THREE.Mesh(new THREE.BoxGeometry(0.92, 1.15, 0.08), terminalGlass);
			window.position.set(index * 1.18, 1.35, -2.62);
			terminal.add(window);
		}
		for (const wingSide of [-1, 1]) {
			const wingWindow = new THREE.Mesh(new THREE.BoxGeometry(3.3, 0.9, 0.1), terminalGlass);
			wingWindow.position.set(wingSide * 5.6, 1.02, -1.8);
			terminal.add(wingWindow);
		}
		const terminalSign = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.5, 0.08), material('#173e4c', 0.48));
		terminalSign.position.set(0, 2.1, -2.7);
		terminal.add(terminalSign);
		for (let index = -2; index <= 2; index += 1) {
			const entrancePost = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.45, 0.12), terminalRoof);
			entrancePost.position.set(index * 1.25, 0.7, -3.7);
			terminal.add(entrancePost);
		}

		for (const gateZ of [-3.6, -0.7, 2.2]) {
			const bridge = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.3, 0.72), material('#c5d0ca', 0.6));
			bridge.position.set(side * 10.4, 0.05, gateZ);
			group.add(bridge);
			const bridgeHead = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.65, 1.15), material('#d6e0d9', 0.5));
			bridgeHead.position.set(side * 8.7, 0.18, gateZ);
			group.add(bridgeHead);
		}

		const roadMaterial = new THREE.MeshStandardMaterial({ color: '#252c2e', roughness: 0.96, metalness: 0.01 });
		addGround(new THREE.Mesh(new THREE.PlaneGeometry(8, 29), roadMaterial), side * 26.2, -1.02, 1.5);
		for (let index = 0; index < 7; index += 1) {
			const parkingMark = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.025, 2), whiteMarkMaterial);
			addBox(parkingMark, side * (18.2 + (index % 2) * 2.1), -0.995, -10 + index * 3.4);
		}

		const serviceSurfaceMaterial = new THREE.MeshStandardMaterial({ color: '#5d6667', roughness: 0.94, metalness: 0.01 });
		const serviceRoadMaterial = new THREE.MeshStandardMaterial({ color: '#252c2e', roughness: 0.96, metalness: 0.01 });
		concreteSurfaceMaterials.push(serviceSurfaceMaterial, serviceRoadMaterial);
		addGround(new THREE.Mesh(new THREE.PlaneGeometry(19, 10), serviceSurfaceMaterial), side * 14.8, -1.025, 7.2);
		addGround(new THREE.Mesh(new THREE.PlaneGeometry(20, 2.2), serviceRoadMaterial), side * 15.8, -1.015, 12.5);
		for (let index = 0; index < 8; index += 1) {
			const parkingBay = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.025, 2.1), whiteMarkMaterial);
			addBox(parkingBay, side * (10.8 + (index % 4) * 2.7), -0.99, 5.8 + Math.floor(index / 4) * 2.7);
		}
		for (const dockZ of [2.3, 4.1]) {
			const loadingDock = new THREE.Mesh(new THREE.BoxGeometry(9.5, 0.38, 0.8), material('#4b5b5d', 0.84));
			addBox(loadingDock, side * 14, -0.55, dockZ);
			const dockDoor = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.25, 0.08), terminalGlass);
			addBox(dockDoor, side * (10.2 + (dockZ === 2.3 ? 0 : 2.4)), 0.05, dockZ + 0.45);
		}

		const cargoBuilding = new THREE.Mesh(new THREE.BoxGeometry(6.2, 2.5, 5.4), material('#687779', 0.86));
		addBox(cargoBuilding, side * 21.2, 0.25, 7.2);
		const cargoRoof = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.28, 5.8), terminalRoof);
		addBox(cargoRoof, side * 21.2, 1.6, 7.2);
		const cargoDoor = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.55, 3.4), terminalGlass);
		addBox(cargoDoor, side * 18.05, 0.05, 7.2);

		const rearHangar = new THREE.Mesh(new THREE.BoxGeometry(7.2, 3.1, 6.4), material('#536467', 0.88));
		addBox(rearHangar, side * 20.8, 0.55, 14.1);
		const rearHangarRoof = new THREE.Mesh(new THREE.BoxGeometry(7.6, 0.3, 6.8), terminalRoof);
		addBox(rearHangarRoof, side * 20.8, 2.25, 14.1);
		const rearHangarDoor = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.9, 4.8), terminalGlass);
		addBox(rearHangarDoor, side * 17.05, 0.55, 14.1);

		const fuelMaterial = material('#788487', 0.72);
		for (let index = 0; index < 3; index += 1) {
			const tank = new THREE.Mesh(new THREE.CylinderGeometry(0.78, 0.78, 1.8, 16), fuelMaterial);
			tank.position.set(side * (24.2 + (index % 2) * 1.8), -0.05, 7.1 + Math.floor(index / 2) * 2.2);
			group.add(tank);
			const tankTop = new THREE.Mesh(new THREE.CylinderGeometry(0.82, 0.82, 0.12, 16), terminalRoof);
			tankTop.position.set(tank.position.x, 0.88, tank.position.z);
			group.add(tankTop);
		}

		const vehicleBodyMaterial = material('#e1a34f', 0.62);
		for (let index = 0; index < 4; index += 1) {
			const vehicle = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.48, 1.7), vehicleBodyMaterial);
			addBox(vehicle, side * (11.2 + (index % 2) * 2.5), -0.54, 7 + Math.floor(index / 2) * 2.1);
			const vehicleCab = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.3, 0.55), terminalGlass);
			addBox(vehicleCab, side * (11.2 + (index % 2) * 2.5), -0.12, 6.65 + Math.floor(index / 2) * 2.1);
		}

		const poleMaterial = material('#566568', 0.66);
		for (let index = 0; index < 5; index += 1) {
			const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 3.8, 8), poleMaterial);
			pole.position.set(side * (9.8 + index * 3.4), 0.9, 10.4);
			group.add(pole);
			const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.18, 8, 6), lightMaterial);
			lamp.position.set(pole.position.x, 2.85, pole.position.z);
			group.add(lamp);
		}

		const towerBase = material('#738486', 0.84);
		const tower = new THREE.Group();
		tower.position.set(side * 25, -1.04, -3.5);
		group.add(tower);
		const towerStem = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.9, 5.8, 8), towerBase);
		towerStem.position.y = 2.9;
		tower.add(towerStem);
		const towerCab = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.12, 1.1, 8), terminalGlass);
		towerCab.position.y = 6.05;
		tower.add(towerCab);
		const towerRoof = new THREE.Mesh(new THREE.CylinderGeometry(1.42, 1.42, 0.18, 8), terminalRoof);
		towerRoof.position.y = 6.68;
		tower.add(towerRoof);
		const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.6, 8), lightMaterial);
		mast.position.y = 7.5;
		tower.add(mast);

		const hangar = new THREE.Mesh(new THREE.BoxGeometry(6, 3.2, 6), material('#667578', 0.84));
		addBox(hangar, side * 19, 0.55, -11);
		const hangarRoof = new THREE.Mesh(new THREE.BoxGeometry(7.4, 0.3, 6.4), terminalRoof);
		addBox(hangarRoof, side * 19, 2.25, -11);
		const hangarDoor = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.8, 4.2), terminalGlass);
		addBox(hangarDoor, side * 16.03, 0.45, -11);

		const fenceMaterial = new THREE.MeshStandardMaterial({ color: '#899694', roughness: 0.72, metalness: 0.32 });
		for (let index = 0; index < 13; index += 1) {
			const post = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.75, 0.06), fenceMaterial);
			addBox(post, side * (24 + (index % 2) * 2.8), -0.65, -15 + index * 2.4);
		}
		for (let index = 0; index < 11; index += 1) {
			const rearPost = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.85, 0.06), fenceMaterial);
			addBox(rearPost, side * (8.5 + index * 3.2), -0.6, 17);
			if (index < 10) {
				const fenceRail = new THREE.Mesh(new THREE.BoxGeometry(3.1, 0.04, 0.04), fenceMaterial);
				addBox(fenceRail, side * (10.05 + index * 3.2), -0.15, 17);
			}
		}
		group.position.z = z;
		return group;
	}

	function makeCityBuilding(index: number): THREE.Group {
		const group = new THREE.Group();
		const width = 2.4 + (index % 3) * 1.1;
		const depth = 2.8 + (index % 2) * 1.2;
		const height = 3.5 + (index % 5) * 1.15;
		const body = new THREE.Mesh(new THREE.BoxGeometry(width, height, depth), material(index % 2 ? '#456b78' : '#6c8e91', 0.58));
		body.position.y = height / 2 - 1;
		group.add(body);
		const podium = new THREE.Mesh(new THREE.BoxGeometry(width + 0.42, 0.55, depth + 0.42), material('#385764', 0.66));
		podium.position.y = -0.72;
		group.add(podium);
		const roof = new THREE.Mesh(new THREE.BoxGeometry(width + 0.34, 0.22, depth + 0.34), material(index % 3 ? '#d2a36f' : '#b9d0cb', 0.55));
		roof.position.y = height - 0.88;
		group.add(roof);
		const windowMaterial = new THREE.MeshStandardMaterial({ color: '#c3e7e4', emissive: '#76b9bd', emissiveIntensity: 0.28, roughness: 0.38 });
		for (const side of [-1, 1]) {
			for (let row = 0; row < Math.min(6, Math.floor(height)); row += 1) {
				const window = new THREE.Mesh(new THREE.BoxGeometry(width * 0.68, 0.2, 0.035), windowMaterial);
				window.position.set(0, -0.18 + row * 0.82, side * (depth / 2 + 0.02));
				group.add(window);
			}
		}
		const rooftop = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.8, 8), material('#d49b5a', 0.42));
		rooftop.position.y = height - 0.38;
		group.add(rooftop);
		if (index % 3 === 0) {
			const roofPod = new THREE.Mesh(new THREE.BoxGeometry(width * 0.34, 0.7, depth * 0.32), material('#7d9a9a', 0.5));
			roofPod.position.set(width * 0.16, height - 0.46, depth * 0.06);
			group.add(roofPod);
		}
		if (index % 4 === 1) {
			const sideTower = new THREE.Mesh(new THREE.BoxGeometry(width * 0.28, height * 0.62, depth * 0.36), material('#547681', 0.52));
			sideTower.position.set(-width * 0.28, height * 0.31 - 1, depth * 0.08);
			group.add(sideTower);
		}
		if (index % 5 === 2) {
			const antenna = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.1, 6), material('#e1b969', 0.45));
			antenna.position.set(width * 0.2, height + 0.45, 0);
			group.add(antenna);
		}
		const side = index % 2 ? 1 : -1;
		group.position.set(side * (10 + (index % 3) * 1.8), 0, -28 - index * 4.3);
		return group;
	}

	function makeParkedAircraft(x: number, z: number, rotation = 0): THREE.Group {
		const parked = new THREE.Group();
		parked.position.set(x, -0.55, z);
		parked.rotation.y = rotation;
		parked.visible = false;
		return parked;
	}

	function loadParkedAircraftAssets(): void {
		let assetQueue = Promise.resolve();
		const assetPromises = new Map<string, Promise<THREE.Object3D>>();
		parkedAircraftObjects.forEach((parked, index) => {
			const asset = parkedAircraftAssets[index % parkedAircraftAssets.length];
			let assetPromise = assetPromises.get(asset);
			if (!assetPromise) {
				assetPromise = assetQueue.then(() => aircraftLoader.loadAsync(asset).then((gltf) => gltf.scene));
				assetPromises.set(asset, assetPromise);
				assetQueue = assetPromise.then(() => undefined, () => undefined);
			}
			assetPromise.then((sourceScene) => {
				const model = cloneSkeleton(sourceScene) as THREE.Group;
				model.position.set(0, 0, 0);
				normalizeAircraftModel(model);
				model.traverse((child) => {
					if (!(child instanceof THREE.Mesh)) return;
					child.castShadow = false;
					child.receiveShadow = false;
				});
				parked.clear();
				parked.add(model);
				parked.userData.opacity = undefined;
				parked.visible = true;
			}).catch(() => {
				parked.visible = false;
			});
		});
	}

	function addContinuousRunwayBase(z: number, x: number, length = 200): void {
		const group = new THREE.Group();
		group.position.set(x, 0, z);
		const halfLength = length / 2;

		const runwayMaterial = new THREE.MeshStandardMaterial({ color: '#4f5355', roughness: 0.97, metalness: 0.01 });
		runwaySurfaceMaterials.push(runwayMaterial);
		const runway = new THREE.Mesh(new THREE.PlaneGeometry(18, length), runwayMaterial);
		runway.rotation.x = -Math.PI / 2;
		runway.position.y = -0.54;
		runway.receiveShadow = true;
		group.add(runway);

		const shoulderMaterial = new THREE.MeshStandardMaterial({ color: '#85888a', roughness: 0.94, metalness: 0.01 });
		concreteSurfaceMaterials.push(shoulderMaterial);
		for (const shoulderX of [-10.2, 10.2]) {
			const shoulder = new THREE.Mesh(new THREE.PlaneGeometry(1.5, length), shoulderMaterial);
			shoulder.rotation.x = -Math.PI / 2;
			shoulder.position.set(shoulderX, -0.535, 0);
			shoulder.receiveShadow = true;
			group.add(shoulder);
		}

		const markingMaterial = new THREE.MeshStandardMaterial({ color: '#eee9d4', roughness: 0.82, metalness: 0.01 });
		for (const edgeX of [-8.35, 8.35]) {
			const edgeLine = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.035, length), markingMaterial);
			edgeLine.position.set(edgeX, -0.495, 0);
			group.add(edgeLine);
		}
		const centerMarkCount = Math.max(1, Math.ceil((length - 24) / 12.5));
		for (let index = 0; index < centerMarkCount; index += 1) {
			const centerMark = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.04, 5.2), markingMaterial);
			centerMark.position.set(0, -0.492, -halfLength + 12 + index * 12.5);
			group.add(centerMark);
		}
		for (const thresholdZ of [-halfLength + 8, halfLength - 8]) {
			for (let index = 0; index < 6; index += 1) {
				const thresholdMark = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.04, 0.5), markingMaterial);
				thresholdMark.position.set(-6.2 + index * 2.48, -0.492, thresholdZ);
				group.add(thresholdMark);
			}
		}

		const lightMaterial = new THREE.MeshStandardMaterial({ color: '#f8df9b', emissive: '#f8df9b', emissiveIntensity: 0.85 });
		const centerLightMaterial = new THREE.MeshStandardMaterial({ color: '#f5f5e8', emissive: '#fffde2', emissiveIntensity: 0.7 });
		const lightCount = Math.max(1, Math.floor(length / 10));
		for (let index = 0; index < lightCount; index += 1) {
			for (const lightX of [-8.85, 8.85]) {
				const edgeLight = new THREE.Mesh(new THREE.SphereGeometry(0.11, 8, 6), lightMaterial);
				edgeLight.position.set(lightX, -0.39, -halfLength + 5 + index * 10);
				group.add(edgeLight);
			}
		}
		for (let index = 0; index < lightCount; index += 1) {
			const centerLight = new THREE.Mesh(new THREE.SphereGeometry(0.075, 8, 6), centerLightMaterial);
			centerLight.position.set(0, -0.39, -halfLength + 5 + index * 10);
			group.add(centerLight);
		}

		scene.add(group);
		runwayObjects.push(group);
	}
	function loadRegionalAirports(): void {
		if (regionalAirportLoadStarted || regionalAirportsLoaded || !scene) return;
		regionalAirportLoadStarted = true;
		aircraftLoader.load(
			assetPath('/assets/airport/airport-clean.glb'),
			(gltf) => {
				regionalAirportsLoaded = true;
				proceduralAirportObjects.forEach((airport) => (airport.visible = false));
				for (const runway of runwayObjects) runway.visible = false;
				for (const runwayZ of [-18, -153]) {
					const isArrivalRunway = runwayZ === -153;
					const runwayCenterZ = isArrivalRunway ? -139.5 : runwayZ;
					const runwayLength = isArrivalRunway ? 173 : 200;
					addContinuousRunwayBase(runwayCenterZ, 12, runwayLength);
					addContinuousRunwayBase(runwayCenterZ, 36, runwayLength);
				}

				const prepareAirport = (showRunway: boolean): THREE.Group => {
					const airport = cloneSkeleton(gltf.scene) as THREE.Group;
					fitAirportModel(airport);
					airport.traverse((child) => {
						if (!(child instanceof THREE.Mesh)) return;
						const sourceMaterials = Array.isArray(child.material) ? child.material : [child.material];
						const hidePurpleStaticAircraft = sourceMaterials.some((item) => item.name === 'Gray_Glass_1');
						const airportMaterials = sourceMaterials.map((source) => source.clone());
						child.material = Array.isArray(child.material) ? airportMaterials : airportMaterials[0];
						if (hidePurpleStaticAircraft || (!showRunway && airportMaterials.some((item) => item.name.startsWith('Asphalt')))) child.visible = false;
						child.castShadow = false;
						child.receiveShadow = true;
					});
					return airport;
				};

				const registerAirport = (airport: THREE.Group): void => {
					scene.add(airport);
					airportObjects.push(airport);
				};

				const addDepartureAirport = (): void => {
					const airport = prepareAirport(false);
					airport.rotation.y += Math.PI / 2;
					airport.position.z += -18;
					registerAirport(airport);
				};

				const addArrivalAirport = (mirrored = false): void => {
					const airport = prepareAirport(true);
					airport.rotation.y += Math.PI / 2;
					airport.position.z += -153 - 70;
					if (mirrored) {
						airport.rotation.y += Math.PI;
						airport.rotation.y += Math.PI / 2;
						airport.position.y += 0.05;
						airport.position.x += 48;
					}
					registerAirport(airport);
				};

				addDepartureAirport();
				addArrivalAirport();
				addArrivalAirport(true);
				updateScene();
			},
			undefined,
			() => {
				regionalAirportLoadStarted = false;
			}
		);
	}

	function fitAirportModel(model: THREE.Object3D): void {
		model.updateMatrixWorld(true);
		let bounds = new THREE.Box3().setFromObject(model);
		const size = bounds.getSize(new THREE.Vector3());
		const horizontalSize = Math.max(size.x, size.z) || 1;
		model.rotation.y = Math.PI / 2;
		model.scale.setScalar(200 / horizontalSize);
		model.updateMatrixWorld(true);
		bounds = new THREE.Box3().setFromObject(model);
		const center = bounds.getCenter(new THREE.Vector3());
		model.position.set(-center.x, -bounds.min.y + 0.04, -center.z);
		model.updateMatrixWorld(true);

		let runwayBounds: THREE.Box3 | undefined;
		let runwayLength = 0;
		model.traverse((child) => {
			if (!(child instanceof THREE.Mesh)) return;
			const materials = Array.isArray(child.material) ? child.material : [child.material];
			if (!materials.some((item) => item.name === 'Asphalt_New')) return;
			const candidateBounds = new THREE.Box3().setFromObject(child);
			const candidateSize = candidateBounds.getSize(new THREE.Vector3());
			const candidateLength = Math.max(candidateSize.x, candidateSize.z);
			if (candidateLength > runwayLength) {
				runwayLength = candidateLength;
				runwayBounds = candidateBounds;
			}
		});
		if (runwayBounds) {
			model.position.x -= runwayBounds.getCenter(new THREE.Vector3()).x;
			model.position.y += -0.52 - runwayBounds.max.y;
		}
	}

	function normalizeBirdModel(model: THREE.Object3D): void {
		const bounds = new THREE.Box3().setFromObject(model);
		const size = bounds.getSize(new THREE.Vector3());
		const center = bounds.getCenter(new THREE.Vector3());
		const longestSide = Math.max(size.x, size.y, size.z) || 1;
		model.scale.setScalar(1.8 / longestSide);
		model.position.set(-center.x * model.scale.x, -center.y * model.scale.y, -center.z * model.scale.z);
		model.rotation.y = Math.PI;
	}

	function setBirdOpacity(bird: THREE.Group, opacity: number): void {
		const nextOpacity = Math.max(0, Math.min(1, opacity));
		if (bird.userData.opacity === nextOpacity) return;
		bird.userData.opacity = nextOpacity;
		bird.visible = nextOpacity > 0.01;
		for (const item of (bird.userData.materials as THREE.Material[] | undefined) ?? []) {
			item.transparent = true;
			item.opacity = nextOpacity;
			item.depthWrite = nextOpacity > 0.92;
		}
	}

	function loadBirdAsset(bird: THREE.Group, asset: string): void {
		let assetPromise = birdAssetPromises.get(asset);
		if (!assetPromise) {
			assetPromise = birdAssetLoadQueue.then(() => birdLoader.loadAsync(asset).then((gltf) => ({ scene: gltf.scene, animations: gltf.animations })));
			birdAssetLoadQueue = assetPromise.then(() => undefined, () => undefined);
			birdAssetPromises.set(asset, assetPromise);
		}
		assetPromise.then(({ scene: sourceScene, animations }) => {
			const model = cloneSkeleton(sourceScene);
			normalizeBirdModel(model);
			const materials: THREE.Material[] = [];
			model.traverse((child) => {
				if (!(child instanceof THREE.Mesh)) return;
				child.castShadow = false;
				child.receiveShadow = false;
				const childMaterials = Array.isArray(child.material) ? child.material : [child.material];
				materials.push(...childMaterials);
			});
			bird.clear();
			bird.add(model);
			bird.userData.materials = materials;
			bird.userData.opacity = undefined;
			const mixer = new THREE.AnimationMixer(model);
			const flightClip = animations.find((clip) => clip.name.toLowerCase() === 'fly') ?? animations.find((clip) => clip.name.toLowerCase() === 'glide');
			if (flightClip) {
				const action = mixer.clipAction(flightClip);
				action.setLoop(THREE.LoopRepeat, Infinity);
				action.play();
			}
			bird.userData.mixer = mixer;
			birdMixers.push(mixer);
			updateScene();
		}).catch(() => {
			bird.userData.assetFailed = true;
		});
	}

	function makeBird(): THREE.Group {
		return new THREE.Group();
	}

	function makeCloudDeck(): THREE.Group {
		const group = new THREE.Group();
		for (let index = 0; index < 8; index += 1) {
			const cloudMaterial = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.78, depthWrite: false, depthTest: true, alphaTest: 0.04, side: THREE.DoubleSide });
			cloudDeckMaterials.push(cloudMaterial);
			const layer = new THREE.Mesh(new THREE.PlaneGeometry(46, 34), cloudMaterial);
			layer.rotation.x = -Math.PI / 2;
			layer.position.set((index % 2 ? 1 : -1) * 18, 1.15 + (index % 3) * 0.16, -20 - index * 21);
			layer.rotation.z = (index % 3 - 1) * 0.08;
			layer.renderOrder = -1;
			group.add(layer);
		}
		return group;
	}

	function makeSunRays(rightSide = false): THREE.Group {
		const group = new THREE.Group();
		const rayCanvas = document.createElement('canvas');
		rayCanvas.width = 256;
		rayCanvas.height = 512;
		const context = rayCanvas.getContext('2d');
		if (!context) return group;
		const rayGradient = context.createLinearGradient(0, 0, 0, rayCanvas.height);
		rayGradient.addColorStop(0, 'rgba(255,214,116,0.52)');
		rayGradient.addColorStop(0.38, 'rgba(255,214,116,0.22)');
		rayGradient.addColorStop(1, 'rgba(255,214,116,0)');
		context.fillStyle = rayGradient;
		context.fillRect(0, 0, rayCanvas.width, rayCanvas.height);
		const edgeGradient = context.createLinearGradient(0, 0, rayCanvas.width, 0);
		edgeGradient.addColorStop(0, 'rgba(255,255,255,0)');
		edgeGradient.addColorStop(0.5, 'rgba(255,255,255,1)');
		edgeGradient.addColorStop(1, 'rgba(255,255,255,0)');
		context.globalCompositeOperation = 'destination-in';
		context.fillStyle = edgeGradient;
		context.fillRect(0, 0, rayCanvas.width, rayCanvas.height);
		const rayTexture = new THREE.CanvasTexture(rayCanvas);
		for (const [index, rotation] of [-0.22, -0.1, 0.08, 0.2].entries()) {
			const rayMaterial = new THREE.MeshBasicMaterial({
				map: rayTexture,
				color: '#ffd66f',
				transparent: true,
				opacity: 0.14,
				depthWrite: false,
				depthTest: false,
				blending: THREE.AdditiveBlending,
				side: THREE.DoubleSide
			});
			const ray = new THREE.Mesh(new THREE.PlaneGeometry(7 + index * 1.5, 28 + index * 3), rayMaterial);
			ray.position.set(rightSide ? 13 + index * 5.8 : -13 + index * 5.8, 10.5, -54 - index * 8);
			ray.rotation.z = rotation;
			ray.renderOrder = -1;
			group.add(ray);
		}
		return group;
	}

	function sourceValues(): Array<number | null> {
		return normalizedSeries.length ? normalizedSeries : Array.from({ length: timelineLength }, () => normalizedValue);
	}

	function smoothedFlightValues(values: Array<number | null>): Array<number | null> {
		return values.map((value, index) => {
			const nearby = values.slice(Math.max(0, index - 1), Math.min(values.length, index + 2)).filter((item): item is number => item !== null);
			return nearby.length ? nearby.reduce((sum, item) => sum + item, 0) / nearby.length : value;
		});
	}

	function createTrail(): void {
		const pointCount = Math.max(3, (normalizedSeries.length || timelineLength) + 1);
		const positions = new Float32Array(pointCount * 3);
		const ribbonPositions = new Float32Array(pointCount * 2 * 3);
		const ribbonIndices: number[] = [];
		for (let index = 0; index < pointCount - 1; index += 1) {
			const left = index * 2;
			const right = left + 1;
			const nextLeft = left + 2;
			const nextRight = left + 3;
			ribbonIndices.push(left, right, nextRight, left, nextRight, nextLeft);
		}
		const trailGeometry = new THREE.BufferGeometry();
		const trajectoryGeometry = new THREE.BufferGeometry();
		trailGeometry.setAttribute('position', new THREE.BufferAttribute(ribbonPositions, 3));
		trailGeometry.setIndex(ribbonIndices);
		trajectoryGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
		trailLine = new THREE.Mesh(
			trailGeometry,
			new THREE.MeshBasicMaterial({ color: planeGlow, transparent: true, opacity: 0.34, depthWrite: false, side: THREE.DoubleSide })
		);
		trajectoryLine = new THREE.Line(trajectoryGeometry, new THREE.LineBasicMaterial({ color: '#fff5ce', transparent: true, opacity: 0.34, linewidth: 1 }));
		trailLine.frustumCulled = false;
		trajectoryLine.frustumCulled = false;
		trailLine.renderOrder = 1;
		trajectoryLine.renderOrder = 0;
		trajectoryLine.material.depthWrite = false;
		scene.add(trajectoryLine, trailLine);
	}
	function worldZ(phase: number): number {
		if (phase <= graphBeginsProgress) {
			return THREE.MathUtils.lerp(10, departureEndZ, phase / graphBeginsProgress);
		}
		if (phase <= graphEndsProgress) {
			return THREE.MathUtils.lerp(departureEndZ, graphEndZ, (phase - graphBeginsProgress) / (graphEndsProgress - graphBeginsProgress));
		}
		return THREE.MathUtils.lerp(graphEndZ, arrivalEndZ, (phase - graphEndsProgress) / (1 - graphEndsProgress));
	}

	function altitudeForValue(value: number | null): number {
		if (value === null) return airborneHeight;
		return airborneHeight + Math.max(-1.7, Math.min(2.3, ((value - 100) / 100) * 2.5));
	}

	function amplifiedFlightAltitude(value: number | null): number {
		if (value === null) return airborneHeight;
		const normalizedDelta = (value - 100) / 100;
		const boundedDelta = Math.min(1.5, Math.abs(normalizedDelta));
		const amplifiedDelta = Math.sign(normalizedDelta) * Math.pow(boundedDelta, 0.62);
		return airborneHeight + Math.max(-3.6, Math.min(4.6, amplifiedDelta * 3.8));
	}

	function smoothStep(value: number): number {
		const clamped = Math.max(0, Math.min(1, value));
		return clamped * clamped * (3 - 2 * clamped);
	}

	function interpolatedValueAt(values: Array<number | null>, phase: number): number | null {
		if (!values.length) return normalizedValue;
		const graphFraction = Math.max(0, Math.min(1, (phase - graphBeginsProgress) / (graphEndsProgress - graphBeginsProgress)));
		const position = graphFraction * Math.max(0, values.length - 1);
		const lowerIndex = Math.floor(position);
		const upperIndex = Math.min(values.length - 1, lowerIndex + 1);
		const lower = values[lowerIndex];
		const upper = values[upperIndex];
		if (lower === null) return upper;
		if (upper === null) return lower;
		return lower + (upper - lower) * (position - lowerIndex);
	}

	function interpolatedValue(values: Array<number | null>): number | null {
		return interpolatedValueAt(values, progress);
	}

	function interpolatedNormalizedValue(): number | null {
		return interpolatedValue(sourceValues());
	}

	function interpolatedFlightValue(): number | null {
		return interpolatedValue(smoothedFlightValues(sourceValues()));
	}

	function flightAltitudeAt(phase: number, flightValues: Array<number | null>): number {
		const flags = phaseFlags(phase);
		const firstCruiseAltitude = amplifiedFlightAltitude(flightValues[0] ?? normalizedValue);
		const finalCruiseAltitude = amplifiedFlightAltitude(flightValues[flightValues.length - 1] ?? normalizedValue);
		const cruiseAltitude = amplifiedFlightAltitude(interpolatedValueAt(flightValues, phase));
		if (flags.ascent) {
			const takeoffFraction = smoothStep((phase - flightPhases.departureEnd) / (flightPhases.graphBegins - flightPhases.departureEnd));
			return runwayPlaneY + (firstCruiseAltitude - runwayPlaneY) * takeoffFraction;
		}
		if (flags.cruise) return cruiseAltitude;
		if (flags.descent) {
			const descentFraction = smoothStep((phase - flightPhases.graphEnds) / (flightPhases.descentEnd - flightPhases.graphEnds));
			return finalCruiseAltitude + (runwayPlaneY - finalCruiseAltitude) * descentFraction;
		}
		return runwayPlaneY;
	}

	function updateTrail(): void {
		if (!trailLine || !trajectoryLine) return;
		const values = sourceValues();
		const flightValues = smoothedFlightValues(values);
		const trajectory = trajectoryLine.geometry.getAttribute('position') as THREE.BufferAttribute;
		const trail = trailLine.geometry.getAttribute('position') as THREE.BufferAttribute;
		const graphFraction = Math.max(0, Math.min(1, (progress - graphBeginsProgress) / (graphEndsProgress - graphBeginsProgress)));
		const trailWidth = 1.8;
		const trailOffset = 0.8;
		for (let index = 0; index < values.length; index += 1) {
			const fraction = index / Math.max(1, values.length - 1);
			const phase = graphBeginsProgress + fraction * (graphEndsProgress - graphBeginsProgress);
			const z = worldZ(phase);
			const trailY = amplifiedFlightAltitude(flightValues[index]) - trailOffset;
			trajectory.setXYZ(index, flightLaneX, altitudeForValue(values[index]), z);
			trail.setXYZ(index * 2, flightLaneX - trailWidth / 2, trailY, z);
			trail.setXYZ(index * 2 + 1, flightLaneX + trailWidth / 2, trailY, z);
		}
		const currentValue = interpolatedNormalizedValue();
		const currentFlightValue = interpolatedFlightValue();
		const currentPhase = graphBeginsProgress + graphFraction * (graphEndsProgress - graphBeginsProgress);
		const endpoint = values.length;
		const endpointZ = worldZ(currentPhase);
		const endpointY = amplifiedFlightAltitude(currentFlightValue) - trailOffset;
		trajectory.setXYZ(endpoint, flightLaneX, altitudeForValue(currentValue), endpointZ);
		trail.setXYZ(endpoint * 2, flightLaneX - trailWidth / 2, endpointY, endpointZ);
		trail.setXYZ(endpoint * 2 + 1, flightLaneX + trailWidth / 2, endpointY, endpointZ);
		trajectory.needsUpdate = true;
		trail.needsUpdate = true;
		const visibleSegments = Math.max(1, Math.min(values.length, Math.ceil(graphFraction * values.length)));
		trailLine.geometry.setDrawRange(0, visibleSegments * 6);
	}
	function setObjectOpacity(objects: THREE.Object3D[], opacity: number): void {
		for (const object of objects) {
			if (object.userData.opacity === opacity) continue;
			object.userData.opacity = opacity;
			object.visible = opacity > 0.01;
			object.traverse((child) => {
				if (!(child instanceof THREE.Mesh)) return;
				const materials = Array.isArray(child.material) ? child.material : [child.material];
				for (const item of materials) {
					if ('opacity' in item) {
						item.transparent = true;
						item.opacity = opacity;
						item.depthWrite = opacity > 0.92;
					}
				}
			});
		}
	}

	function makeTerrain(): THREE.Group {
		const group = new THREE.Group();
		const terrainWidth = 320;
		const terrainDepth = 420;
		const terrainCenterZ = -100;
		const terrainTopY = -0.62;
		const terrainTexture = environmentTextureLoader.load(assetPath('/assets/terrain/02-mixed-grass-dirt.svg?v=2'));
		terrainTexture.colorSpace = THREE.SRGBColorSpace;
		terrainTexture.wrapS = THREE.ClampToEdgeWrapping;
		terrainTexture.wrapT = THREE.ClampToEdgeWrapping;
		terrainTexture.needsUpdate = true;

		const terrainSideMaterial = new THREE.MeshStandardMaterial({ color: '#6b593d', roughness: 1, metalness: 0 });
		const terrainTopMaterial = new THREE.MeshStandardMaterial({
			map: terrainTexture,
			color: '#ffffff',
			roughness: 0.98,
			metalness: 0
		});
		const terrainBlock = new THREE.Mesh(
			new THREE.BoxGeometry(terrainWidth, 2.6, terrainDepth),
			[terrainSideMaterial, terrainSideMaterial, terrainSideMaterial, terrainSideMaterial, terrainSideMaterial, terrainSideMaterial]
		);
		terrainBlock.position.set(0, terrainTopY - 1.34, terrainCenterZ);
		terrainBlock.receiveShadow = true;
		group.add(terrainBlock);

		const terrainSurface = new THREE.Mesh(new THREE.PlaneGeometry(terrainWidth, terrainDepth), terrainTopMaterial);
		terrainSurface.rotation.x = -Math.PI / 2;
		terrainSurface.position.set(0, terrainTopY, terrainCenterZ);
		terrainSurface.receiveShadow = true;
		group.add(terrainSurface);
		return group;
	}

	function createWorld(): void {
		scene = new THREE.Scene();
		scene.background = color('#a9def5');
		scene.fog = new THREE.Fog('#a9def5', 42, 220);

		const hemiLight = new THREE.HemisphereLight('#e5f7ff', '#54786d', 2.2);
		scene.add(hemiLight);
		const sun = new THREE.DirectionalLight('#fff3d1', 3.3);
		sun.position.set(-20, 35, 15);
		sun.castShadow = true;
		scene.add(sun);

		groundObject = makeTerrain();
		scene.add(groundObject);

		const cloudDeck = makeCloudDeck();
		scene.add(cloudDeck);
		cloudDeckObjects.push(cloudDeck);

		const rightCloudDeck = makeCloudDeck();
		rightCloudDeck.position.x = flightLaneX;
		scene.add(rightCloudDeck);
		cloudDeckObjects.push(rightCloudDeck);

		for (const airportZ of [-7, -160]) {
			const airportSide = airportZ > -50 ? 1 : -1;
			for (let index = 0; index < 3; index += 1) {
				const parked = makeParkedAircraft(airportSide * (11 + index * 1.8), airportZ + (index - 1) * 5.2, airportSide < 0 ? Math.PI : 0);
				scene.add(parked);
				parkedAircraftObjects.push(parked);
			}
		}


		for (let index = 0; index < 20; index += 1) {
			const cloud = new THREE.Group();
			const cloudMaterial = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.68, depthWrite: false, depthTest: true, alphaTest: 0.04, side: THREE.DoubleSide });
			distantCloudMaterials.push(cloudMaterial);
			const cloudCard = new THREE.Mesh(new THREE.PlaneGeometry(8.5 + (index % 3) * 2.4, 4.8 + (index % 2) * 1.4), cloudMaterial);
			cloudCard.position.z = 0.2;
			cloud.add(cloudCard);
			if (index % 2 === 0) {
				const crossCard = new THREE.Mesh(new THREE.PlaneGeometry(7.2, 4.2), cloudMaterial);
				crossCard.rotation.y = Math.PI / 2;
				crossCard.position.z = -0.12;
				cloud.add(crossCard);
			}
			cloud.position.set((index % 2 ? 1 : -1) * (9 + (index % 3) * 4.5), 5.2 + (index % 4) * 0.9, -30 - index * 7.8);
			cloud.userData.baseX = cloud.position.x;
			cloud.scale.setScalar(0.58 + (index % 3) * 0.14);
			scene.add(cloud);
			cloudObjects.push(cloud);
		}
		const sunRays = makeSunRays();
		scene.add(sunRays);
		sunRayObjects.push(sunRays);

		const crowdStrikeMarker = eventMarkers.find((marker) => marker.label === 'CrowdStrike outage');
		const april2024Index = Math.max(0, (crowdStrikeMarker?.index ?? 3) - 3);
		const april2024Phase = graphBeginsProgress + (april2024Index / Math.max(1, timelineLength - 1)) * (graphEndsProgress - graphBeginsProgress);
		const rightSunRays = makeSunRays(true);
		rightSunRays.position.set(flightLaneX, 0, worldZ(april2024Phase) + 66);
		scene.add(rightSunRays);
		sunRayObjects.push(rightSunRays);

		const birdPlacements = [
			{ type: 0, flock: 'left', x: -5.4, y: 4.0, z: -48, start: flightPhases.graphBegins + 0.06, end: flightPhases.graphBegins + 0.42 },
			{ type: 0, flock: 'left', x: -6.6, y: 4.4, z: -52, start: flightPhases.graphBegins + 0.08, end: flightPhases.graphBegins + 0.46 },
			{ type: 0, flock: 'left', x: -7.8, y: 4.8, z: -56, start: flightPhases.graphBegins + 0.1, end: flightPhases.graphBegins + 0.5 },
			{ type: 1, flock: 'right', x: 5.2, y: 4.0, z: -52, start: flightPhases.graphBegins + 0.08, end: flightPhases.graphBegins + 0.46 },
			{ type: 1, flock: 'right', x: 6.8, y: 4.4, z: -58, start: flightPhases.graphBegins + 0.12, end: flightPhases.graphBegins + 0.52 },
			{ type: 1, flock: 'right', x: 8.4, y: 4.8, z: -64, start: flightPhases.graphBegins + 0.16, end: flightPhases.graphBegins + 0.58 }
		];
		const march2018Index = timelineMonths.indexOf('2018-03');
		const march2018Phase = march2018Index >= 0
			? flightPhases.graphBegins + (march2018Index / Math.max(1, timelineLength - 1)) * (flightPhases.graphEnds - flightPhases.graphBegins)
			: undefined;
		const graphBeginsZ = worldZ(flightPhases.graphBegins);
		const march2018BirdPlacements = march2018Phase === undefined
			? []
			: birdPlacements.map((placement) => {
				const startOffset = placement.start - flightPhases.graphBegins;
				const endOffset = placement.end - flightPhases.graphBegins;
				const compactStart = march2018Phase - 0.04 + (startOffset - 0.06) * 0.16;
				const compactEnd = march2018Phase - 0.04 + (endOffset - 0.06) * 0.16;
				return {
					...placement,
					z: worldZ(march2018Phase) + (placement.z - graphBeginsZ),
					start: compactStart,
					end: compactEnd
				};
			});
		for (const placement of [...birdPlacements, ...march2018BirdPlacements]) {
			const bird = makeBird();
			bird.userData.asset = migratoryBirdAssets[placement.type === 1 ? 1 : 0];
			bird.position.set(flightLaneX + placement.x, placement.y, placement.z);
			bird.userData.basePosition = bird.position.clone();
			bird.userData.flightPhase = (placement.flock === 'left' ? 0 : Math.PI) + placement.x * 0.04;
			bird.userData.formationOffset = (placement.x - 6.8) * 0.12;
			bird.userData.start = placement.start;
			bird.userData.end = placement.end;
			scene.add(bird);
			birdObjects.push(bird);
		}

		plane = new THREE.Group();
		plane.visible = false;
		plane.castShadow = true;
		scene.add(plane);

		for (const marker of sceneEventMarkers) {
			const label = makeEventLabel(marker.label);
			scene.add(label);
			eventLabels.push(label);
		}
		createTrail();
	}

	function loadAircraftAsset(url: string): void {
		if (!plane || !url) return;
		const token = ++aircraftLoadToken;
		loadedAircraftAsset = url;
		aircraftAssetLoaded = false;
		aircraftLoader.load(
			url,
			(gltf) => {
				if (token !== aircraftLoadToken || !plane) return;
				const model = gltf.scene;
				model.position.set(0, 0, 0);
				normalizeAircraftModel(model);
				model.traverse((child) => {
					if (!(child instanceof THREE.Mesh)) return;
					child.castShadow = true;
					child.receiveShadow = true;
				});
				plane.clear();
				planeMaterials = [];
				plane.add(model);
				plane.visible = true;
				aircraftAssetLoaded = true;
				loadRegionalAirports();
				window.setTimeout(() => loadEnvironmentAssets(), 1200);
				updateScene();
			},
			undefined,
			() => {
				if (token === aircraftLoadToken) aircraftAssetLoaded = false;
			}
		);
	}

	function resize(): void {
		if (!host || !renderer || !camera) return;
		const width = Math.max(1, host.clientWidth);
		const height = Math.max(260, Math.min(560, width * 0.48));
		renderer.setSize(width, height, false);
		renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.35));
		camera.aspect = width / height;
		camera.updateProjectionMatrix();
	}

	function phaseFlags(value: number) {
		return {
			departure: value < flightPhases.departureEnd,
			ascent: value >= flightPhases.departureEnd && value < flightPhases.graphBegins,
			cruise: value >= flightPhases.graphBegins && value < flightPhases.graphEnds,
			descent: value >= flightPhases.graphEnds && value < flightPhases.descentEnd,
			arrival: value >= flightPhases.descentEnd
		};
	}

	function beginCameraDrag(event: PointerEvent): void {
		if (event.pointerType !== 'mouse' || event.button !== 0) return;
		cameraPointerId = event.pointerId;
		lastPointerX = event.clientX;
		lastPointerY = event.clientY;
		cameraDragging = true;
		canvas?.setPointerCapture(event.pointerId);
	}

	function moveCameraDrag(event: PointerEvent): void {
		updatePlaneHover(event);
		if (cameraPointerId !== event.pointerId) return;
		const deltaX = event.clientX - lastPointerX;
		const deltaY = event.clientY - lastPointerY;
		lastPointerX = event.clientX;
		lastPointerY = event.clientY;
		cameraOrbitYaw -= deltaX * 0.008;
		cameraOrbitPitch = THREE.MathUtils.clamp(cameraOrbitPitch + deltaY * 0.006, -0.85, 0.85);
	}

	function updatePlaneHover(event: PointerEvent): void {
		if (!canvas || !camera || !plane || event.pointerType !== 'mouse') return;
		const bounds = canvas.getBoundingClientRect();
		const pointerX = event.clientX - bounds.left;
		const pointerY = event.clientY - bounds.top;
		pointer.x = (pointerX / Math.max(1, bounds.width)) * 2 - 1;
		pointer.y = -(pointerY / Math.max(1, bounds.height)) * 2 + 1;
		raycaster.setFromCamera(pointer, camera);
		const raycastHit = raycaster.intersectObject(plane, true).length > 0;
		projectedPlanePosition.setFromMatrixPosition(plane.matrixWorld).project(camera);
		const planeX = ((projectedPlanePosition.x + 1) / 2) * bounds.width;
		const planeY = ((1 - projectedPlanePosition.y) / 2) * bounds.height;
		const projectedHit = Math.hypot(pointerX - planeX, pointerY - planeY) <= Math.min(76, Math.max(42, bounds.width * 0.055));
		planeHovered = plane.visible && (raycastHit || projectedHit);
	}

	function clearPlaneHover(): void {
		planeHovered = false;
	}

	function endCameraDrag(event?: PointerEvent): void {
		if (event && cameraPointerId !== event.pointerId) return;
		cameraPointerId = null;
		cameraDragging = false;
	}

	function zoomCamera(event: WheelEvent): void {
		event.preventDefault();
		cameraZoom = THREE.MathUtils.clamp(cameraZoom * Math.exp(event.deltaY * 0.001), 0.55, 1.85);
	}

	function resetCameraView(): void {
		cameraOrbitYaw = 0;
		cameraOrbitPitch = 0;
		cameraZoom = 1;
	}

	function updateTooltipPosition(): void {
		if (!host || !canvas || !camera || !plane) return;
		const canvasBounds = canvas.getBoundingClientRect();
		const hostBounds = host.getBoundingClientRect();
		projectedPlanePosition.setFromMatrixPosition(plane.matrixWorld).project(camera);
		if (projectedPlanePosition.z < -1 || projectedPlanePosition.z > 1) return;

		const anchorX = canvasBounds.left - hostBounds.left + ((projectedPlanePosition.x + 1) / 2) * canvasBounds.width;
		const anchorY = canvasBounds.top - hostBounds.top + ((1 - projectedPlanePosition.y) / 2) * canvasBounds.height;
		const tooltipWidth = Math.min(244, Math.max(210, host.clientWidth - 24));
		const tooltipHeight = 136;
		const preferredLeft = anchorX > host.clientWidth * 0.58;
		const unclampedX = preferredLeft ? anchorX - tooltipWidth - 28 : anchorX + 28;
		const nextX = THREE.MathUtils.clamp(unclampedX, 12, Math.max(12, host.clientWidth - tooltipWidth - 12));
		const nextY = THREE.MathUtils.clamp(anchorY - tooltipHeight * 0.72, 12, Math.max(12, host.clientHeight - tooltipHeight - 12));
		const targetX = nextX > anchorX ? nextX : nextX + tooltipWidth;
		const targetY = THREE.MathUtils.clamp(anchorY, nextY + 20, nextY + tooltipHeight - 20);
		const deltaX = targetX - anchorX;
		const deltaY = targetY - anchorY;

		tooltipAnchorX = anchorX;
		tooltipAnchorY = anchorY;
		tooltipX = nextX;
		tooltipY = nextY;
		tooltipLeaderWidth = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
		tooltipLeaderAngle = Math.atan2(deltaY, deltaX) * (180 / Math.PI);
	}

	$effect(() => {
		const orbitDeltaX = gestureOrbitX - lastGestureOrbitX;
		const orbitDeltaY = gestureOrbitY - lastGestureOrbitY;
		const zoomDelta = gestureZoomDelta - lastGestureZoomDelta;
		if (orbitDeltaX || orbitDeltaY) {
			cameraOrbitYaw -= orbitDeltaX * 2.2;
			cameraOrbitPitch = THREE.MathUtils.clamp(cameraOrbitPitch + orbitDeltaY * 1.7, -0.85, 0.85);
		}
		if (zoomDelta) cameraZoom = THREE.MathUtils.clamp(cameraZoom * Math.exp(-zoomDelta * 4), 0.55, 1.85);
		lastGestureOrbitX = gestureOrbitX;
		lastGestureOrbitY = gestureOrbitY;
		lastGestureZoomDelta = gestureZoomDelta;
	});

	$effect(() => {
		if (gestureTooltipRequest === lastGestureTooltipRequest) return;
		lastGestureTooltipRequest = gestureTooltipRequest;
		planeHovered = true;
		window.setTimeout(() => {
			if (!cameraDragging) planeHovered = false;
		}, 1800);
	});

	$effect(() => {
		if (cameraResetRequest === lastCameraResetRequest) return;
		lastCameraResetRequest = cameraResetRequest;
		resetCameraView();
	});
	function orbitCameraPosition(): THREE.Vector3 {
		const offset = desiredCameraPosition.clone().sub(desiredCameraLookAt);
		const radius = offset.length() * cameraZoom;
		const baseAzimuth = Math.atan2(offset.x, offset.z);
		const baseElevation = Math.asin(THREE.MathUtils.clamp(offset.y / Math.max(0.001, offset.length()), -1, 1));
		const elevation = THREE.MathUtils.clamp(baseElevation + cameraOrbitPitch, -1.35, 1.35);
		const horizontalRadius = Math.cos(elevation) * radius;
		const orbitPosition = desiredCameraLookAt.clone().add(new THREE.Vector3(
			Math.sin(baseAzimuth + cameraOrbitYaw) * horizontalRadius,
			Math.sin(elevation) * radius,
			Math.cos(baseAzimuth + cameraOrbitYaw) * horizontalRadius
		));
		orbitPosition.y = Math.max(groundSurfaceY + 0.15, displayedPlaneY + cameraAircraftClearance, orbitPosition.y);
		return orbitPosition;
	}

	function updateScene(): void {
		if (!mounted || rendererError || !renderer || !camera || !plane) return;
		const flags = phaseFlags(progress);
		const flightValues = smoothedFlightValues(sourceValues());
		const planeY = flightAltitudeAt(progress, flightValues);
		desiredPlaneY = planeY;
		for (const bird of birdObjects) {
			const start = Number(bird.userData.start ?? 0);
			if (!bird.userData.assetRequested && progress >= start - 0.12) {
				bird.userData.assetRequested = true;
				loadBirdAsset(bird, String(bird.userData.asset ?? ''));
			}
		}
		for (const bird of birdObjects) {
			const formationOffset = Number(bird.userData.formationOffset ?? 0);
			bird.userData.basePosition.y = Math.min(4.8, Math.max(2.2, planeY - 1.1 + formationOffset));
		}

		const pitchSample = 0.004;
		const previousPhase = Math.max(0, progress - pitchSample);
		const nextPhase = Math.min(1, progress + pitchSample);
		const previousZ = worldZ(previousPhase);
		const nextZ = worldZ(nextPhase);
		const forwardDistance = Math.max(0.001, previousZ - nextZ);
		const slope = Math.atan2(flightAltitudeAt(nextPhase, flightValues) - flightAltitudeAt(previousPhase, flightValues), forwardDistance);
		const significantSlope = Math.abs(slope) <= pitchDeadband ? 0 : Math.sign(slope) * (Math.abs(slope) - pitchDeadband);
		desiredPlanePitch = Math.max(-0.34, Math.min(0.34, significantSlope * pitchGain));

		const planeZ = worldZ(progress);
		plane.position.x = flightLaneX;
		plane.position.z = planeZ;
		desiredCameraPosition.set(flightLaneX, planeY + (flags.cruise ? 3.4 : 2.8), planeZ + 8.8);
		desiredCameraLookAt.set(flightLaneX, planeY + (flags.cruise ? 0.2 : -0.3), planeZ - 32);
		if (!cameraInitialized) {
			camera.position.copy(desiredCameraPosition);
			camera.lookAt(desiredCameraLookAt);
			cameraInitialized = true;
		}

		const ascentBlend = smoothStep((progress - flightPhases.departureEnd) / (flightPhases.graphBegins - flightPhases.departureEnd));
		const descentBlend = smoothStep((progress - flightPhases.graphEnds) / (flightPhases.descentEnd - flightPhases.graphEnds));
		const cityRise = smoothStep(Math.min(1, ascentBlend / 0.28));
		const cityFade = smoothStep(Math.max(0, (ascentBlend - 0.52) / 0.48));
		const cityDescent = smoothStep(Math.max(0, (descentBlend - 0.04) / 0.72));
		const cityOpacity = flags.departure ? 0 : flags.ascent ? cityRise * (1 - cityFade) : flags.cruise ? 0 : flags.descent ? cityDescent : 0;
		const airportDeparture = 1 - smoothStep(Math.max(0, (ascentBlend - 0.66) / 0.34));
		const airportArrival = smoothStep(Math.max(0, (descentBlend - 0.08) / 0.62));
		const airportOpacity = flags.departure ? 1 : flags.ascent ? airportDeparture : flags.cruise ? 0 : flags.descent ? airportArrival : 1;
		const grassOpacity = flags.departure ? 1 : flags.ascent ? 1 - smoothStep(Math.max(0, (ascentBlend - 0.18) / 0.42)) : flags.cruise ? 0 : flags.descent ? smoothStep(Math.max(0, (descentBlend - 0.28) / 0.52)) : 1;
		const cloudOpacity = flags.departure ? 0 : flags.ascent ? smoothStep(Math.max(0, (ascentBlend - 0.36) / 0.64)) : flags.cruise ? 1 : flags.descent ? 1 - smoothStep(Math.min(1, descentBlend / 0.68)) : 0;
		const sunRayOpacity = flags.departure ? 0 : flags.ascent ? smoothStep(ascentBlend) * 0.72 : flags.cruise ? 0.82 : flags.descent ? 0.82 * (1 - smoothStep(descentBlend)) : 0;
		const birdOpacity = flags.ascent || flags.cruise ? 1 : 0;
		setObjectOpacity(buildingObjects, cityOpacity);
		setObjectOpacity(airportObjects, airportOpacity);
		setObjectOpacity(runwayObjects, airportOpacity);
		setObjectOpacity(cloudObjects, Math.max(cloudOpacity * 0.38, birdOpacity * 0.1));
		setObjectOpacity(cloudDeckObjects, cloudOpacity * 0.72);
		for (const bird of birdObjects) {
			const start = Number(bird.userData.start ?? 0);
			const end = Number(bird.userData.end ?? 0);
			const windowOpacity = smoothStep((progress - start) / 0.06) * (1 - smoothStep((progress - (end - 0.06)) / 0.06));
			setBirdOpacity(bird, birdOpacity * windowOpacity);
		}
		setObjectOpacity(sunRayObjects, sunRayOpacity);
		if (groundObject) setObjectOpacity([groundObject], grassOpacity);
		const skyColor = new THREE.Color('#a9def5').lerp(new THREE.Color('#c4ecfa'), cloudOpacity * 0.35);
		if (!environmentTexture && scene.background instanceof THREE.Color) (scene.background as THREE.Color).copy(skyColor);
		(scene.fog as THREE.Fog).color.copy(skyColor);

		for (let index = 0; index < eventLabels.length; index += 1) {
			const marker = sceneEventMarkers[index];
			const label = eventLabels[index];
			const side = index % 2 === 0 ? -1 : 1;
			const heightOffset = 1.1 + (index % 3) * 0.62;
			label.position.set(flightLaneX + side * (2.8 + (index % 2) * 0.5), amplifiedFlightAltitude(interpolatedFlightValue()) + heightOffset, worldZ(marker.phase));
			label.visible = label.position.z < camera.position.z + 3 && label.position.z > camera.position.z - 100;
		}
		updateTrail();

		for (const item of planeMaterials) {
			if (item instanceof THREE.MeshStandardMaterial) {
				item.color = color(item === planeMaterials[0] ? planeDepth : item === planeMaterials[1] ? planeMain : planeGlow);
				if (item === planeMaterials[2]) item.emissive = color(planeGlow);
			}
		}
		if (trailLine) {
			trailLine.material.color.set(normalizedValue === null ? planeGlow : normalizedValue < 75 ? '#e58b5c' : normalizedValue < 95 ? '#d9b35f' : '#78c6b4');
		}
	}

	function render(timestamp = 0): void {
		if (!mounted || !renderer || !camera) return;
		const elapsed = lastRenderTimestamp ? Math.min(0.1, Math.max(0.001, (timestamp - lastRenderTimestamp) / 1000)) : 0.016;
		lastRenderTimestamp = timestamp;
		const altitudeBlend = reducedMotion ? 1 : 1 - Math.exp(-elapsed / 0.48);
		displayedPlaneY += (desiredPlaneY - displayedPlaneY) * altitudeBlend;
		displayedPlanePitch += (desiredPlanePitch - displayedPlanePitch) * altitudeBlend;
		plane.position.y = displayedPlaneY;
		plane.rotation.x = displayedPlanePitch;
		desiredCameraPosition.y = displayedPlaneY + (phaseFlags(progress).cruise ? 3.4 : 2.8);
		desiredCameraLookAt.y = displayedPlaneY + (phaseFlags(progress).cruise ? 0.2 : -0.3);
		if (cameraInitialized) {
			camera.position.lerp(orbitCameraPosition(), reducedMotion ? 1 : 0.12);
			camera.lookAt(desiredCameraLookAt);
		}
		if (!reducedMotion) {
			for (const bird of birdObjects) {
				if (bird.visible) (bird.userData.mixer as THREE.AnimationMixer | undefined)?.update(elapsed);
			}
			for (let index = 0; index < cloudObjects.length; index += 1) {
				const cloud = cloudObjects[index];
				const baseX = Number(cloud.userData.baseX ?? cloud.position.x);
				cloud.position.x = baseX + Math.sin(timestamp / 4000 + index) * 0.35;
			}
			for (const bird of birdObjects) {
				const basePosition = bird.userData.basePosition as THREE.Vector3;
				const phase = Number(bird.userData.flightPhase ?? 0);
				bird.position.x = basePosition.x + Math.sin(timestamp / 1900 + phase) * 0.9;
				bird.position.y = basePosition.y + Math.sin(timestamp / 700 + phase) * 0.08;
				bird.position.z = basePosition.z + Math.cos(timestamp / 2600 + phase) * 0.7;
			}
		}
		renderer.render(scene, camera);
		updateTooltipPosition();
		if (!reducedMotion) frame = requestAnimationFrame(render);
	}

	onMount(() => {
		try {
			renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
			renderer.shadowMap.enabled = true;
			camera = new THREE.PerspectiveCamera(54, 1, 0.1, 280);
			createWorld();
		} catch {
			rendererError = true;
		}
		mounted = true;
		resizeObserver = new ResizeObserver(resize);
		resizeObserver.observe(host);
		resize();
		updateScene();
		render();
		return () => {
			mounted = false;
			cancelAnimationFrame(frame);
			resizeObserver?.disconnect();
			for (const mixer of birdMixers) mixer.stopAllAction();
			birdMixers = [];
			renderer?.dispose();
		};
	});

	$effect(() => {
		if (!mounted || rendererError || !renderer) return;
		if (aircraftAsset && plane && aircraftAsset !== loadedAircraftAsset) loadAircraftAsset(aircraftAsset);
		updateScene();
		if (reducedMotion) render();
	});
</script>

<div bind:this={host} class="flight-scene" class:disrupted={normalizedValue !== null && normalizedValue < 75} class:recovering={normalizedValue !== null && normalizedValue >= 75 && normalizedValue < 95} class:camera-dragging={cameraDragging}>
	{#if rendererError}
		<div class="flight-scene-fallback" role="status">
			<strong>3D flight view unavailable</strong>
			<span>The synchronized line graph and timeline controls remain available below.</span>
		</div>
	{:else}
		<canvas bind:this={canvas} onpointerdown={beginCameraDrag} onpointermove={moveCameraDrag} onpointerleave={clearPlaneHover} onpointerup={endCameraDrag} onpointercancel={endCameraDrag} onlostpointercapture={endCameraDrag} onwheel={zoomCamera} aria-label={`Interactive three-dimensional rear-chase flight view for ${dateLabel}. Drag with the mouse to rotate and use the wheel to zoom.`}></canvas>
	{/if}
	{#if tooltipVisible && !rendererError}
		<div
			class="flight-tooltip-leader"
			aria-hidden="true"
			style={`left:${tooltipAnchorX}px;top:${tooltipAnchorY}px;width:${tooltipLeaderWidth}px;transform:rotate(${tooltipLeaderAngle}deg)`}
		></div>
		<div class="flight-tooltip" role="tooltip" style={`left:${tooltipX}px;top:${tooltipY}px`}>
			{#if tooltipDataVisible}
				<div class="flight-tooltip-date">{dateLabel}</div>
				<div class="flight-tooltip-state">{tooltipStateLabel || eventLabel}</div>
				<div class="flight-tooltip-metric">{metricLabel}</div>
				<strong class="flight-tooltip-value">
					{normalizedValue === null ? 'No comparable data' : `${normalizedValue.toFixed(1)}% of event baseline`}
				</strong>
				<div class="flight-tooltip-detail"><span>Raw value</span><strong>{rawValueLabel || 'No data'}</strong></div>
				<div class="flight-tooltip-detail"><span>{comparisonLabel.startsWith('Baseline:') ? 'Baseline' : 'Compared with'}</span><strong>{comparisonLabel.replace(/^Baseline:\s*|Compared with:\s*/i, '')}</strong></div>
			{:else}
				<div class="flight-tooltip-context-only">{tooltipStateLabel || eventLabel}</div>
			{/if}
		</div>
	{/if}
</div>

<style>
	.flight-scene{position:relative;overflow:hidden;margin:16px 0 10px;border:1px solid #9ebdb8;background:#8fc9df;box-shadow:0 16px 34px rgba(23,62,76,.16)}
	.flight-scene.disrupted{box-shadow:0 16px 34px rgba(166,93,58,.3)}
	.flight-scene.recovering{box-shadow:0 16px 34px rgba(217,179,95,.24)}
	.flight-scene canvas{display:block;width:100%;height:auto;min-height:260px;aspect-ratio:2 / 0.96;cursor:grab;touch-action:pan-y}
	.flight-scene.camera-dragging canvas{cursor:grabbing}
	.flight-scene-fallback{display:grid;place-content:center;gap:8px;min-height:260px;padding:32px;text-align:center;color:#173e4c;background:linear-gradient(145deg,#d9edf0,#b9d6d2)}
	.flight-scene-fallback strong{font:22px Georgia,serif;font-weight:400}
	.flight-scene-fallback span{font-size:12px}
	.flight-tooltip-leader{position:absolute;height:1px;transform-origin:0 50%;background:rgba(255,255,255,.72);box-shadow:0 0 4px rgba(255,255,255,.45);pointer-events:none;z-index:4}
	.flight-tooltip{position:absolute;width:min(244px,calc(100% - 24px));box-sizing:border-box;padding:12px 14px;border:1px solid rgba(255,255,255,.72);border-radius:10px;background:rgba(224,246,251,.9);box-shadow:0 10px 24px rgba(23,62,76,.22);color:#173e4c;pointer-events:none;z-index:5}
	.flight-tooltip-date{color:#245d72;font-size:11px;font-weight:800;letter-spacing:.12em;text-transform:uppercase}.flight-tooltip-context-only{padding:4px 0;color:#173e4c;font:700 15px Arial;letter-spacing:.03em}
	.flight-tooltip-state{margin-top:2px;font:17px Georgia,serif;color:#173e4c}
	.flight-tooltip-metric{margin-top:9px;color:#356c7b;font-size:10px;font-weight:700;letter-spacing:.05em;text-transform:uppercase}
	.flight-tooltip-value{display:block;margin-top:2px;color:#173e4c;font-size:14px}
	.flight-tooltip-detail{display:flex;justify-content:space-between;gap:12px;margin-top:7px;color:#477481;font-size:10px;line-height:1.2}
	.flight-tooltip-detail strong{color:#173e4c;font-weight:700;text-align:right}
	@media(max-width:700px){.flight-scene canvas{min-height:220px}.flight-scene-fallback{min-height:220px;padding:24px 16px}}
	@media(prefers-reduced-motion:reduce){.flight-scene canvas{min-height:220px}}
</style>
