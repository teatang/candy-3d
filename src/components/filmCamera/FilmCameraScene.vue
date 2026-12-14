<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import gsap from 'gsap'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import {
  CAMERA_ASSEMBLIES,
  FILM_CAMERA_PRESETS,
  STUDIO_THEMES,
  type CameraAssemblySpec,
} from '@/data/filmCameraData'
import { useAppStore } from '@/stores/app'
import { useFilmCameraStore } from '@/stores/filmCamera'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'
import type { FilmProjectedLabel } from '@/components/filmCamera/FilmCameraLabelsOverlay.vue'

/**
 * 复古机械胶片相机（Candy M-35）实时 3D 爆炸图核心场景组件
 * - 14 个 Blender 精密机械总成按正交轴（光轴 Z / 垂直轴 Y）无级平滑拆解
 * - 50mm f/1.4 镜头 5 枚多层镀膜光学镜片在炸开时同轴独立扇开呈现内部光路
 * - 十片式可变光圈实时随 f/1.4 - f/16 滑块收缩与张开
 * - 全机械快门联动周期动画：按动快门钮 -> 45° 反光镜上翻 -> 钛合金帘幕开闭 -> 擒纵齿轮与过片扳手联动
 * - 支持点选任意 3D 零件高亮聚焦、银黑/全黑露铜涂装切换、三大影棚布光与装配轴线导引
 */
const emit = defineEmits<{
  labelsUpdate: [labels: FilmProjectedLabel[]]
}>()

const appStore = useAppStore()
const filmStore = useFilmCameraStore()
const { renderer, camera, scene, sizes } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const cameraRootGroup = shallowRef<THREE.Group | null>(null)
const keyLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const fillLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const rimLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const isLoading = ref(true)

interface AssemblyRuntime {
  spec: CameraAssemblySpec
  group: THREE.Object3D
  anchorLocal: THREE.Vector3
  basePos: THREE.Vector3
  meshes: THREE.Mesh[]
}

const assemblyMap = new Map<string, AssemblyRuntime>()
const opticalGlassNodes: { node: THREE.Object3D; basePos: THREE.Vector3; spreadZ: number }[] = []
const irisBlades: { node: THREE.Object3D; baseQuat: THREE.Quaternion }[] = []
const silverChromeMaterials: THREE.MeshStandardMaterial[] = []
const pickableMeshes: THREE.Mesh[] = []

let advanceLeverNode: THREE.Object3D | null = null
let advanceLeverBaseYRot = 0
let shutterBtnNode: THREE.Object3D | null = null
let shutterBtnBaseY = 0
let reflexMirrorNode: THREE.Object3D | null = null
let reflexMirrorBaseXRot = 0
let shutterCurtainNode: THREE.Object3D | null = null
let escapementGearNode: THREE.Object3D | null = null
let sprocketDrumNode: THREE.Object3D | null = null

let guideLineSegments: THREE.LineSegments | null = null
let guideLinePositions: Float32Array | null = null
let guideLineMat: THREE.LineBasicMaterial | null = null
let studioBackdropMat: THREE.ShaderMaterial | null = null
let pedestalRingMat: THREE.MeshBasicMaterial | null = null
let envRenderTarget: THREE.WebGLRenderTarget | null = null
let shutterTimeline: gsap.core.Timeline | null = null
let demoTimeline: gsap.core.Timeline | null = null
const demoProxy = { explode: 78, closure: 28, progress: 0 }
let savedDemoFinish: 'silver' | 'black' = 'silver'
let savedDemoTheme: 'gallery' | 'daylight' | 'darkroom' = 'gallery'

const raycaster = new THREE.Raycaster()
const pointerNdc = new THREE.Vector2()
let pointerDownPos = { x: 0, y: 0 }

// 运行时平滑阻尼状态
let smoothExplode = filmStore.explodeProgress / 100
let smoothClosure = filmStore.apertureClosure / 100
const animState = {
  plungerDrop: 0,
  mirrorFlip: 0,
  curtainOpen: 0,
  leverSweep: 0,
  gearSpin: 0,
  spoolSpin: 0,
}

const zAxis = new THREE.Vector3(0, 0, 1)
const tmpQuat = new THREE.Quaternion()
const tmpWorld = new THREE.Vector3()
const originalEmissives = new Map<THREE.Material, { color: number; intensity: number }>()

/**
 * 构建平滑渐变影棚穹顶与地面转盘刻度台
 */
function buildStudioEnvironment(parent: THREE.Group) {
  const initialTheme = STUDIO_THEMES[filmStore.studioTheme]
  studioBackdropMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uTopColor: { value: new THREE.Color(initialTheme.bgTop) },
      uBottomColor: { value: new THREE.Color(initialTheme.bgBottom) },
      uGlowColor: { value: new THREE.Color(initialTheme.glowColor) },
    },
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 uTopColor;
      uniform vec3 uBottomColor;
      uniform vec3 uGlowColor;
      varying vec3 vWorldPos;
      void main() {
        vec3 dir = normalize(vWorldPos);
        float h = clamp((dir.y + 0.35) / 1.15, 0.0, 1.0);
        vec3 baseGrad = mix(uBottomColor, uTopColor, smoothstep(0.0, 1.0, h));
        // 中心舞台柔光射灯背光晕，衬托黑色荔枝纹皮革与镀铬机械金属质感
        float halo = pow(max(0.0, 1.0 - abs(dir.y - 0.08) * 1.45), 2.4);
        gl_FragColor = vec4(mix(baseGrad, uGlowColor, halo * 0.62), 1.0);
      }
    `,
  })
  const dome = new THREE.Mesh(new THREE.SphereGeometry(220, 32, 24), studioBackdropMat)
  dome.name = 'StudioCyclorama'
  parent.add(dome)

  // 影棚磨砂暗调展台圆盘（位于 Y=-9.2，承接清晰柔影且与底盖全拆解留出余裕）
  const stageY = -9.2
  const stageGeo = new THREE.CylinderGeometry(28, 30, 0.6, 64)
  const stageMat = new THREE.MeshStandardMaterial({
    color: initialTheme.floorColor,
    roughness: 0.72,
    metalness: 0.18,
  })
  const stage = new THREE.Mesh(stageGeo, stageMat)
  stage.position.set(0, stageY - 0.3, 4.5)
  stage.receiveShadow = true
  parent.add(stage)

  // 精密切分圆环刻度线（工业展台美学）
  pedestalRingMat = new THREE.MeshBasicMaterial({
    color: initialTheme.lineColor,
    transparent: true,
    opacity: 0.28,
  })
  for (const r of [11.5, 19.5, 26.8]) {
    const ringGeo = new THREE.RingGeometry(r, r + 0.09, 96)
    ringGeo.rotateX(-Math.PI / 2)
    const ring = new THREE.Mesh(ringGeo, pedestalRingMat)
    ring.position.set(0, stageY + 0.015, 4.5)
    parent.add(ring)
  }
}

/**
 * 更新三大影棚布光主题
 */
function applyStudioTheme() {
  const cfg = STUDIO_THEMES[filmStore.studioTheme]
  if (studioBackdropMat) {
    studioBackdropMat.uniforms.uTopColor.value.set(cfg.bgTop)
    studioBackdropMat.uniforms.uBottomColor.value.set(cfg.bgBottom)
    studioBackdropMat.uniforms.uGlowColor.value.set(cfg.glowColor)
  }
  if (guideLineMat) {
    guideLineMat.color.set(cfg.lineColor)
  }
  if (pedestalRingMat) {
    pedestalRingMat.color.set(cfg.lineColor)
  }
  if (keyLightRef.value) {
    keyLightRef.value.color.set(cfg.keyColor)
    keyLightRef.value.intensity = cfg.keyIntensity
  }
  if (fillLightRef.value) {
    fillLightRef.value.color.set(cfg.fillColor)
    fillLightRef.value.intensity = cfg.fillIntensity
  }
  if (rimLightRef.value) {
    rimLightRef.value.color.set(cfg.rimColor)
    rimLightRef.value.intensity = cfg.rimIntensity
  }
}

/**
 * 动态切换车身饰面：经典银黑熊猫 vs 全黑露铜（Black Paint）
 */
function applyBodyFinish() {
  const isSilver = filmStore.bodyFinish === 'silver'
  for (const mat of silverChromeMaterials) {
    if (isSilver) {
      mat.color.setRGB(0.86, 0.87, 0.89)
      mat.roughness = 0.2
      mat.metalness = 0.94
    } else {
      // 经典亮黑烤漆露铜质感（略带深青铜光泽）
      mat.color.setRGB(0.085, 0.082, 0.075)
      mat.roughness = 0.24
      mat.metalness = 0.78
    }
    mat.needsUpdate = true
  }
}

/**
 * 高亮选中部件的微弱琥珀边缘发光提示
 */
function applyPartHighlight() {
  const selectedId = filmStore.selectedPartId
  for (const rt of assemblyMap.values()) {
    const isSelected = rt.spec.id === selectedId
    for (const mesh of rt.meshes) {
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
      for (const m of mats) {
        if (m instanceof THREE.MeshStandardMaterial) {
          const orig = originalEmissives.get(m)
          if (isSelected) {
            m.emissive.set('#f59e0b')
            m.emissiveIntensity = 0.24
          } else if (orig) {
            m.emissive.setHex(orig.color)
            m.emissiveIntensity = orig.intensity
          }
        }
      }
    }
  }
}

/**
 * 构建正交装配导引虚线（LineSegments，随爆炸程度实时伸缩）
 */
function buildGuideLines(parent: THREE.Group) {
  const segCount = CAMERA_ASSEMBLIES.length
  guideLinePositions = new Float32Array(segCount * 2 * 3)
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(guideLinePositions, 3))
  guideLineMat = new THREE.LineBasicMaterial({
    color: STUDIO_THEMES[filmStore.studioTheme].lineColor,
    transparent: true,
    opacity: 0.42,
    depthWrite: false,
  })
  guideLineSegments = new THREE.LineSegments(geo, guideLineMat)
  guideLineSegments.frustumCulled = false
  guideLineSegments.name = 'ExplodeGuideLines'
  parent.add(guideLineSegments)
}

/**
 * 加载压缩后的复古机械胶片相机 GLB 资产并提取各机械总成及活动机构节点
 */
async function loadFilmCameraKit(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/film-camera-kit.glb', renderer)
  const modelRoot = gltf.scene

  // 初始化材质克隆映射以支持局部高亮而不互相串染
  const matCloneMap = new Map<THREE.Material, THREE.Material>()
  modelRoot.traverse((child) => {
    if (child instanceof THREE.Mesh) {
      child.castShadow = true
      child.receiveShadow = true
      const srcMats = Array.isArray(child.material) ? child.material : [child.material]
      const clonedMats = srcMats.map((m) => {
        if (!matCloneMap.has(m)) {
          const clone = m.clone()
          if (clone instanceof THREE.MeshStandardMaterial) {
            originalEmissives.set(clone, {
              color: clone.emissive.getHex(),
              intensity: clone.emissiveIntensity,
            })
            if (clone.name.includes('CAM_SilverChrome')) {
              silverChromeMaterials.push(clone)
            }
            if (clone.transparent || clone.opacity < 0.99) {
              clone.depthWrite = false
            }
          }
          matCloneMap.set(m, clone)
        }
        return matCloneMap.get(m)!
      })
      child.material = Array.isArray(child.material) ? clonedMats : clonedMats[0]
    }
  })

  // 建立 14 个机械总成的运行时索引与包围盒质心锚点
  for (const spec of CAMERA_ASSEMBLIES) {
    const node = modelRoot.getObjectByName(spec.nodeName)
    if (!node) continue
    node.updateMatrixWorld(true)
    const box = new THREE.Box3().setFromObject(node)
    const center = new THREE.Vector3()
    if (!box.isEmpty()) {
      box.getCenter(center)
    }
    const meshes: THREE.Mesh[] = []
    node.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.userData.assemblyId = spec.id
        meshes.push(obj)
        pickableMeshes.push(obj)
      }
    })
    assemblyMap.set(spec.id, {
      spec,
      group: node,
      anchorLocal: center,
      basePos: node.position.clone(),
      meshes,
    })
  }

  // 提取 5 枚独立光学镀膜镜片以做同轴扇形展开
  for (let i = 0; i < 5; i++) {
    const g = modelRoot.getObjectByName(`CAM_Glass_${i}`)
    if (g) {
      opticalGlassNodes.push({
        node: g,
        basePos: g.position.clone(),
        spreadZ: i * 1.15,
      })
    }
  }

  // 提取 10 片独立虹膜光圈叶片
  for (let i = 0; i < 10; i++) {
    const blade = modelRoot.getObjectByName(`CAM_Blade_${i}`)
    if (blade) {
      irisBlades.push({
        node: blade,
        baseQuat: blade.quaternion.clone(),
      })
    }
  }

  // 提取可动快门与卷片机械零件
  advanceLeverNode = modelRoot.getObjectByName('CAM_AdvanceLever') ?? null
  if (advanceLeverNode) advanceLeverBaseYRot = advanceLeverNode.rotation.y

  shutterBtnNode = modelRoot.getObjectByName('CAM_ShutterButton') ?? null
  if (shutterBtnNode) shutterBtnBaseY = shutterBtnNode.position.y

  reflexMirrorNode = modelRoot.getObjectByName('CAM_ReflexMirror') ?? null
  if (reflexMirrorNode) reflexMirrorBaseXRot = reflexMirrorNode.rotation.x

  shutterCurtainNode = modelRoot.getObjectByName('CAM_ShutterCurtain') ?? null
  escapementGearNode = modelRoot.getObjectByName('CAM_EscapementGear') ?? null
  sprocketDrumNode = modelRoot.getObjectByName('CAM_SprocketDrum') ?? null

  parent.add(modelRoot)
  applyBodyFinish()
  applyPartHighlight()
  updateAssembliesTransform(smoothExplode, smoothClosure)
}

/**
 * 更新所有 14 个总成位移、光学镜片同轴展开、光圈叶片闭合角度与导引轴线位置
 */
function updateAssembliesTransform(explodeT: number, closureT: number) {
  for (const rt of assemblyMap.values()) {
    const [dx, dy, dz] = rt.spec.explodeOffset
    rt.group.position.set(
      rt.basePos.x + dx * explodeT,
      rt.basePos.y + dy * explodeT,
      rt.basePos.z + dz * explodeT,
    )
  }

  // 五枚光学玻璃镜片沿光轴 Z 独立展开，让双高斯镜组结构清晰可见
  for (const g of opticalGlassNodes) {
    g.node.position.z = g.basePos.z + g.spreadZ * explodeT
  }

  // 十片月牙光圈叶片同步随 f/1.4 - f/16 收缩（严格沿孔径内圈交叠闭合，绝不外溢黄铜环）
  const leafSwing = THREE.MathUtils.lerp(0.0, 0.64, closureT)
  for (const b of irisBlades) {
    b.node.quaternion.copy(b.baseQuat)
    tmpQuat.setFromAxisAngle(zAxis, leafSwing)
    b.node.quaternion.multiply(tmpQuat)
  }

  // 机械快门与过片联动机构实时姿态
  if (shutterBtnNode) {
    shutterBtnNode.position.y = shutterBtnBaseY - animState.plungerDrop * 0.28
  }
  if (reflexMirrorNode) {
    reflexMirrorNode.rotation.x = reflexMirrorBaseXRot - animState.mirrorFlip * 0.68
  }
  if (shutterCurtainNode) {
    // 帘幕打开时向下缩收露出 35mm 胶片门
    shutterCurtainNode.position.y = -animState.curtainOpen * 2.1
    shutterCurtainNode.scale.y = Math.max(0.18, 1.0 - animState.curtainOpen * 0.82)
  }
  if (advanceLeverNode) {
    advanceLeverNode.rotation.y = advanceLeverBaseYRot - animState.leverSweep * 1.65
  }
  if (escapementGearNode) {
    escapementGearNode.rotation.z = animState.gearSpin * Math.PI * 3.0
  }
  if (sprocketDrumNode) {
    sprocketDrumNode.rotation.y = animState.spoolSpin * Math.PI * 1.5
  }

  // 更新正交导引轴线顶点
  if (guideLineSegments && guideLinePositions) {
    const showLines = filmStore.showGuideLines && explodeT > 0.025
    guideLineSegments.visible = showLines
    if (showLines) {
      let ptr = 0
      for (const rt of assemblyMap.values()) {
        const [dx, dy, dz] = rt.spec.explodeOffset
        const ax = rt.anchorLocal.x
        const ay = rt.anchorLocal.y
        const az = rt.anchorLocal.z
        // 起点：该零件装配态在机身上的坐标；终点：爆炸偏移后坐标
        guideLinePositions[ptr++] = ax
        guideLinePositions[ptr++] = ay
        guideLinePositions[ptr++] = az
        guideLinePositions[ptr++] = ax + dx * explodeT
        guideLinePositions[ptr++] = ay + dy * explodeT
        guideLinePositions[ptr++] = az + dz * explodeT
      }
      guideLineSegments.geometry.attributes.position.needsUpdate = true
    }
  }
}

/**
 * 触发一次完整的全机械快门释放 + 反光镜上翻 + 卷片循环
 */
function triggerMechanicalShutterCycle() {
  shutterTimeline?.kill()
  const baseGear = animState.gearSpin
  const baseSpool = animState.spoolSpin

  shutterTimeline = gsap.timeline()
  shutterTimeline
    .to(animState, { plungerDrop: 1, duration: 0.1, ease: 'power2.out' })
    .to(animState, { mirrorFlip: 1, duration: 0.11, ease: 'power2.out' }, '<0.02')
    .to(animState, { curtainOpen: 1, duration: 0.09, ease: 'power3.out' }, '<0.04')
    .to(animState, { gearSpin: baseGear + 1, duration: 0.36, ease: 'power2.out' }, '<')
    .to(animState, { curtainOpen: 0, duration: 0.12, ease: 'power2.in' }, '>+0.08')
    .to(animState, { mirrorFlip: 0, plungerDrop: 0, duration: 0.16, ease: 'power2.inOut' }, '<0.02')
    .to(
      animState,
      { leverSweep: 1, spoolSpin: baseSpool + 1, duration: 0.34, ease: 'power2.inOut' },
      '>-0.02',
    )
    .to(animState, { leverSweep: 0, duration: 0.38, ease: 'power3.out' })
}

function flyToPreset(presetId: string) {
  const preset = FILM_CAMERA_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.position, preset.target, 1.1)
}

function focusOnPart(partId: string) {
  const rt = assemblyMap.get(partId)
  if (!rt || !rigRef.value || !cameraRootGroup.value) return
  rt.group.updateMatrixWorld(true)
  const t = filmStore.explodeProgress / 100
  const [dx, dy, dz] = rt.spec.explodeOffset
  const [fx, fy, fz] = rt.spec.focusOffset
  // 将局部焦距点转为世界坐标（考虑旋转后的展台）
  tmpWorld.set(
    rt.anchorLocal.x + dx * t + fx * (1 - t * 0.35),
    rt.anchorLocal.y + dy * t + fy * (1 - t * 0.35),
    rt.anchorLocal.z + dz * t + fz * (1 - t * 0.35),
  )
  cameraRootGroup.value.localToWorld(tmpWorld)

  const target: [number, number, number] = [tmpWorld.x, tmpWorld.y, tmpWorld.z]
  const offsetDir = new THREE.Vector3(0.68, 0.42, 0.85).normalize()
  const focusDist = rt.spec.id === 'chassis' || rt.spec.id === 'topplate' ? 24 : 18
  const camPos: [number, number, number] = [
    target[0] + offsetDir.x * focusDist,
    target[1] + offsetDir.y * focusDist,
    target[2] + offsetDir.z * focusDist,
  ]
  filmStore.markCustomCamera()
  rigRef.value.flyTo(camPos, target, 0.85)
}

/**
 * 停止一键编排演示并恢复用户初始涂装/影棚氛围（若有临时预览切换）
 */
function stopChoreographedDemo(restoreAppearance = true) {
  if (demoTimeline) {
    demoTimeline.kill()
    demoTimeline = null
  }
  if (restoreAppearance) {
    filmStore.bodyFinish = savedDemoFinish
    filmStore.studioTheme = savedDemoTheme
  }
  filmStore.demoProgress = 0
}

/**
 * 启动 6 幕旗舰级一键自动演示：
 * 1. 0% 合拢整机工艺特写 -> 2. 100% 正交爆炸全展 -> 3. 50mm f/1.4 光学与十片光圈动态开合 ->
 * 4. 光学五棱镜与机械快门/反光镜/过片扳手激发 -> 5. 35mm 胶卷输片后背 -> 6. 黑漆露铜典藏收官循环
 */
function startChoreographedDemo() {
  stopChoreographedDemo(false)
  savedDemoFinish = filmStore.bodyFinish
  savedDemoTheme = filmStore.studioTheme
  demoProxy.explode = filmStore.explodeProgress
  demoProxy.closure = filmStore.apertureClosure
  demoProxy.progress = 0

  const setAct = (
    step: number,
    zh: string,
    en: string,
    partId: string | null,
    presetId?: string,
  ) => {
    filmStore.demoStepIndex = step
    filmStore.demoCaptionZh = zh
    filmStore.demoCaptionEn = en
    filmStore.selectPart(partId)
    if (presetId) {
      filmStore.activePresetId = presetId
      flyToPreset(presetId)
    }
  }

  demoTimeline = gsap.timeline({
    repeat: -1,
    onUpdate: () => {
      filmStore.demoProgress = Math.round(demoProxy.progress)
    },
  })

  // Act 1 (0s - 3.8s): 整机合拢 + 前 3/4 精雕机身与镜头近景
  demoTimeline
    .call(() => {
      filmStore.bodyFinish = 'silver'
      filmStore.studioTheme = 'gallery'
      filmStore.demoStepIndex = 1
      filmStore.demoCaptionZh = '第一幕：整机合拢 · 经典圆角金属机身与雕刻铭牌'
      filmStore.demoCaptionEn = 'Act 1: Assembled Silhouette · Classic Chrome & Knurled Brass'
      filmStore.selectPart(null)
      filmStore.activePresetId = 'portrait'
      rigRef.value?.flyTo([17.5, 7.8, 31.5], [3.2, 1.2, 1.8], 1.45)
    })
    .to(demoProxy, {
      explode: 0,
      closure: 24,
      progress: 16,
      duration: 1.8,
      ease: 'power2.inOut',
      onUpdate: () => {
        filmStore.explodeProgress = Math.round(demoProxy.explode)
        filmStore.apertureClosure = Math.round(demoProxy.closure)
      },
    })
    .to(demoProxy, {
      progress: 22,
      duration: 1.8,
      onStart: () => {
        rigRef.value?.flyTo([-10.5, 8.2, 30.5], [2.8, 1.4, 2.0], 1.65)
      },
    })

    // Act 2 (3.8s - 8.0s): 全维 14 组正交爆炸展开 + 五枚镜片同轴扇开
    .call(() => {
      setAct(
        2,
        '第二幕：全维爆炸图 · 14 大机械总成与导引轴线精准分离',
        'Act 2: Full Exploded View · 14 Assemblies & Optical Separation',
        null,
        'exploded',
      )
    })
    .to(demoProxy, {
      explode: 100,
      progress: 38,
      duration: 2.3,
      ease: 'power3.out',
      onUpdate: () => {
        filmStore.explodeProgress = Math.round(demoProxy.explode)
      },
    })
    .to(demoProxy, { progress: 44, duration: 1.7 })

    // Act 3 (8.0s - 12.2s): 光学镜片组与十片虹膜光圈叶片开合
    .call(() => {
      setAct(
        3,
        '第三幕：50mm f/1.4 高斯镀膜镜组与十片虹膜光圈实时开合',
        'Act 3: 50mm f/1.4 Multi-Coated Optics & Live 10-Blade Iris',
        'aperture',
        'optics',
      )
    })
    .to(demoProxy, {
      closure: 96,
      progress: 56,
      duration: 1.8,
      ease: 'power2.inOut',
      onUpdate: () => {
        filmStore.apertureClosure = Math.round(demoProxy.closure)
      },
    })
    .to(demoProxy, {
      closure: 8,
      progress: 64,
      duration: 1.8,
      ease: 'power2.inOut',
      onUpdate: () => {
        filmStore.apertureClosure = Math.round(demoProxy.closure)
      },
    })

    // Act 4 (12.2s - 16.4s): 光学五棱镜、45° 反光镜与全机械快门释放循环
    .call(() => {
      setAct(
        4,
        '第四幕：五棱镜与纵走钛合金快门 · 触发释放与过片联动',
        'Act 4: Pentaprism & Titanium Shutter · Firing Reflex Mirror & Wind Lever',
        'prismmirror',
        'pentaprism',
      )
    })
    .to(demoProxy, {
      progress: 70,
      duration: 1.35,
      onComplete: () => {
        triggerMechanicalShutterCycle()
      },
    })
    .to(demoProxy, { progress: 78, duration: 2.3 })

    // Act 5 (16.4s - 20.2s): 35mm 胶卷暗盒与齿孔输片系统
    .call(() => {
      setAct(
        5,
        '第五幕：35mm 感光胶卷暗盒、穿孔片基与弹簧压片后背',
        'Act 5: 35mm Film Cassette, Sprocket Transport & Pressure Plate',
        'film',
        'filmback',
      )
    })
    .to(demoProxy, { progress: 88, duration: 3.4 })

    // Act 6 (20.2s - 24.4s): 黑漆露铜典藏涂装暗房巡礼
    .call(() => {
      filmStore.bodyFinish = 'black'
      filmStore.studioTheme = 'darkroom'
      setAct(
        6,
        '第六幕：黑漆露铜典藏质感 · 暗房红蓝光影巡礼',
        'Act 6: Collector Black Brass Finish · Darkroom Rim Lighting',
        null,
        'exploded',
      )
    })
    .to(demoProxy, {
      explode: 78,
      closure: 28,
      progress: 100,
      duration: 2.0,
      ease: 'power2.inOut',
      onUpdate: () => {
        filmStore.explodeProgress = Math.round(demoProxy.explode)
        filmStore.apertureClosure = Math.round(demoProxy.closure)
      },
      onComplete: () => {
        triggerMechanicalShutterCycle()
      },
    })
    .to(demoProxy, { progress: 100, duration: 2.2 })
}

function handlePointerDown(e: PointerEvent) {
  pointerDownPos = { x: e.clientX, y: e.clientY }
}

function handlePointerUp(e: PointerEvent) {
  const dx = e.clientX - pointerDownPos.x
  const dy = e.clientY - pointerDownPos.y
  if (Math.hypot(dx, dy) > 6) return
  if (!camera.value || !renderer) return

  const rect = renderer.domElement.getBoundingClientRect()
  pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
  pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1

  raycaster.setFromCamera(pointerNdc, camera.value)
  const hits = raycaster.intersectObjects(pickableMeshes, false)
  if (hits.length > 0) {
    const hitId = hits[0].object.userData.assemblyId as string | undefined
    if (hitId) {
      const nextId = filmStore.selectedPartId === hitId ? null : hitId
      filmStore.selectPart(nextId)
      return
    }
  }
  if (filmStore.selectedPartId) {
    filmStore.selectPart(null)
  }
}

watch(
  () => filmStore.studioTheme,
  () => applyStudioTheme(),
)

watch(
  () => filmStore.bodyFinish,
  () => applyBodyFinish(),
)

watch(
  () => filmStore.selectedPartId,
  (id, oldId) => {
    applyPartHighlight()
    if (id && id !== oldId && !filmStore.isDemoPlaying) {
      focusOnPart(id)
    }
  },
)

watch(
  () => filmStore.isDemoPlaying,
  (playing) => {
    if (playing) {
      startChoreographedDemo()
    } else {
      stopChoreographedDemo(true)
    }
  },
)

watch(
  () => filmStore.shutterFireCount,
  () => triggerMechanicalShutterCycle(),
)

watch(
  () => filmStore.activePresetId,
  (newId) => {
    if (newId !== 'custom') flyToPreset(newId)
  },
)

onMounted(async () => {
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 0.15
    persp.far = 450
    persp.updateProjectionMatrix()
  }

  if (keyLightRef.value) {
    const cam = keyLightRef.value.shadow.camera
    cam.left = -28
    cam.right = 28
    cam.top = 28
    cam.bottom = -28
    cam.near = 4
    cam.far = 96
    cam.updateProjectionMatrix()
    keyLightRef.value.shadow.mapSize.set(2048, 2048)
    keyLightRef.value.shadow.bias = -0.0004
    keyLightRef.value.shadow.normalBias = 0.04
  }

  try {
    // 创建影棚柔光箱 PMREM 环境反射，使铬金属顶盖、黄铜螺旋与多膜光学玻璃产生高质感高光层次
    if (renderer instanceof THREE.WebGLRenderer && scene.value) {
      const envScene = new THREE.Scene()
      // 创建多灯条高对比影棚柔光箱 PMREM，强化镀铬金属、黄铜螺旋与光学玻璃的高光与边缘清晰度
      const dome = new THREE.Mesh(
        new THREE.SphereGeometry(50, 24, 16),
        new THREE.MeshBasicMaterial({ color: '#334155', side: THREE.BackSide }),
      )
      const softboxTop = new THREE.Mesh(
        new THREE.PlaneGeometry(42, 26),
        new THREE.MeshBasicMaterial({ color: '#fff7ed', side: THREE.DoubleSide }),
      )
      softboxTop.position.set(0, 24, 6)
      softboxTop.rotation.x = Math.PI * 0.5

      const softboxSideL = new THREE.Mesh(
        new THREE.PlaneGeometry(28, 22),
        new THREE.MeshBasicMaterial({ color: '#e0f2fe', side: THREE.DoubleSide }),
      )
      softboxSideL.position.set(-28, 8, 14)
      softboxSideL.rotation.y = Math.PI * 0.36

      const softboxSideR = new THREE.Mesh(
        new THREE.PlaneGeometry(28, 22),
        new THREE.MeshBasicMaterial({ color: '#fef3c7', side: THREE.DoubleSide }),
      )
      softboxSideR.position.set(28, 10, -8)
      softboxSideR.rotation.y = -Math.PI * 0.40

      const softboxBackRim = new THREE.Mesh(
        new THREE.PlaneGeometry(36, 16),
        new THREE.MeshBasicMaterial({ color: '#cbd5e1', side: THREE.DoubleSide }),
      )
      softboxBackRim.position.set(0, 12, -26)

      envScene.add(dome, softboxTop, softboxSideL, softboxSideR, softboxBackRim)
      const pmrem = new THREE.PMREMGenerator(renderer)
      envRenderTarget = pmrem.fromScene(envScene, 0.03)
      scene.value.environment = envRenderTarget.texture
      scene.value.environmentIntensity = 1.4
      pmrem.dispose()
      for (const obj of [dome, softboxTop, softboxSideL, softboxSideR, softboxBackRim]) {
        obj.geometry.dispose()
        ;(obj.material as THREE.Material).dispose()
      }
    }

    if (rootGroup.value && cameraRootGroup.value) {
      buildStudioEnvironment(rootGroup.value)
      buildGuideLines(cameraRootGroup.value)
      await loadFilmCameraKit(cameraRootGroup.value)
      applyStudioTheme()
    }

    const dom = renderer?.domElement
    if (dom) {
      dom.addEventListener('pointerdown', handlePointerDown)
      dom.addEventListener('pointerup', handlePointerUp)
    }
  } catch (err) {
    console.error('[FilmCameraScene] 初始化异常:', err)
  } finally {
    isLoading.value = false
  }
})

onBeforeRender(({ delta }) => {
  const dt = Math.min(delta, 0.05)

  // 爆炸拆解与光圈收缩丝滑阻尼插值
  const targetExplode = filmStore.explodeProgress / 100
  const targetClosure = filmStore.apertureClosure / 100
  const lerpAlpha = 1 - Math.exp(-dt * 9.5)
  smoothExplode += (targetExplode - smoothExplode) * lerpAlpha
  smoothClosure += (targetClosure - smoothClosure) * lerpAlpha

  if (filmStore.autoRotate && cameraRootGroup.value) {
    cameraRootGroup.value.rotation.y += dt * 0.28
  }

  updateAssembliesTransform(smoothExplode, smoothClosure)

  // 投射 14 个机械总成的屏幕 2D 标注坐标，并执行安全区裁剪与防重叠排斥算法
  if (filmStore.showLabels && smoothExplode >= 0.24 && camera.value && cameraRootGroup.value) {
    const w = sizes.width.value
    const h = sizes.height.value
    const maxRight = w >= 640 && appStore.hudVisible ? w - 462 : w - 96
    const minLeft = w >= 640 ? 96 : 28
    const minTop = 98
    const maxBottom = h - 36
    const hasDetailCard = Boolean(filmStore.selectedPartId) && appStore.hudVisible && w >= 640

    const projected: FilmProjectedLabel[] = []
    for (const rt of assemblyMap.values()) {
      const [dx, dy, dz] = rt.spec.explodeOffset
      const [fx, fy, fz] = rt.spec.focusOffset
      const [nx, ny, nz] = rt.spec.labelNudge
      tmpWorld.set(
        rt.anchorLocal.x + dx * smoothExplode + fx * 0.35 + nx * smoothExplode,
        rt.anchorLocal.y + dy * smoothExplode + fy * 0.35 + ny * smoothExplode,
        rt.anchorLocal.z + dz * smoothExplode + fz * 0.35 + nz * smoothExplode,
      )
      cameraRootGroup.value.localToWorld(tmpWorld)
      tmpWorld.project(camera.value)
      const inFrustum = tmpWorld.z < 1 && tmpWorld.z > -1
      const rawX = (tmpWorld.x * 0.5 + 0.5) * w
      const rawY = (-tmpWorld.y * 0.5 + 0.5) * h
      const hitsBottomLeftCard = hasDetailCard && rawX < 410 && rawY > h - 250
      // 近景聚焦时丢弃越出安全视口边界或与左下详情卡重合的背景标注
      const insideSafeZone =
        inFrustum &&
        !hitsBottomLeftCard &&
        rawX >= minLeft - 36 &&
        rawX <= maxRight + 36 &&
        rawY >= minTop - 20 &&
        rawY <= maxBottom + 20
      const sx = Math.min(maxRight, Math.max(minLeft, rawX))
      const sy = Math.min(maxBottom, Math.max(minTop, rawY))
      projected.push({
        id: rt.spec.id,
        step: rt.spec.step,
        zhName: rt.spec.zh.name,
        enName: rt.spec.en.name,
        x: sx,
        y: sy,
        visible: insideSafeZone,
      })
    }

    // 轻量 2D 碰撞排斥，防止相邻零件气泡重叠
    const boxW = w >= 640 ? 152 : 34
    const boxH = 27
    for (let iter = 0; iter < 5; iter++) {
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i]
        if (!a.visible) continue
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j]
          if (!b.visible) continue
          const ox = boxW - Math.abs(a.x - b.x)
          const oy = boxH - Math.abs(a.y - b.y)
          if (ox > 0 && oy > 0) {
            if (oy <= ox) {
              const dir = a.y <= b.y ? -1 : 1
              a.y += dir * oy * 0.55
              b.y -= dir * oy * 0.55
            } else {
              const dir = a.x <= b.x ? -1 : 1
              a.x += dir * ox * 0.35
              b.x -= dir * ox * 0.35
            }
            a.x = Math.min(maxRight, Math.max(minLeft, a.x))
            b.x = Math.min(maxRight, Math.max(minLeft, b.x))
            a.y = Math.min(maxBottom, Math.max(minTop, a.y))
            b.y = Math.min(maxBottom, Math.max(minTop, b.y))
          }
        }
      }
    }

    emit('labelsUpdate', projected)
  } else {
    emit('labelsUpdate', [])
  }
})

onUnmounted(() => {
  stopChoreographedDemo(false)
  shutterTimeline?.kill()
  const dom = renderer?.domElement
  if (dom) {
    dom.removeEventListener('pointerdown', handlePointerDown)
    dom.removeEventListener('pointerup', handlePointerUp)
  }
  assemblyMap.clear()
  opticalGlassNodes.length = 0
  irisBlades.length = 0
  silverChromeMaterials.length = 0
  pickableMeshes.length = 0
  originalEmissives.clear()
  envRenderTarget?.dispose()
  envRenderTarget = null
  studioBackdropMat = null
  guideLineMat = null
  pedestalRingMat = null
  guideLineSegments = null
  guideLinePositions = null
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

function handleDistanceChange(dist: number) {
  filmStore.cameraDistance = Math.round(dist)
}

function handleUserTakeover() {
  if (filmStore.isDemoPlaying) {
    filmStore.stopDemo()
  }
  filmStore.markCustomCamera()
}

defineExpose({
  isLoading,
  flyToPreset,
  focusOnPart,
  setCameraDistance,
  rotateCamera,
  zoomCamera,
})
</script>

<template>
  <TresPerspectiveCamera :position="[48, 22, 52]" :fov="38" :near="0.15" :far="450" />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="[48, 22, 52]"
    :initial-target="[5.5, 2.5, 4.5]"
    :min-distance="12"
    :max-distance="120"
    :min-polar-angle="0.12"
    :max-polar-angle="Math.PI * 0.49"
    :enable-pan="true"
    @user-takeover="handleUserTakeover"
    @distance-change="handleDistanceChange"
  />

  <TresAmbientLight :intensity="0.45" color="#e2e8f0" />
  <TresDirectionalLight
    ref="keyLightRef"
    :position="[22, 32, 26]"
    :intensity="2.8"
    color="#ffedd5"
    :cast-shadow="true"
  />
  <TresDirectionalLight
    ref="fillLightRef"
    :position="[-26, 14, 18]"
    :intensity="1.05"
    color="#93c5fd"
  />
  <TresDirectionalLight
    ref="rimLightRef"
    :position="[-12, 18, -28]"
    :intensity="1.9"
    color="#fbbf24"
  />

  <TresGroup ref="rootGroup">
    <TresGroup ref="cameraRootGroup" />
  </TresGroup>
</template>
