// 3D 미리보기(three.js) — 돌려 보기와 목록의 작은 그림
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const loader = new GLTFLoader()

function makeStage(width, height, alpha) {
	const renderer = new THREE.WebGLRenderer({ antialias: true, alpha, preserveDrawingBuffer: alpha })
	renderer.setPixelRatio(alpha ? 1 : Math.min(devicePixelRatio, 2))
	renderer.setSize(width, height, false)
	renderer.toneMapping = THREE.ACESFilmicToneMapping
	const scene = new THREE.Scene()
	const pmrem = new THREE.PMREMGenerator(renderer)
	scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
	pmrem.dispose()
	const sun = new THREE.DirectionalLight(0xffffff, 1.6)
	sun.position.set(2, 4, 3)
	scene.add(sun)
	return { renderer, scene, camera: new THREE.PerspectiveCamera(35, width / height, 0.01, 1000) }
}

function frame(camera, object) {
	const box = new THREE.Box3().setFromObject(object)
	const center = box.getCenter(new THREE.Vector3())
	const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 0.001)
	const distance = radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2))
	camera.position.copy(center).add(new THREE.Vector3(0.75, 0.4, 1).normalize().multiplyScalar(distance))
	camera.near = distance / 200
	camera.far = distance * 20
	camera.updateProjectionMatrix()
	camera.lookAt(center)
	return center
}

function dispose(object) {
	object.traverse((node) => {
		node.geometry?.dispose()
		for (const material of [node.material].flat().filter(Boolean)) {
			for (const value of Object.values(material)) if (value?.isTexture) { value.source.data?.close?.(); value.dispose() }
			material.dispose()
		}
	})
}

/** 돌려 보는 창. 돌려주는 함수를 부르면 치운다. */
export async function showModel(container, url, onInfo) {
	const gltf = await loader.loadAsync(url)
	const width = container.clientWidth || 360
	const { renderer, scene, camera } = makeStage(width, width, false)
	scene.background = new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--stage').trim())
	container.replaceChildren(renderer.domElement)
	scene.add(gltf.scene)
	const controls = new OrbitControls(camera, renderer.domElement)
	controls.target.copy(frame(camera, gltf.scene))
	controls.enableDamping = true
	let triangles = 0
	gltf.scene.traverse((n) => { if (n.isMesh) triangles += (n.geometry.index?.count ?? n.geometry.attributes.position.count) / 3 })
	const mixer = new THREE.AnimationMixer(gltf.scene)
	const play = (name) => {
		mixer.stopAllAction()
		const clip = gltf.animations.find((c) => c.name === name)
		if (clip) mixer.clipAction(clip).play()
	}
	if (gltf.animations[0]) play(gltf.animations[0].name)
	onInfo({ triangles: Math.round(triangles), animations: gltf.animations.map((a) => a.name), play })
	const clock = new THREE.Timer()
	renderer.setAnimationLoop((time) => {
		if (!renderer.domElement.isConnected) return stop()
		clock.update(time)
		mixer.update(clock.getDelta())
		controls.update()
		renderer.render(scene, camera)
	})
	let stopped = false
	function stop() {
		if (stopped) return
		stopped = true
		renderer.setAnimationLoop(null)
		dispose(gltf.scene)
		renderer.dispose()
		renderer.forceContextLoss()
	}
	return stop
}

// ── 작은 그림: 한 번에 하나씩 그려 서버에 맡긴다(다음부터는 그림으로 온다) ──

let stage
let chain = Promise.resolve()

export function drawThumb(url) {
	chain = chain.catch(() => {}).then(async () => {
		stage ??= makeStage(320, 320, true)
		const gltf = await loader.loadAsync(url)
		stage.scene.add(gltf.scene)
		frame(stage.camera, gltf.scene)
		stage.renderer.render(stage.scene, stage.camera)
		const data = stage.renderer.domElement.toDataURL('image/webp', 0.85)
		stage.scene.remove(gltf.scene)
		dispose(gltf.scene)
		return data
	})
	return chain
}
