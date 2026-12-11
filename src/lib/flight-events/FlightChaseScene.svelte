<script lang="ts">
	import { onMount } from 'svelte';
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
		eventMarkers = [],
		normalizedSeries = [],
		dateLabel = '',
		eventLabel = '',
		metricLabel = '',
		normalizedValue = null,
		reducedMotion = false,
		planeMain = '#d62828',
		planeDepth = '#8b1e1e',
		planeGlow = '#ffb3b3',
		aircraftAsset = ''
	}: {
		progress?: number;
		timelineLength?: number;
		eventMarkers?: EventMarker[];
		normalizedSeries?: Array<number | null>;
		dateLabel?: string;
		eventLabel?: string;
		metricLabel?: string;
		normalizedValue?: number | null;
		reducedMotion?: boolean;
		planeMain?: string;
		planeDepth?: string;
		planeGlow?: string;
		aircraftAsset?: string;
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
	let parkedAircraftObjects: THREE.Group[] = [];
	let runwayObjects: THREE.Object3D[] = [];
	let runwaySurfaceMaterials: THREE.MeshStandardMaterial[] = [];
	let concreteSurfaceMaterials: THREE.MeshStandardMaterial[] = [];
	let environmentTexture: THREE.Texture | undefined;
	let groundObject: THREE.Mesh;
	let trailLine: THREE.Line<THREE.BufferGeometry, THREE.LineBasicMaterial>;
	let trajectoryLine: THREE.Line<THREE.BufferGeometry, THREE.LineBasicMaterial>;
	const desiredCameraPosition = new THREE.Vector3();
	const desiredCameraLookAt = new THREE.Vector3();
	let cameraInitialized = false;
	let desiredPlaneY = 0.16;
	let displayedPlaneY = 0.16;
	let desiredPlanePitch = 0;
	let displayedPlanePitch = 0;
	let lastRenderTimestamp = 0;
	const aircraftLoader = new GLTFLoader();
	const birdLoader = new GLTFLoader();
	const birdAssetPromises = new Map<string, Promise<{ scene: THREE.Object3D; animations: THREE.AnimationClip[] }>>();
	let birdAssetLoadQueue = Promise.resolve();
	const migratoryBirdAssets = ['/assets/birds/canada-goose.glb', '/assets/birds/greylag-goose.glb'];
	const environmentTextureLoader = new THREE.TextureLoader();
	const environmentHdrLoader = new RGBELoader();
	const aircraftTargetLength = 5.4;
	const aircraftGroundOffset = -0.34;
	const pitchDeadband = THREE.MathUtils.degToRad(2.5);
	const pitchGain = 1.35;
	const parkedAircraftAssets = [
		'/assets/aircraft/American.glb',
		'/assets/aircraft/United.glb',
		'/assets/aircraft/SouthWest.glb',
		'/assets/aircraft/Delta.glb',
		'/assets/aircraft/Alaska.glb',
		'/assets/aircraft/United.glb'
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
		const diffuse = configureTiledTexture(environmentTextureLoader.load('/assets/environment/polyhaven/' + prefix + '_diff_2k.jpg'), repeatX, repeatY, true);
		const normal = configureTiledTexture(environmentTextureLoader.load('/assets/environment/polyhaven/' + prefix + '_nor_gl_2k.jpg'), repeatX, repeatY);
		const roughness = configureTiledTexture(environmentTextureLoader.load('/assets/environment/polyhaven/' + prefix + '_rough_2k.jpg'), repeatX, repeatY);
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
		const cloudTexture = environmentTextureLoader.load('/assets/environment/clouds/fx_cloudalpha09.png', (texture) => {
			texture.colorSpace = THREE.NoColorSpace;
			texture.wrapS = THREE.RepeatWrapping;
			texture.wrapT = THREE.RepeatWrapping;
			for (const cloudMaterial of [...cloudDeckMaterials, ...distantCloudMaterials]) {
				cloudMaterial.alphaMap = texture;
				cloudMaterial.needsUpdate = true;
			}
		});
		cloudTexture.colorSpace = THREE.NoColorSpace;
		environmentHdrLoader.load('/assets/environment/polyhaven/cloud_layers_1k.hdr', (texture) => {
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
		const apronMaterial = new THREE.MeshStandardMaterial({ color: '#8b8d8d', roughness: 0.96, metalness: 0.01 });
		concreteSurfaceMaterials.push(apronMaterial);
		const apron = new THREE.Mesh(new THREE.PlaneGeometry(22, 20), apronMaterial);
		apron.rotation.x = -Math.PI / 2;
		apron.position.set(side * 15, -1.04, 0);
		group.add(apron);

		const terminal = new THREE.Mesh(new THREE.BoxGeometry(12, 3.4, 5), material('#a8c9c1'));
		terminal.position.set(side * 15, 0.7, 0);
		group.add(terminal);
		const roof = new THREE.Mesh(new THREE.BoxGeometry(13, 0.35, 5.5), material('#d49b5a', 0.52));
		roof.position.set(side * 15, 2.55, 0);
		group.add(roof);
		for (let index = 0; index < 3; index += 1) {
			const window = new THREE.Mesh(new THREE.BoxGeometry(2.3, 1.05, 0.12), material('#86c9d8', 0.35));
			window.position.set(side * (11.8 + index * 3.2), 1.1, -2.52);
			group.add(window);
		}
		const apronLineMaterial = new THREE.MeshStandardMaterial({ color: '#d9c987', roughness: 0.84, metalness: 0.01 });
		for (let index = 0; index < 3; index += 1) {
			const apronLine = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.025, 13), apronLineMaterial);
			apronLine.position.set(side * (10.8 + index * 3.1), -1.005, 0);
			group.add(apronLine);
		}
		for (const bridgeSide of [-1, 1]) {
			const bridge = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.32, 0.48), material('#c8d7d2', 0.52));
			bridge.position.set(side * (10.4 + bridgeSide * 1.1), 0.05, bridgeSide * 1.7);
			bridge.rotation.y = bridgeSide * 0.12;
			group.add(bridge);
		}
		const tower = new THREE.Mesh(new THREE.BoxGeometry(1.5, 6.2, 1.5), material('#7a9b9d'));
		tower.position.set(side * 21, 2.1, 0.8);
		group.add(tower);
		const towerCabin = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.1, 2.2), material('#c9e1dc', 0.35));
		towerCabin.position.set(side * 21, 5.35, 0.8);
		group.add(towerCabin);
		const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.2, 8), material('#d49b5a', 0.55));
		mast.position.set(side * 21, 7, 0.8);
		group.add(mast);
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
					child.castShadow = true;
					child.receiveShadow = true;
				});
				parked.clear();
				parked.add(model);
				parked.visible = true;
			}).catch(() => {
				parked.visible = false;
			});
		});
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

	function makeSunRays(): THREE.Group {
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
			ray.position.set(-13 + index * 5.8, 10.5, -54 - index * 8);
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
		const trailGeometry = new THREE.BufferGeometry();
		const trajectoryGeometry = new THREE.BufferGeometry();
		trailGeometry.setAttribute('position', new THREE.BufferAttribute(positions.slice(), 3));
		trajectoryGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
		trailLine = new THREE.Line(trailGeometry, new THREE.LineBasicMaterial({ color: planeGlow, transparent: true, opacity: 0.98, linewidth: 3 }));
		trajectoryLine = new THREE.Line(trajectoryGeometry, new THREE.LineBasicMaterial({ color: '#fff5ce', transparent: true, opacity: 0.34, linewidth: 1 }));
		trailLine.frustumCulled = false;
		trajectoryLine.frustumCulled = false;
		trailLine.renderOrder = 2;
		trajectoryLine.renderOrder = 1;
		trailLine.material.depthWrite = false;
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
			return 0.16 + (firstCruiseAltitude - 0.16) * takeoffFraction;
		}
		if (flags.cruise) return cruiseAltitude;
		if (flags.descent) {
			const descentFraction = smoothStep((phase - flightPhases.graphEnds) / (flightPhases.descentEnd - flightPhases.graphEnds));
			return finalCruiseAltitude + (0.16 - finalCruiseAltitude) * descentFraction;
		}
		return 0.16;
	}

	function updateTrail(): void {
		if (!trailLine || !trajectoryLine) return;
		const values = sourceValues();
		const flightValues = smoothedFlightValues(values);
		const trajectory = trajectoryLine.geometry.getAttribute('position') as THREE.BufferAttribute;
		const trail = trailLine.geometry.getAttribute('position') as THREE.BufferAttribute;
		const graphFraction = Math.max(0, Math.min(1, (progress - graphBeginsProgress) / (graphEndsProgress - graphBeginsProgress)));
		for (let index = 0; index < values.length; index += 1) {
			const fraction = index / Math.max(1, values.length - 1);
			const phase = graphBeginsProgress + fraction * (graphEndsProgress - graphBeginsProgress);
			const z = worldZ(phase);
			trajectory.setXYZ(index, 0, altitudeForValue(values[index]), z);
			trail.setXYZ(index, 0, amplifiedFlightAltitude(flightValues[index]), z);
		}
		const currentValue = interpolatedNormalizedValue();
		const currentFlightValue = interpolatedFlightValue();
		const currentPhase = graphBeginsProgress + graphFraction * (graphEndsProgress - graphBeginsProgress);
		const endpoint = values.length;
		trajectory.setXYZ(endpoint, 0, altitudeForValue(currentValue), worldZ(currentPhase));
		trail.setXYZ(endpoint, 0, amplifiedFlightAltitude(currentFlightValue), worldZ(currentPhase));
		trajectory.needsUpdate = true;
		trail.needsUpdate = true;
		trailLine.geometry.setDrawRange(0, Math.max(2, Math.min(values.length + 1, Math.ceil(graphFraction * values.length) + 1)));
	}

	function setObjectOpacity(objects: THREE.Object3D[], opacity: number): void {
		for (const object of objects) {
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

		groundObject = new THREE.Mesh(new THREE.PlaneGeometry(90, 230), material('#719779'));
		groundObject.rotation.x = -Math.PI / 2;
		groundObject.position.set(0, -1.08, -87);
		groundObject.receiveShadow = true;
		scene.add(groundObject);

		const cloudDeck = makeCloudDeck();
		scene.add(cloudDeck);
		cloudDeckObjects.push(cloudDeck);

		for (const runwayZ of [-18, -153]) {
			const runway = makeRunway(runwayZ);
			scene.add(runway);
			runwayObjects.push(runway);
		}
		for (const airportZ of [-7, -160]) {
			const airport = makeAirport(airportZ, airportZ > -50 ? 1 : -1);
			scene.add(airport);
			airportObjects.push(airport);
			for (let index = 0; index < 3; index += 1) {
				const parked = makeParkedAircraft((index % 2 ? 1 : -1) * (11 + index * 1.8), airportZ + (index - 1) * 7, index % 2 ? Math.PI : 0);
				scene.add(parked);
				airportObjects.push(parked);
				parkedAircraftObjects.push(parked);
			}
		}

		for (let index = 0; index < 18; index += 1) {
			const building = makeCityBuilding(index);
			scene.add(building);
			buildingObjects.push(building);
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
			cloud.scale.setScalar(0.58 + (index % 3) * 0.14);
			scene.add(cloud);
			cloudObjects.push(cloud);
		}
		const sunRays = makeSunRays();
		scene.add(sunRays);
		sunRayObjects.push(sunRays);

		const birdPlacements = [
			{ type: 0, flock: 'left', x: -5.4, y: 4.0, z: -48, start: flightPhases.graphBegins + 0.06, end: flightPhases.graphBegins + 0.42 },
			{ type: 0, flock: 'left', x: -6.6, y: 4.4, z: -52, start: flightPhases.graphBegins + 0.08, end: flightPhases.graphBegins + 0.46 },
			{ type: 0, flock: 'left', x: -7.8, y: 4.8, z: -56, start: flightPhases.graphBegins + 0.1, end: flightPhases.graphBegins + 0.5 },
			{ type: 1, flock: 'right', x: 5.2, y: 4.0, z: -52, start: flightPhases.graphBegins + 0.08, end: flightPhases.graphBegins + 0.46 },
			{ type: 1, flock: 'right', x: 6.8, y: 4.4, z: -58, start: flightPhases.graphBegins + 0.12, end: flightPhases.graphBegins + 0.52 },
			{ type: 1, flock: 'right', x: 8.4, y: 4.8, z: -64, start: flightPhases.graphBegins + 0.16, end: flightPhases.graphBegins + 0.58 }
		];
		for (const placement of birdPlacements) {
			const bird = makeBird();
			bird.userData.asset = migratoryBirdAssets[placement.type === 1 ? 1 : 0];
			bird.position.set(placement.x, placement.y, placement.z);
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
				loadParkedAircraftAssets();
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
		plane.position.set(0, planeY, planeZ);
		desiredCameraPosition.set(0, planeY + (flags.cruise ? 3.4 : 2.8), planeZ + 8.8);
		desiredCameraLookAt.set(0, planeY + (flags.cruise ? 0.2 : -0.3), planeZ - 32);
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
		const runwayArrival = smoothStep(Math.max(0, (descentBlend - 0.58) / 0.42));
		const runwayDeparture = 1 - smoothStep(Math.max(0, (ascentBlend - 0.72) / 0.28));
		const airportDeparture = 1 - smoothStep(Math.max(0, (ascentBlend - 0.66) / 0.34));
		const airportArrival = smoothStep(Math.max(0, (descentBlend - 0.08) / 0.62));
		const airportOpacity = flags.departure ? 1 : flags.ascent ? airportDeparture : flags.cruise ? 0 : flags.descent ? airportArrival : 1;
		const runwayOpacity = flags.departure ? 1 : flags.ascent ? runwayDeparture : flags.cruise ? 0 : flags.descent ? runwayArrival : 1;
		const grassOpacity = flags.departure ? 1 : flags.ascent ? 1 - smoothStep(Math.max(0, (ascentBlend - 0.18) / 0.42)) : flags.cruise ? 0 : flags.descent ? smoothStep(Math.max(0, (descentBlend - 0.28) / 0.52)) : 1;
		const cloudOpacity = flags.departure ? 0 : flags.ascent ? smoothStep(Math.max(0, (ascentBlend - 0.36) / 0.64)) : flags.cruise ? 1 : flags.descent ? 1 - smoothStep(Math.min(1, descentBlend / 0.68)) : 0;
		const sunRayOpacity = flags.departure ? 0 : flags.ascent ? smoothStep(ascentBlend) * 0.72 : flags.cruise ? 0.82 : flags.descent ? 0.82 * (1 - smoothStep(descentBlend)) : 0;
		const birdOpacity = flags.ascent || flags.cruise ? 1 : 0;
		setObjectOpacity(buildingObjects, cityOpacity);
		setObjectOpacity(airportObjects, airportOpacity);
		setObjectOpacity(runwayObjects, runwayOpacity);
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
			label.position.set(side * (2.8 + (index % 2) * 0.5), amplifiedFlightAltitude(interpolatedFlightValue()) + heightOffset, worldZ(marker.phase));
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

	function phaseLabel(value: number): string {
		const flags = phaseFlags(value);
		if (flags.departure) return 'AIRPORT DEPARTURE';
		if (flags.ascent) return 'TAKEOFF / GRAPH BEGINS';
		if (flags.cruise) return 'REAR-CHASE / DATA FLIGHT';
		if (flags.descent) return 'DESCENT / END OF GRAPH';
		return 'ARRIVAL / RUNWAY';
	}

	function dataStateLabel(value: number | null): string {
		if (value === null) return 'NO COMPARABLE DATA';
		if (value < 75) return 'DISRUPTION BELOW BASELINE';
		if (value < 95) return 'RECOVERY IN PROGRESS';
		return 'NEAR BASELINE';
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
			camera.position.lerp(desiredCameraPosition, reducedMotion ? 1 : 0.12);
			camera.lookAt(desiredCameraLookAt);
		}
		if (!reducedMotion) {
			for (const bird of birdObjects) {
				if (bird.visible) (bird.userData.mixer as THREE.AnimationMixer | undefined)?.update(elapsed);
			}
			for (let index = 0; index < cloudObjects.length; index += 1) cloudObjects[index].position.x += Math.sin(timestamp / 4000 + index) * 0.0008;
			for (const bird of birdObjects) {
				const basePosition = bird.userData.basePosition as THREE.Vector3;
				const phase = Number(bird.userData.flightPhase ?? 0);
				bird.position.x = basePosition.x + Math.sin(timestamp / 1900 + phase) * 0.9;
				bird.position.y = basePosition.y + Math.sin(timestamp / 700 + phase) * 0.08;
				bird.position.z = basePosition.z + Math.cos(timestamp / 2600 + phase) * 0.7;
			}
		}
		renderer.render(scene, camera);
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

<div bind:this={host} class="flight-scene" class:disrupted={normalizedValue !== null && normalizedValue < 75} class:recovering={normalizedValue !== null && normalizedValue >= 75 && normalizedValue < 95}>
	<div class="flight-scene-hud">
		<span>{phaseLabel(progress)}</span>
		<strong>{eventLabel}</strong>
		<small class="flight-scene-state">{dataStateLabel(normalizedValue)}</small>
		<small>{dateLabel} | {normalizedValue === null ? 'No comparable data' : normalizedValue.toFixed(1) + '% of event baseline'} | {metricLabel}</small>
	</div>
	{#if rendererError}
		<div class="flight-scene-fallback" role="status">
			<strong>3D flight view unavailable</strong>
			<span>The synchronized line graph and timeline controls remain available below.</span>
		</div>
	{:else}
		<canvas bind:this={canvas} aria-label={`Three-dimensional rear-chase flight view for ${dateLabel}. ${eventLabel} is the active event context.`}></canvas>
	{/if}
	<p class="flight-scene-caption">The aircraft departs an airport, follows the normalized data trajectory through the clouds, then descends into an arrival airport. The luminous trail preserves the graph shape in flight.</p>
</div>

<style>
	.flight-scene{position:relative;overflow:hidden;margin:16px 0 10px;border:1px solid #9ebdb8;background:#8fc9df;box-shadow:0 16px 34px rgba(23,62,76,.16)}
	.flight-scene.disrupted{box-shadow:0 16px 34px rgba(166,93,58,.3)}
	.flight-scene.recovering{box-shadow:0 16px 34px rgba(217,179,95,.24)}
	.flight-scene canvas{display:block;width:100%;height:auto;min-height:260px;aspect-ratio:2 / 0.96}
	.flight-scene-fallback{display:grid;place-content:center;gap:8px;min-height:260px;padding:32px;text-align:center;color:#173e4c;background:linear-gradient(145deg,#d9edf0,#b9d6d2)}
	.flight-scene-fallback strong{font:22px Georgia,serif;font-weight:400}
	.flight-scene-fallback span{font-size:12px}
	.flight-scene-hud{position:absolute;z-index:1;top:14px;left:16px;display:grid;gap:3px;color:#173e4c;text-shadow:0 1px rgba(255,255,255,.72);pointer-events:none}
	.flight-scene-hud span{font-size:10px;letter-spacing:1.4px;font-weight:700}
	.flight-scene-hud strong{font:20px Georgia,serif;font-weight:400}
	.flight-scene-hud small{font-size:11px}
	.flight-scene-state{font-weight:700;letter-spacing:1px;color:#7a4f36}
	.flight-scene-caption{position:absolute;right:16px;bottom:10px;max-width:430px;margin:0;color:#173e4c;font-size:10px;line-height:1.45;text-align:right;text-shadow:0 1px rgba(255,255,255,.7);pointer-events:none}
	@media(max-width:700px){.flight-scene canvas{min-height:220px}.flight-scene-fallback{min-height:220px;padding:24px 16px}.flight-scene-hud{top:10px;left:10px}.flight-scene-hud strong{font-size:16px}.flight-scene-hud small{font-size:10px}.flight-scene-caption{right:10px;bottom:7px;max-width:270px;font-size:9px}}
	@media(prefers-reduced-motion:reduce){.flight-scene canvas{min-height:220px}}
</style>
