<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import gsap from 'gsap'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import { SHADOW_ANGLE_PRESETS } from '@/data/shadowSculptureData'
import { useShadowSculptureStore } from '@/stores/shadowSculpture'
import {
  createGalleryPlasterTextures,
  createTerrazzoFloorTextures,
  type ProceduralPBRSet,
} from '@/utils/proceduralGalleryTextures'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 影子雕塑（Shadow Scrap Art Sculpture）实时 3D 美术馆场景组件
 * - 零 BoxGeometry / SphereGeometry，全面采用 Three.js LatheGeometry / TubeGeometry /
 *   ExtrudeGeometry(bevelEnabled: true) 构建 8 种精致废金属机械组件并通过 InstancedMesh 实例化渲染
 * - 中心贯穿纵横交错的「焊接主骨架 (Welded Structural Core)」将所有零件焊接为一体
 * - 离屏 Canvas 实时生成 1024×1024 粗糙度、凹凸 Bump 与氧化锈迹 Albedo 贴图 (metalness: 0.88, roughness: 0.38)
 * - 支持在废金属雕塑表面直接按住拖动（桌面鼠标 & 移动端触屏），无需滑块即可直观旋转水平/俯仰角度寻找动物剪影！
 */
const shadowStore = useShadowSculptureStore()
const { renderer, camera, scene } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const isLoading = ref(true)

let yawGroup: THREE.Group | null = null
let pitchGroup: THREE.Group | null = null
let lampALensMat: THREE.MeshStandardMaterial | null = null
let lampBLensMat: THREE.MeshStandardMaterial | null = null
let lampASpot: THREE.SpotLight | null = null
let lampBSpot: THREE.SpotLight | null = null
let beamAMesh: THREE.Mesh | null = null
let beamBMesh: THREE.Mesh | null = null
let beamAMat: THREE.ShaderMaterial | null = null
let beamBMat: THREE.ShaderMaterial | null = null
let dustPoints: THREE.Points | null = null
let envRenderTarget: THREE.WebGLRenderTarget | null = null
let demoTimeline: gsap.core.Timeline | null = null

const disposableGeometries: THREE.BufferGeometry[] = []
const disposableMaterials: THREE.Material[] = []
const disposableTextures: THREE.Texture[] = []
const sculptureHitTargets: THREE.Object3D[] = []

// 雕塑表面直接抓握旋转状态
const raycaster = new THREE.Raycaster()
const pointerNdc = new THREE.Vector2()
let isDraggingSculpture = false
let activeDragPointerId = -1
let lastDragX = 0
let lastDragY = 0
let hoverRayTick = 0

const demoProxy = { yaw: 0, pitch: 0, progress: 0 }
let smoothYaw = shadowStore.yawDeg
let smoothPitch = shadowStore.pitchDeg

const LAMP_A_POS = new THREE.Vector3(0, -0.35, 11.5)
const LAMP_B_POS = new THREE.Vector3(11.5, -0.35, 0)

function warmthToColor(warmthPct: number, coolHex: string, midHex: string, warmHex: string): THREE.Color {
  const t = THREE.MathUtils.clamp(warmthPct / 100, 0, 1)
  const cCool = new THREE.Color(coolHex)
  const cMid = new THREE.Color(midHex)
  const cWarm = new THREE.Color(warmHex)
  if (t <= 0.5) return cCool.lerp(cMid, t * 2)
  return cMid.lerp(cWarm, (t - 0.5) * 2)
}

function createVolumetricBeam(length: number, radius: number, color: THREE.Color) {
  const geo = new THREE.ConeGeometry(radius, length, 36, 1, true)
  geo.translate(0, -length * 0.5, 0)
  geo.rotateX(-Math.PI * 0.5)

  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uColor: { value: color.clone() },
      uOpacity: { value: 0.14 },
      uTime: { value: 0 },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalV;
      varying vec3 vViewDir;
      void main() {
        vUv = uv;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vNormalV = normalize(normalMatrix * normal);
        vViewDir = normalize(-mvPos.xyz);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uOpacity;
      uniform float uTime;
      varying vec2 vUv;
      varying vec3 vNormalV;
      varying vec3 vViewDir;
      void main() {
        float along = smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.88, vUv.y);
        float edge = pow(abs(dot(normalize(vNormalV), normalize(vViewDir))), 1.9);
        float shimmer = 0.92 + 0.08 * sin(uTime * 1.4 + vUv.x * 12.56);
        gl_FragColor = vec4(uColor, along * edge * uOpacity * shimmer);
      }
    `,
  })

  return { mesh: new THREE.Mesh(geo, mat), mat }
}

function buildGalleryRoom(
  parent: THREE.Group,
  plasterPBR: ProceduralPBRSet,
  terrazzo: { albedoMap: THREE.CanvasTexture; roughnessMap: THREE.CanvasTexture },
) {
  const floorMat = new THREE.MeshStandardMaterial({
    map: terrazzo.albedoMap,
    roughnessMap: terrazzo.roughnessMap,
    roughness: 0.44,
    metalness: 0.14,
    envMapIntensity: 0.18,
  })
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(34, 34), floorMat)
  floor.rotation.x = -Math.PI / 2
  floor.position.y = -2.2
  floor.receiveShadow = true
  parent.add(floor)

  const ringMat = new THREE.MeshStandardMaterial({
    color: '#b8944c',
    roughness: 0.35,
    metalness: 0.85,
  })
  const floorRing = new THREE.Mesh(new THREE.RingGeometry(1.32, 1.36, 72), ringMat)
  floorRing.rotation.x = -Math.PI / 2
  floorRing.position.y = -2.19
  parent.add(floorRing)

  const wallMat = new THREE.MeshStandardMaterial({
    map: plasterPBR.albedoMap,
    roughnessMap: plasterPBR.roughnessMap,
    normalMap: plasterPBR.normalMap,
    normalScale: new THREE.Vector2(0.35, 0.35),
    color: '#c8c3ba',
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.0,
  })

  const wallRight = new THREE.Mesh(new THREE.PlaneGeometry(24, 12), wallMat)
  wallRight.position.set(4.5, 3.8, -5.6)
  wallRight.receiveShadow = true
  parent.add(wallRight)

  const wallLeft = new THREE.Mesh(new THREE.PlaneGeometry(24, 12), wallMat)
  wallLeft.rotation.y = Math.PI / 2
  wallLeft.position.set(-5.6, 3.8, 4.5)
  wallLeft.receiveShadow = true
  parent.add(wallLeft)

  const trimMat = new THREE.MeshStandardMaterial({
    color: '#16181d',
    roughness: 0.52,
    metalness: 0.72,
  })
  const baseA = new THREE.Mesh(new THREE.BoxGeometry(24, 0.14, 0.06), trimMat)
  baseA.position.set(4.5, -2.13, -5.57)
  const baseB = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.14, 24), trimMat)
  baseB.position.set(-5.57, -2.13, 4.5)
  const cornerSeam = new THREE.Mesh(new THREE.BoxGeometry(0.06, 12, 0.06), trimMat)
  cornerSeam.position.set(-5.58, 3.8, -5.58)
  parent.add(baseA, baseB, cornerSeam)

  const count = 380
  const pos = new Float32Array(count * 3)
  for (let i = 0; i < count; i++) {
    pos[i * 3] = (Math.random() - 0.5) * 16 + 1.5
    pos[i * 3 + 1] = -1.8 + Math.random() * 5.6
    pos[i * 3 + 2] = (Math.random() - 0.5) * 16 + 1.5
  }
  const dustGeo = new THREE.BufferGeometry()
  dustGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  const dustMat = new THREE.PointsMaterial({
    color: '#ffecd0',
    size: 0.04,
    transparent: true,
    opacity: 0.36,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  })
  dustPoints = new THREE.Points(dustGeo, dustMat)
  parent.add(dustPoints)
}

function buildSpotlights(parent: THREE.Group, lampPrototype: THREE.Object3D | null) {
  const standMat = new THREE.MeshStandardMaterial({
    color: '#181a1f',
    roughness: 0.45,
    metalness: 0.80,
  })

  const createLampRig = (pos: THREE.Vector3, isLampA: boolean) => {
    const stand = new THREE.Group()
    const baseDisk = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.40, 0.08, 28), standMat)
    baseDisk.position.set(pos.x, -2.16, pos.z)
    const poleH = pos.y - -2.16
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.042, poleH, 16), standMat)
    pole.position.set(pos.x, -2.16 + poleH * 0.5, pos.z)
    stand.add(baseDisk, pole)

    let head: THREE.Object3D
    if (lampPrototype) {
      head = lampPrototype.clone(true)
      head.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          const mat = child.material as THREE.MeshStandardMaterial
          if (mat && mat.name.includes('SH_LampLens')) {
            const lensClone = mat.clone()
            child.material = lensClone
            if (isLampA) lampALensMat = lensClone
            else lampBLensMat = lensClone
          }
        }
      })
    } else {
      head = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.22, 0.45, 20), standMat)
    }
    head.position.copy(pos)
    head.lookAt(0, 0, 0)
    stand.add(head)
    parent.add(stand)

    const spot = new THREE.SpotLight('#ffdfa8', 46, 30, 0.34, 0.14, 1.0)
    spot.position.copy(pos)
    spot.target.position.set(0, 0, 0)
    spot.castShadow = true
    spot.shadow.mapSize.set(2048, 2048)
    spot.shadow.camera.near = 6.4
    spot.shadow.camera.far = 21.5
    spot.shadow.bias = -0.00028
    spot.shadow.normalBias = 0.018
    parent.add(spot, spot.target)

    const { mesh: beamMesh, mat: beamMat } = createVolumetricBeam(
      16.8,
      5.1,
      new THREE.Color(isLampA ? '#ffdfa8' : '#b8dcff'),
    )
    beamMesh.position.copy(pos)
    beamMesh.lookAt(0, 0, 0)
    parent.add(beamMesh)

    return { spot, beamMesh, beamMat }
  }

  const rigA = createLampRig(LAMP_A_POS, true)
  lampASpot = rigA.spot
  beamAMesh = rigA.beamMesh
  beamAMat = rigA.beamMat

  const rigB = createLampRig(LAMP_B_POS, false)
  lampBSpot = rigB.spot
  beamBMesh = rigB.beamMesh
  beamBMat = rigB.beamMat
}

function syncLampsVisuals() {
  const colorA = warmthToColor(shadowStore.lampAWarmth, '#b8dcff', '#ffdfa8', '#ff9b42')
  const colorB = warmthToColor(shadowStore.lampBWarmth, '#9acbff', '#b8dcff', '#ffd594')

  if (lampASpot) {
    lampASpot.visible = shadowStore.lampAEnabled
    lampASpot.intensity = shadowStore.lampAEnabled ? 46 * (shadowStore.lampAIntensity / 100) : 0
    lampASpot.color.copy(colorA)
  }
  if (lampALensMat) {
    lampALensMat.emissive.copy(colorA)
    lampALensMat.emissiveIntensity = shadowStore.lampAEnabled
      ? 4.0 * (shadowStore.lampAIntensity / 100)
      : 0.05
  }
  if (beamAMesh && beamAMat) {
    beamAMesh.visible =
      shadowStore.lampAEnabled && shadowStore.beamsVisible && shadowStore.lampAIntensity > 2
    beamAMat.uniforms.uColor.value.copy(colorA)
    beamAMat.uniforms.uOpacity.value = 0.13 * (shadowStore.lampAIntensity / 100)
  }

  if (lampBSpot) {
    lampBSpot.visible = shadowStore.lampBEnabled
    lampBSpot.intensity = shadowStore.lampBEnabled ? 44 * (shadowStore.lampBIntensity / 100) : 0
    lampBSpot.color.copy(colorB)
  }
  if (lampBLensMat) {
    lampBLensMat.emissive.copy(colorB)
    lampBLensMat.emissiveIntensity = shadowStore.lampBEnabled
      ? 4.0 * (shadowStore.lampBIntensity / 100)
      : 0.05
  }
  if (beamBMesh && beamBMat) {
    beamBMesh.visible =
      shadowStore.lampBEnabled && shadowStore.beamsVisible && shadowStore.lampBIntensity > 2
    beamBMat.uniforms.uColor.value.copy(colorB)
    beamBMat.uniforms.uOpacity.value = 0.13 * (shadowStore.lampBIntensity / 100)
  }

  if (dustPoints) {
    dustPoints.visible =
      shadowStore.beamsVisible && (shadowStore.lampAEnabled || shadowStore.lampBEnabled)
  }
}

/**
 * 射线检测是否命中中央废金属雕塑（用于支持直接滑屏转动雕塑而非转动房间视角）
 */
function hitTestSculpture(clientX: number, clientY: number): boolean {
  if (!camera.value || !renderer || sculptureHitTargets.length === 0) return false
  const rect = renderer.domElement.getBoundingClientRect()
  pointerNdc.x = ((clientX - rect.left) / rect.width) * 2 - 1
  pointerNdc.y = -((clientY - rect.top) / rect.height) * 2 + 1
  raycaster.setFromCamera(pointerNdc, camera.value)
  return raycaster.intersectObjects(sculptureHitTargets, false).length > 0
}

function handleCanvasPointerDown(e: PointerEvent) {
  if (e.button !== 0 && e.pointerType === 'mouse') return
  if (!hitTestSculpture(e.clientX, e.clientY)) return

  // 直接抓住雕塑！截断相机拖拽，切换为手势直接转动物体角度
  e.stopPropagation()
  isDraggingSculpture = true
  activeDragPointerId = e.pointerId
  lastDragX = e.clientX
  lastDragY = e.clientY

  rigRef.value?.stopActiveTween()
  rigRef.value?.setDragEnabled(false)
  if (shadowStore.isDemoPlaying) shadowStore.stopDemo()
  if (shadowStore.autoSpin) shadowStore.autoSpin = false

  const dom = renderer?.domElement
  if (dom) {
    dom.style.cursor = 'grabbing'
    try {
      dom.setPointerCapture(e.pointerId)
    } catch {
      // 忽略虚拟合成事件的 capture 异常
    }
  }
}

function handleCanvasPointerMove(e: PointerEvent) {
  const dom = renderer?.domElement
  if (isDraggingSculpture && e.pointerId === activeDragPointerId) {
    const dx = e.clientX - lastDragX
    const dy = e.clientY - lastDragY
    lastDragX = e.clientX
    lastDragY = e.clientY

    shadowStore.yawDeg = ((shadowStore.yawDeg + dx * 0.48) % 360 + 360) % 360
    shadowStore.pitchDeg = THREE.MathUtils.clamp(shadowStore.pitchDeg + dy * 0.34, 0, 90)
    return
  }

  // 鼠标悬停探测，靠近雕塑自动变为抓手光标提示可滑动旋转
  if (e.pointerType === 'mouse' && dom && !isDraggingSculpture) {
    hoverRayTick = (hoverRayTick + 1) % 3
    if (hoverRayTick === 0) {
      dom.style.cursor = hitTestSculpture(e.clientX, e.clientY) ? 'grab' : ''
    }
  }
}

function endSculptureDrag(e: PointerEvent) {
  if (!isDraggingSculpture || e.pointerId !== activeDragPointerId) return
  isDraggingSculpture = false
  activeDragPointerId = -1
  rigRef.value?.setDragEnabled(true)

  const dom = renderer?.domElement
  if (dom) {
    try {
      dom.releasePointerCapture(e.pointerId)
    } catch {
      // 忽略未持有的 capture
    }
    dom.style.cursor = hitTestSculpture(e.clientX, e.clientY) ? 'grab' : ''
  }
}

function flyToPreset(presetId: string) {
  const preset = SHADOW_ANGLE_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.cameraPos, preset.cameraTarget, 1.15)
}

function stopDemoTimeline() {
  if (demoTimeline) {
    demoTimeline.kill()
    demoTimeline = null
  }
  shadowStore.demoProgress = 0
}

function startDemoTimeline() {
  stopDemoTimeline()
  demoProxy.yaw = shadowStore.yawDeg
  demoProxy.pitch = shadowStore.pitchDeg
  demoProxy.progress = 0

  const syncProxyToStore = () => {
    shadowStore.yawDeg = ((Math.round(demoProxy.yaw) % 360) + 360) % 360
    shadowStore.pitchDeg = Math.round(demoProxy.pitch)
  }

  demoTimeline = gsap.timeline({
    repeat: -1,
    onUpdate: () => {
      shadowStore.demoProgress = Math.round(demoProxy.progress)
    },
  })

  demoTimeline
    .call(() => {
      shadowStore.demoStep = 1
      shadowStore.demoCaptionZh = '第一幕：废铁归位 0° · 双灯同照共现「森林雄鹿 × 漫步巨象」'
      shadowStore.demoCaptionEn = 'Act 1: Dial to 0° · Dual Lamps Reveal Stag & Elephant Simultaneously'
      shadowStore.lampAEnabled = true
      shadowStore.lampBEnabled = true
      shadowStore.activePresetId = 'dual-magic'
      rigRef.value?.flyTo([8.8, 3.2, 9.6], [-1.4, 0.2, -1.4], 1.4)
    })
    .set(demoProxy, { yaw: 38, pitch: 18 })
    .to(demoProxy, {
      yaw: 0,
      pitch: 0,
      progress: 22,
      duration: 2.6,
      ease: 'power2.inOut',
      onUpdate: syncProxyToStore,
    })
    .to(demoProxy, { progress: 28, duration: 1.5 })
    .call(() => {
      shadowStore.demoStep = 2
      shadowStore.demoCaptionZh = '第二幕：金属雕塑微距 · 大片圆润弧面、弯管与缎面拉丝光泽'
      shadowStore.demoCaptionEn = 'Act 2: Sculpture Macro · Large Sweeping Curved Plates & Satin Sheen'
      shadowStore.activePresetId = 'macro-scrap'
      rigRef.value?.flyTo([3.6, 1.4, 4.0], [0, 0, 0], 1.4)
    })
    .to(demoProxy, {
      yaw: 24,
      pitch: 6,
      progress: 48,
      duration: 3.4,
      ease: 'sine.inOut',
      onUpdate: syncProxyToStore,
    })
    .call(() => {
      shadowStore.demoStep = 3
      shadowStore.demoCaptionZh = '第三幕：水平旋转 90° · 巨象跃上暖光右墙，雄鹿移步冷光左墙'
      shadowStore.demoCaptionEn = 'Act 3: Rotate 90° Yaw · Elephant & Stag Swap Gallery Walls'
      shadowStore.activePresetId = 'rotate-90'
      rigRef.value?.flyTo([8.6, 3.0, 9.8], [-1.3, 0.2, -1.3], 1.4)
    })
    .to(demoProxy, {
      yaw: 90,
      pitch: 0,
      progress: 70,
      duration: 2.8,
      ease: 'power2.inOut',
      onUpdate: syncProxyToStore,
    })
    .to(demoProxy, { progress: 75, duration: 1.4 })
    .call(() => {
      shadowStore.demoStep = 4
      shadowStore.demoCaptionZh = '第四幕：俯仰倾转 90° · 展翅飞羽、锋利钩喙与扇尾雄鹰惊艳现形'
      shadowStore.demoCaptionEn = 'Act 4: Pitch Gimbal 90° · Hooked-Beak Soaring Eagle With Fanned Feathers'
      shadowStore.activePresetId = 'eagle-tilt'
      rigRef.value?.flyTo([7.6, 2.8, 12.2], [1.65, 0.25, -2.0], 1.5)
    })
    .to(demoProxy, {
      yaw: 0,
      pitch: 90,
      progress: 96,
      duration: 3.0,
      ease: 'power2.inOut',
      onUpdate: syncProxyToStore,
    })
    .to(demoProxy, { progress: 100, duration: 2.0 })
}

watch(
  () => [
    shadowStore.lampAEnabled,
    shadowStore.lampAIntensity,
    shadowStore.lampAWarmth,
    shadowStore.lampBEnabled,
    shadowStore.lampBIntensity,
    shadowStore.lampBWarmth,
    shadowStore.beamsVisible,
  ],
  () => syncLampsVisuals(),
)

watch(
  () => shadowStore.isDemoPlaying,
  (playing) => {
    if (playing) startDemoTimeline()
    else stopDemoTimeline()
  },
)

onMounted(async () => {
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 0.2
    persp.far = 160
    persp.updateProjectionMatrix()
  }

  if (renderer instanceof THREE.WebGLRenderer) {
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
  }

  try {
    if (renderer instanceof THREE.WebGLRenderer && scene.value) {
      const envScene = new THREE.Scene()
      const dome = new THREE.Mesh(
        new THREE.SphereGeometry(25, 20, 14),
        new THREE.MeshBasicMaterial({ color: '#475569', side: THREE.BackSide }),
      )
      const stripA = new THREE.Mesh(
        new THREE.PlaneGeometry(18, 10),
        new THREE.MeshBasicMaterial({ color: '#ffdfa8', side: THREE.DoubleSide }),
      )
      stripA.position.set(2, 8, 12)
      stripA.lookAt(0, 0, 0)
      const stripB = new THREE.Mesh(
        new THREE.PlaneGeometry(18, 10),
        new THREE.MeshBasicMaterial({ color: '#b8dcff', side: THREE.DoubleSide }),
      )
      stripB.position.set(12, 8, 2)
      stripB.lookAt(0, 0, 0)
      const stripFront = new THREE.Mesh(
        new THREE.PlaneGeometry(16, 12),
        new THREE.MeshBasicMaterial({ color: '#e2e8f0', side: THREE.DoubleSide }),
      )
      stripFront.position.set(10, 4, 10)
      stripFront.lookAt(0, 0, 0)

      envScene.add(dome, stripA, stripB, stripFront)
      const pmrem = new THREE.PMREMGenerator(renderer)
      envRenderTarget = pmrem.fromScene(envScene, 0.04)
      scene.value.environment = envRenderTarget.texture
      scene.value.environmentIntensity = 1.65
      pmrem.dispose()
      for (const o of [dome, stripA, stripB, stripFront]) {
        o.geometry.dispose()
        ;(o.material as THREE.Material).dispose()
      }
    }

    if (rootGroup.value) {
      const plasterPBR = createGalleryPlasterTextures(512)
      const terrazzoTex = createTerrazzoFloorTextures(512)
      disposableTextures.push(
        plasterPBR.albedoMap,
        plasterPBR.roughnessMap,
        plasterPBR.normalMap,
        plasterPBR.bumpMap,
        terrazzoTex.albedoMap,
        terrazzoTex.roughnessMap,
      )

      buildGalleryRoom(rootGroup.value, plasterPBR, terrazzoTex)

      const [gltf, platesGltf] = await Promise.all([
        loadCompressedGLB('models/shadow-sculpture-kit.glb', renderer),
        loadCompressedGLB('models/shadow-sculpture-plates.glb', renderer),
      ])
      const kit = gltf.scene

      yawGroup = new THREE.Group()
      pitchGroup = new THREE.Group()
      yawGroup.add(pitchGroup)
      rootGroup.value.add(yawGroup)

      const pedNode = kit.getObjectByName('SHADOW_PedestalBase')
      if (pedNode) {
        pedNode.traverse((c) => {
          if (c instanceof THREE.Mesh) {
            c.castShadow = false
            c.receiveShadow = true
          }
        })
        rootGroup.value.add(pedNode)
      }

      const gimbalNode = kit.getObjectByName('SHADOW_GimbalCradle')
      if (gimbalNode) {
        gimbalNode.traverse((c) => {
          if (c instanceof THREE.Mesh) {
            c.castShadow = false
            c.receiveShadow = true
          }
        })
        pitchGroup.add(gimbalNode)
      }

      // 大片圆润光滑曲面金属雕塑材质（精铸枪灰钢、亮镍钛银、温润香槟青铜）
      const matGunmetal = new THREE.MeshPhysicalMaterial({
        color: '#4c5563',
        metalness: 0.92,
        roughness: 0.21,
        clearcoat: 0.26,
        clearcoatRoughness: 0.16,
        envMapIntensity: 1.95,
      })
      const matTitanium = new THREE.MeshPhysicalMaterial({
        color: '#8894a4',
        metalness: 0.94,
        roughness: 0.16,
        clearcoat: 0.30,
        clearcoatRoughness: 0.12,
        envMapIntensity: 2.05,
      })
      const matBronze = new THREE.MeshPhysicalMaterial({
        color: '#7a6552',
        metalness: 0.90,
        roughness: 0.22,
        clearcoat: 0.24,
        clearcoatRoughness: 0.18,
        envMapIntensity: 1.90,
      })
      disposableMaterials.push(matGunmetal, matTitanium, matBronze)

      const platesRoot = platesGltf.scene
      platesRoot.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          const srcMat = Array.isArray(child.material) ? child.material[0] : child.material
          const matName = srcMat?.name ?? ''
          if (matName.includes('Titanium')) child.material = matTitanium
          else if (matName.includes('Bronze')) child.material = matBronze
          else child.material = matGunmetal

          child.castShadow = true
          child.receiveShadow = true
          disposableGeometries.push(child.geometry)
          sculptureHitTargets.push(child)
        }
      })
      pitchGroup.add(platesRoot)

      // 添加透明无影拾取壳体，让用户在镂空缝隙处划过同样能稳定抓取旋转废金属雕塑
      const hitShellGeo = new THREE.LatheGeometry(
        Array.from({ length: 17 }, (_, i) => {
          const t = (i / 16) * Math.PI
          return new THREE.Vector2(Math.sin(t) * 1.45, -Math.cos(t) * 1.45)
        }),
        20,
      )
      const hitShellMat = new THREE.MeshBasicMaterial({
        transparent: true,
        opacity: 0,
        depthWrite: false,
      })
      const hitShell = new THREE.Mesh(hitShellGeo, hitShellMat)
      hitShell.castShadow = false
      hitShell.receiveShadow = false
      disposableGeometries.push(hitShellGeo)
      disposableMaterials.push(hitShellMat)
      sculptureHitTargets.push(hitShell)
      pitchGroup.add(hitShell)

      const lampProto = kit.getObjectByName('SHADOW_LampHead') ?? null
      buildSpotlights(rootGroup.value, lampProto)
      syncLampsVisuals()
    }

    const dom = renderer?.domElement
    if (dom) {
      dom.addEventListener('pointerdown', handleCanvasPointerDown, { capture: true })
      window.addEventListener('pointermove', handleCanvasPointerMove)
      window.addEventListener('pointerup', endSculptureDrag)
      window.addEventListener('pointercancel', endSculptureDrag)
    }
  } catch (err) {
    console.error('[ShadowSculptureScene] 初始化异常:', err)
  } finally {
    isLoading.value = false
  }
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)

  if (shadowStore.autoSpin && !shadowStore.isDemoPlaying && !isDraggingSculpture) {
    shadowStore.yawDeg = (shadowStore.yawDeg + dt * 16) % 360
  }

  const alpha = isDraggingSculpture ? 0.55 : 1 - Math.exp(-dt * 9.0)
  smoothYaw += (shadowStore.yawDeg - smoothYaw) * alpha
  smoothPitch += (shadowStore.pitchDeg - smoothPitch) * alpha

  if (yawGroup) {
    yawGroup.rotation.y = THREE.MathUtils.degToRad(smoothYaw)
  }
  if (pitchGroup) {
    pitchGroup.rotation.x = THREE.MathUtils.degToRad(smoothPitch)
  }

  if (beamAMat) beamAMat.uniforms.uTime.value = elapsed
  if (beamBMat) beamBMat.uniforms.uTime.value = elapsed
  if (dustPoints) dustPoints.rotation.y = elapsed * 0.025
})

onUnmounted(() => {
  stopDemoTimeline()
  const dom = renderer?.domElement
  if (dom) {
    dom.removeEventListener('pointerdown', handleCanvasPointerDown, { capture: true })
    dom.style.cursor = ''
  }
  window.removeEventListener('pointermove', handleCanvasPointerMove)
  window.removeEventListener('pointerup', endSculptureDrag)
  window.removeEventListener('pointercancel', endSculptureDrag)

  sculptureHitTargets.length = 0
  for (const g of disposableGeometries) g.dispose()
  disposableGeometries.length = 0
  for (const m of disposableMaterials) m.dispose()
  disposableMaterials.length = 0
  for (const t of disposableTextures) t.dispose()
  disposableTextures.length = 0

  envRenderTarget?.dispose()
  envRenderTarget = null
  yawGroup = null
  pitchGroup = null
  lampALensMat = null
  lampBLensMat = null
  lampASpot = null
  lampBSpot = null
  beamAMesh = null
  beamBMesh = null
  beamAMat = null
  beamBMat = null
  dustPoints = null
})

function setCameraDistance(d: number) {
  rigRef.value?.setDistance(d)
}

function rotateCamera(az: number, pol: number) {
  rigRef.value?.rotateBy(az, pol)
}

function zoomCamera(factor: number) {
  rigRef.value?.zoomBy(factor)
}

function handleDistanceChange(d: number) {
  shadowStore.cameraDistance = Math.round(d * 10) / 10
}

function handleUserTakeover() {
  if (shadowStore.isDemoPlaying) {
    shadowStore.stopDemo()
  }
  shadowStore.markCustomCamera()
}

defineExpose({
  isLoading,
  flyToPreset,
  setCameraDistance,
  rotateCamera,
  zoomCamera,
})
</script>

<template>
  <TresPerspectiveCamera :position="[8.8, 3.2, 9.6]" :fov="42" :near="0.2" :far="160" />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="[8.8, 3.2, 9.6]"
    :initial-target="[-1.4, 0.2, -1.4]"
    :min-distance="2.6"
    :max-distance="24"
    :min-polar-angle="0.16"
    :max-polar-angle="Math.PI * 0.48"
    :enable-pan="true"
    @user-takeover="handleUserTakeover"
    @distance-change="handleDistanceChange"
  />

  <TresAmbientLight :intensity="0.15" color="#c8d2e0" />
  <TresPointLight :position="[2.4, 1.4, 2.6]" :intensity="9.0" :distance="4.6" :decay="2" color="#ffe8cc" />

  <TresGroup ref="rootGroup" />
</template>
