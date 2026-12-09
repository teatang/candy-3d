<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import { useHuajiangStore } from '@/stores/huajiang'
import { HUAJIANG_CAMERA_PRESETS } from '@/data/huajiangPresets'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 贵州花江峡谷大桥实时 3D 场景组件（1 unit = 1m）
 * - 主跨 1420 米钢桁梁悬索桥，桥面距北盘江水面垂直高差 625 米（y = 625，江面 y = 0）
 * - 主塔高 262 米（塔基位于两侧喀斯特悬崖平台 y = 530，索鞍顶部 y = 788）
 * - 还原 207 米外挂全透明玻璃观光电梯、山字塔顶「云渡咖啡厅」平台、上下风翼稳定板、下层观光步道与山体隧道锚
 * - 配备固定视锥 2048×2048 阴影防闪烁设置、峡谷流动云海与远景清晰度强化
 */
const huajiangStore = useHuajiangStore()
const { scene, renderer, camera } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const sunLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const hemiLightRef = shallowRef<THREE.HemisphereLight | null>(null)
const isLoading = ref(true)

interface HighwayVehicle {
  group: THREE.Group
  x: number
  laneZ: number
  dir: 1 | -1
  speed: number
  headMat: THREE.MeshBasicMaterial
  tailMat: THREE.MeshBasicMaterial
}

const vehicles: HighwayVehicle[] = []
const cloudLayers: THREE.ShaderMaterial[] = []
let skyShaderMat: THREE.ShaderMaterial | null = null
let riverShaderMat: THREE.ShaderMaterial | null = null
let sceneFog: THREE.FogExp2 | null = null

// 灯光与观光材质引用池，便于随昼夜与夜景灯光开关实时刷新
let glassLiftCabin: THREE.Group | null = null
let cafeGlowMat: THREE.MeshStandardMaterial | null = null
let deckLampMat: THREE.MeshBasicMaterial | null = null
let towerFloodMat: THREE.MeshStandardMaterial | null = null
let beaconMat: THREE.MeshBasicMaterial | null = null
let tunnelPortalMat: THREE.MeshBasicMaterial | null = null
let waterfallGroup: THREE.Group | null = null
const waterfallMats: THREE.ShaderMaterial[] = []
let waterfallSplashMat: THREE.ShaderMaterial | null = null

const MAIN_HALF_SPAN = 710
const APPROACH_END_X = 1155
const TOWER_BASE_Y = 530
const DECK_BASE_Y = 625
const SADDLE_Y = 788

/**
 * 北盘江河道中心线（沿 Z 轴蜿蜒贯穿花江大峡谷）
 */
function getRiverCenterX(z: number): number {
  return Math.sin(z * 0.00105) * 185 + Math.sin(z * 0.0024) * 55
}

/**
 * 桥梁纵向微拱曲线（跨中微拱 +4.5m，端跨平顺衔接山体隧道）
 */
function getDeckY(x: number): number {
  const ax = Math.abs(x)
  if (ax <= MAIN_HALF_SPAN) {
    const t = x / MAIN_HALF_SPAN
    return DECK_BASE_Y + 4.5 * Math.cos(t * Math.PI * 0.5)
  }
  return DECK_BASE_Y
}

/**
 * 主跨与边跨悬索主缆高程曲线（抛物线精准衔接 788m 索鞍与 632m 山体隧道锚碇）
 */
function getCableY(x: number): number {
  const ax = Math.abs(x)
  if (ax <= MAIN_HALF_SPAN) {
    const norm = ax / MAIN_HALF_SPAN
    const midY = 641.5
    return midY + (SADDLE_Y - midY) * norm * norm
  }
  const sideSpan = Math.max(1, APPROACH_END_X - MAIN_HALF_SPAN)
  const u = Math.min(1, (ax - MAIN_HALF_SPAN) / sideSpan)
  const anchorY = 631.5
  return SADDLE_Y - (SADDLE_Y - anchorY) * (0.72 * u + 0.28 * u * u)
}

/**
 * 确定性伪随机分形噪声，用于生成险峻层状喀斯特峰林与峡谷崖壁
 */
function hash2D(ix: number, iz: number): number {
  const n = Math.sin(ix * 127.1 + iz * 311.7) * 43758.5453123
  return n - Math.floor(n)
}

function valueNoise2D(x: number, z: number): number {
  const ix = Math.floor(x)
  const iz = Math.floor(z)
  const fx = x - ix
  const fz = z - iz
  const ux = fx * fx * (3 - 2 * fx)
  const uz = fz * fz * (3 - 2 * fz)
  const a = hash2D(ix, iz)
  const b = hash2D(ix + 1, iz)
  const c = hash2D(ix, iz + 1)
  const d = hash2D(ix + 1, iz + 1)
  return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz
}

function fbm2D(x: number, z: number): number {
  let sum = 0
  let amp = 0.5
  let freq = 1
  for (let i = 0; i < 4; i++) {
    sum += amp * valueNoise2D(x * freq, z * freq)
    freq *= 2.08
    amp *= 0.48
  }
  return sum
}

/**
 * 计算花江大峡谷“地球裂缝”任意坐标 (x, z) 的高精度喀斯特地形海拔（米）
 */
function getCanyonHeight(x: number, z: number): number {
  const riverX = getRiverCenterX(z)
  const distFromRiver = Math.abs(x - riverX)
  const fbm = fbm2D(x * 0.0014 + 3.1, z * 0.0014 - 1.7)
  const detail = fbm2D(x * 0.0052, z * 0.0052)

  // V 型陡峭深谷剖面：河道宽度 ~190m，河床深潜 y=-22，确保水体边缘整齐嵌入陡岸不露锯齿
  let h = -22
  if (distFromRiver < 82) {
    h = -22 + (distFromRiver / 82) * 4
  } else if (distFromRiver < 138) {
    const bankT = (distFromRiver - 82) / (138 - 82)
    h = -18 + THREE.MathUtils.smoothstep(bankT, 0, 1) * 48
  } else if (distFromRiver < 720) {
    const t = (distFromRiver - 138) / (720 - 138)
    // 使用陡坡并在中段加入喀斯特灰岩阶梯台地
    const steep = Math.pow(t, 0.74)
    const ledge = Math.sin(t * Math.PI * 5.0) * 11.0 * (1 - t * 0.4)
    h = 30 + steep * 506 + ledge + (fbm - 0.5) * 90 * Math.sin(t * Math.PI)
  } else {
    // 峡谷顶部高台及远处贵州喀斯特锥状峰林
    const outer = (distFromRiver - 720) / 1400
    const ridgeNoise = Math.pow(Math.max(0, 1 - Math.abs(fbm * 2 - 1)), 1.6)
    h = 532 + Math.min(480, outer * 310) + ridgeNoise * 260 + (detail - 0.5) * 45
  }

  // 严格平整主塔崖壁承台区域（x = ±710, z = 0），确保塔基严丝合缝坐落岩盘
  for (const tx of [-MAIN_HALF_SPAN, MAIN_HALF_SPAN]) {
    const dTower = Math.hypot(x - tx, z)
    if (dTower < 105) {
      const blend = 1 - THREE.MathUtils.smoothstep(dTower, 38, 105)
      h = THREE.MathUtils.lerp(h, TOWER_BASE_Y + 0.6, blend)
    }
  }

  // 隧道洞口与引桥空域修型：从塔基 (±700) 起平顺拓宽桥侧谷口 (|z|<360)，消除孤立山锥遮挡边跨，山壁自 ±1156 拔地而起包覆隧道锚后部
  if (Math.abs(x) > 680 && Math.abs(x) < 1750) {
    const az = Math.abs(z)
    if (az < 360) {
      const zBlend = 1 - THREE.MathUtils.smoothstep(az, 150, 360)
      const xIn = THREE.MathUtils.smoothstep(Math.abs(x), 680, 750)
      const openBlend = zBlend * xIn
      if (Math.abs(x) < 1154) {
        const valleyCap = TOWER_BASE_Y + 25
        h = THREE.MathUtils.lerp(h, Math.min(h, valleyCap), openBlend)
      } else {
        const portalWall = DECK_BASE_Y + 115 + (Math.abs(x) - 1154) * 0.3
        h = Math.max(h, THREE.MathUtils.lerp(h, portalWall, zBlend))
      }
    }
  }

  return h
}

function createSkyDome(): THREE.Mesh {
  const geo = new THREE.SphereGeometry(8500, 48, 32)
  skyShaderMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uZenithColor: { value: new THREE.Color('#1d4ed8') },
      uHorizonColor: { value: new THREE.Color('#fde68a') },
      uSunDir: { value: new THREE.Vector3(0.5, 0.35, -0.45).normalize() },
      uSunColor: { value: new THREE.Color('#fff1c2') },
      uStarIntensity: { value: 0 },
    },
    vertexShader: `
      varying vec3 vWorldDir;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldDir = normalize(position);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 uZenithColor;
      uniform vec3 uHorizonColor;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform float uStarIntensity;
      varying vec3 vWorldDir;

      float hash(vec3 p) {
        p = fract(p * 0.3183099 + 0.1);
        p *= 17.0;
        return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
      }

      void main() {
        vec3 dir = normalize(vWorldDir);
        float h = clamp(dir.y * 0.9 + 0.08, 0.0, 1.0);
        vec3 sky = mix(uHorizonColor, uZenithColor, pow(h, 0.56));

        float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
        sky += uSunColor * pow(sunDot, 12.0) * 0.48;
        sky += uSunColor * smoothstep(0.996, 0.9996, sunDot) * 1.45;

        if (uStarIntensity > 0.01 && dir.y > 0.04) {
          vec3 p = dir * 360.0;
          vec3 grid = floor(p);
          vec3 f = fract(p) - 0.5;
          float s = hash(grid);
          float d = length(f);
          float star = step(0.995, s) * smoothstep(0.28, 0.02, d) * smoothstep(0.04, 0.35, dir.y);
          sky += vec3(0.9, 0.95, 1.0) * star * uStarIntensity * 1.45;
        }
        gl_FragColor = vec4(sky, 1.0);
      }
    `,
  })
  const mesh = new THREE.Mesh(geo, skyShaderMat)
  mesh.frustumCulled = false
  return mesh
}

function createKarstCanyonMesh(): THREE.Mesh {
  const segX = 280
  const segZ = 180
  const width = 8800
  const depth = 8200
  const geo = new THREE.PlaneGeometry(width, depth, segX, segZ)
  geo.rotateX(-Math.PI / 2)

  const pos = geo.attributes.position as THREE.BufferAttribute
  const colors = new Float32Array(pos.count * 3)
  const cDeepMoss = new THREE.Color('#274734')
  const cForest = new THREE.Color('#385a3a')
  const cLimestone = new THREE.Color('#6b7268')
  const cStrat = new THREE.Color('#8a8370')
  const cRiverbank = new THREE.Color('#3a483c')
  const tmp = new THREE.Color()

  for (let i = 0; i < pos.count; i++) {
    // 非线性加密谷底及河岸顶点，消除河岸三角形穿透水面的锯齿
    const rawX = pos.getX(i)
    const nx = rawX / (width * 0.5)
    const x = Math.sign(nx) * Math.pow(Math.abs(nx), 1.48) * (width * 0.5)
    const z = pos.getZ(i)
    const y = getCanyonHeight(x, z)
    pos.setX(i, x)
    pos.setY(i, y)

    const riverDist = Math.abs(x - getRiverCenterX(z))
    const strata = Math.sin(y * 0.14 + fbm2D(x * 0.008, z * 0.008) * 3.0) * 0.5 + 0.5
    const vegNoise = fbm2D(x * 0.004 + 12.0, z * 0.004 - 5.0)

    if (y < 18) {
      tmp.copy(cRiverbank)
    } else if (riverDist < 620 && y < 485) {
      // 陡峭喀斯特灰岩绝壁与绿苔交错带
      tmp.copy(cLimestone).lerp(cStrat, strata * 0.55)
      tmp.lerp(cDeepMoss, THREE.MathUtils.clamp(vegNoise * 0.85, 0.15, 0.72))
    } else {
      // 高台喀斯特峰丛常绿植被
      tmp.copy(cDeepMoss).lerp(cForest, vegNoise)
      if (strata > 0.78) tmp.lerp(cLimestone, 0.35)
    }

    colors[i * 3] = tmp.r
    colors[i * 3 + 1] = tmp.g
    colors[i * 3 + 2] = tmp.b
  }

  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.computeVertexNormals()

  const mat = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.92,
    metalness: 0.03,
  })
  const mesh = new THREE.Mesh(geo, mat)
  mesh.receiveShadow = true
  // 关闭地形自身投射阴影以消除陡峭三角面自阴影锯齿条纹，同时保留大桥与拉索投向峡谷的高清阴影
  mesh.castShadow = false
  return mesh
}

function createBeipanjiangRiver(): THREE.Mesh {
  // 随北盘江中心线弯曲的 256m 窄带水体网格，边缘整齐嵌于陡岸岩壁内，避免宽平面穿模
  const geo = new THREE.PlaneGeometry(256, 8200, 16, 220)
  geo.rotateX(-Math.PI / 2)
  const pos = geo.attributes.position as THREE.BufferAttribute
  for (let i = 0; i < pos.count; i++) {
    const localX = pos.getX(i)
    const z = pos.getZ(i)
    pos.setX(i, localX + getRiverCenterX(z))
  }
  geo.computeBoundingSphere()

  riverShaderMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.5, 0.4, -0.4).normalize() },
      uWaterDeep: { value: new THREE.Color('#073633') },
      uWaterJade: { value: new THREE.Color('#136f63') },
      uSkyColor: { value: new THREE.Color('#93c5fd') },
      uNightFactor: { value: 0 },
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
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uWaterDeep;
      uniform vec3 uWaterJade;
      uniform vec3 uSkyColor;
      uniform float uNightFactor;
      varying vec3 vWorldPos;

      void main() {
        vec2 uv = vWorldPos.xz * 0.018;
        float w1 = sin(uv.x * 1.7 + uv.y * 2.9 - uTime * 1.1) * 0.5
                 + sin(uv.x * 4.3 - uv.y * 1.9 - uTime * 0.8) * 0.3
                 + cos(uv.x * 7.1 + uv.y * 5.2 + uTime * 1.3) * 0.2;
        float w2 = cos(uv.x * 2.9 - uv.y * 3.1 - uTime * 0.9) * 0.5
                 + sin(uv.x * 5.7 + uv.y * 4.1 - uTime * 1.2) * 0.3;
        vec3 n = normalize(vec3(w1 * 0.032, 1.0, w2 * 0.032));

        vec3 viewDir = normalize(cameraPosition - vWorldPos);
        float fresnel = pow(1.0 - clamp(dot(viewDir, n), 0.0, 1.0), 3.8);

        vec3 base = mix(uWaterDeep, uWaterJade, 0.48 + 0.1 * w1);
        vec3 halfVec = normalize(normalize(uSunDir) + viewDir);
        float spec = pow(max(dot(n, halfVec), 0.0), 140.0) * (1.0 - uNightFactor * 0.78) * 0.45;

        // 桥梁下方水面受高空灯光与天空微弱倒影
        float bridgeReflect = smoothstep(260.0, 20.0, abs(vWorldPos.z)) * uNightFactor * 0.35;
        vec3 color = mix(base, uSkyColor * 0.52, clamp(fresnel * 0.62, 0.0, 0.72));
        color += vec3(1.0, 0.94, 0.82) * spec;
        color += vec3(0.95, 0.74, 0.36) * bridgeReflect;

        gl_FragColor = vec4(color, 1.0);
      }
    `,
  })

  const river = new THREE.Mesh(geo, riverShaderMat)
  river.position.y = 0
  return river
}

/**
 * 创建多层峡谷流动云海（位于 y=210~465 之间，严禁与地形硬切产生闪烁）
 */
function createCanyonCloudLayers(parent: THREE.Group) {
  const altitudes = [225, 305, 385, 462]
  // 采样云层下方的真实喀斯特地形高程，令云层在触碰山坡前提前 110m 柔化消融，彻底消除梯田式切边条纹
  const baseGeo = new THREE.PlaneGeometry(3600, 5400, 120, 140)
  baseGeo.rotateX(-Math.PI / 2)
  const posAttr = baseGeo.attributes.position as THREE.BufferAttribute
  const terrainHeights = new Float32Array(posAttr.count)
  for (let i = 0; i < posAttr.count; i++) {
    terrainHeights[i] = getCanyonHeight(posAttr.getX(i), posAttr.getZ(i))
  }
  baseGeo.setAttribute('aTerrainY', new THREE.BufferAttribute(terrainHeights, 1))

  altitudes.forEach((alt, idx) => {
    const mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      uniforms: {
        uTime: { value: 0 },
        uSeed: { value: idx * 7.3 + 1.4 },
        uAltitude: { value: alt },
        uDensity: { value: 0.34 },
        uCloudColor: { value: new THREE.Color('#f8fafc') },
        uShadowTint: { value: new THREE.Color('#94a3b8') },
      },
      vertexShader: `
        attribute float aTerrainY;
        varying vec2 vUv;
        varying vec3 vWorldPos;
        varying float vTerrainY;
        void main() {
          vUv = uv;
          vTerrainY = aTerrainY;
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uSeed;
        uniform float uAltitude;
        uniform float uDensity;
        uniform vec3 uCloudColor;
        uniform vec3 uShadowTint;
        varying vec2 vUv;
        varying vec3 vWorldPos;
        varying float vTerrainY;

        float hash(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
        }
        float noise(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          vec2 u = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
            mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
            u.y
          );
        }
        float fbm(vec2 p) {
          float s = 0.0;
          float a = 0.5;
          for (int i = 0; i < 4; i++) {
            s += a * noise(p);
            p *= 2.05;
            a *= 0.5;
          }
          return s;
        }

        void main() {
          if (uDensity <= 0.01) discard;
          vec2 drift = vec2(uTime * 0.01 + uSeed * 0.3, uTime * 0.02);
          vec2 p = vWorldPos.xz * 0.0018 + drift;
          vec2 warp = vec2(fbm(p * 0.7 + vec2(3.1, 7.2)), fbm(p * 0.7 - vec2(5.4, 1.8)));
          float n = fbm(p + warp * 0.95);
          float edgeNoise = fbm(vWorldPos.xz * 0.0008 + vec2(uSeed * 2.1)) - 0.5;

          // 按云面高程与崖壁地形的净空高度柔化边缘，避免云层硬切山坡留下直线接缝
          float wallClearance = (uAltitude - vTerrainY) + edgeNoise * 48.0;
          float wallFeather = smoothstep(8.0, 128.0, wallClearance);

          float riverX = sin(vWorldPos.z * 0.00105) * 185.0 + sin(vWorldPos.z * 0.0024) * 55.0;
          // 贴合弯曲峡谷河道的有机椭圆消融边界，彻底消除平面矩形直边
          float rx = (vWorldPos.x - riverX) / (1050.0 + edgeNoise * 320.0);
          float rz = vWorldPos.z / (1950.0 + edgeNoise * 460.0);
          float radial = length(vec2(rx, rz));
          float softMask = (1.0 - smoothstep(0.28, 0.9, radial)) * wallFeather;

          float thresh = mix(0.45, 0.18, clamp(uDensity, 0.0, 1.0));
          float alpha = smoothstep(thresh, 0.76, n) * softMask * clamp(uDensity * 0.82, 0.0, 0.86);
          if (alpha < 0.008) discard;

          vec3 col = mix(uShadowTint, uCloudColor, smoothstep(0.28, 0.85, n));
          gl_FragColor = vec4(col, alpha);
        }
      `,
    })

    const mesh = new THREE.Mesh(baseGeo, mat)
    mesh.position.set(0, alt, 0)
    mesh.renderOrder = 2 + idx
    parent.add(mesh)
    cloudLayers.push(mat)
  })
}

/**
 * 构建花江峡谷大桥悬索主缆、索夹与双排竖直吊索（强化远景线径对比度）
 */
function buildSuspensionCables(parent: THREE.Group) {
  const cableMat = new THREE.MeshStandardMaterial({
    color: '#e2e8f0',
    metalness: 0.42,
    roughness: 0.34,
  })
  const suspenderMat = new THREE.MeshStandardMaterial({
    color: '#f1f5f9',
    metalness: 0.48,
    roughness: 0.32,
  })
  const clampMat = new THREE.MeshStandardMaterial({
    color: '#f59e0b',
    metalness: 0.35,
    roughness: 0.45,
  })

  for (const zOff of [-13.5, 13.5]) {
    // 主跨 + 两侧边跨连续平滑主缆（严格对齐 ±13.5m 索鞍与隧道锚碇块 ±1162m）
    const pts: THREE.Vector3[] = []
    for (let x = -APPROACH_END_X - 8; x <= APPROACH_END_X + 8; x += 22) {
      pts.push(new THREE.Vector3(x, getCableY(x), zOff))
    }
    pts[0] = new THREE.Vector3(-APPROACH_END_X - 12, getCableY(-APPROACH_END_X), zOff)
    pts[pts.length - 1] = new THREE.Vector3(APPROACH_END_X + 12, getCableY(APPROACH_END_X), zOff)
    const curve = new THREE.CatmullRomCurve3(pts)
    const cableGeo = new THREE.TubeGeometry(curve, 140, 1.68, 12, false)
    const cableMesh = new THREE.Mesh(cableGeo, cableMat)
    cableMesh.castShadow = true
    parent.add(cableMesh)
  }

  // 使用 InstancedMesh 批量绘制主跨全部双拼吊索与橙金索夹，确保远景清晰且零闪烁
  const suspPositions: number[] = []
  for (let x = -MAIN_HALF_SPAN + 30; x <= MAIN_HALF_SPAN - 30; x += 20) {
    suspPositions.push(x)
  }
  const count = suspPositions.length * 2
  const suspGeo = new THREE.CylinderGeometry(0.34, 0.34, 1, 8)
  const clampGeo = new THREE.CylinderGeometry(2.15, 2.15, 2.2, 10)
  clampGeo.rotateZ(Math.PI / 2)

  const suspInst = new THREE.InstancedMesh(suspGeo, suspenderMat, count)
  const clampInst = new THREE.InstancedMesh(clampGeo, clampMat, count)
  suspInst.castShadow = false
  const dummy = new THREE.Object3D()
  let idx = 0

  for (const x of suspPositions) {
    const topY = getCableY(x)
    const botY = getDeckY(x) + 1.2
    const len = Math.max(2, topY - botY)
    for (const zOff of [-13.5, 13.5]) {
      dummy.position.set(x, botY + len * 0.5, zOff)
      dummy.scale.set(1, len, 1)
      dummy.rotation.set(0, 0, 0)
      dummy.updateMatrix()
      suspInst.setMatrixAt(idx, dummy.matrix)

      dummy.position.set(x, topY, zOff)
      dummy.scale.set(1, 1, 1)
      dummy.updateMatrix()
      clampInst.setMatrixAt(idx, dummy.matrix)
      idx++
    }
  }
  suspInst.instanceMatrix.needsUpdate = true
  clampInst.instanceMatrix.needsUpdate = true
  parent.add(suspInst)
  parent.add(clampInst)
}

/**
 * 在桥面两侧安装高密度道路灯杆，提升夜景观赏体验与远景桥体轮廓可读性
 */
function buildBridgeLightingAndLift(parent: THREE.Group) {
  deckLampMat = new THREE.MeshBasicMaterial({ color: '#fde68a' })
  beaconMat = new THREE.MeshBasicMaterial({ color: '#ff3b30' })

  const poleMat = new THREE.MeshStandardMaterial({
    color: '#cbd5e1',
    metalness: 0.5,
    roughness: 0.4,
  })
  const poleXs: number[] = []
  for (let x = -1120; x <= 1120; x += 48) {
    poleXs.push(x)
  }

  const poleGeo = new THREE.CylinderGeometry(0.24, 0.3, 9.5, 6)
  const bulbGeo = new THREE.SphereGeometry(1.15, 8, 8)
  const poleInst = new THREE.InstancedMesh(poleGeo, poleMat, poleXs.length * 2)
  const bulbInst = new THREE.InstancedMesh(bulbGeo, deckLampMat, poleXs.length * 2)
  const dummy = new THREE.Object3D()

  let i = 0
  for (const x of poleXs) {
    const yBase = getDeckY(x) + 0.5
    for (const zOff of [-12.2, 12.2]) {
      dummy.position.set(x, yBase + 4.75, zOff)
      dummy.scale.set(1, 1, 1)
      dummy.updateMatrix()
      poleInst.setMatrixAt(i, dummy.matrix)

      dummy.position.set(x, yBase + 9.6, zOff)
      dummy.updateMatrix()
      bulbInst.setMatrixAt(i, dummy.matrix)
      i++
    }
  }
  poleInst.instanceMatrix.needsUpdate = true
  bulbInst.instanceMatrix.needsUpdate = true
  parent.add(poleInst)
  parent.add(bulbInst)

  // 塔顶航空警示红灯
  for (const tx of [-MAIN_HALF_SPAN, MAIN_HALF_SPAN]) {
    for (const tz of [-13.5, 13.5]) {
      const beacon = new THREE.Mesh(new THREE.SphereGeometry(2.1, 10, 10), beaconMat)
      beacon.position.set(tx, TOWER_BASE_Y + 263, tz)
      parent.add(beacon)
    }
  }

  // 东塔 207 米外挂全透明玻璃观光电梯动画轿厢
  glassLiftCabin = new THREE.Group()
  const cabinFrame = new THREE.Mesh(
    new THREE.BoxGeometry(5.2, 6.2, 5.2),
    new THREE.MeshStandardMaterial({
      color: '#e0f2fe',
      metalness: 0.7,
      roughness: 0.15,
      transparent: true,
      opacity: 0.75,
      emissive: new THREE.Color('#38bdf8'),
      emissiveIntensity: 0.7,
    }),
  )
  glassLiftCabin.add(cabinFrame)
  glassLiftCabin.position.set(MAIN_HALF_SPAN, TOWER_BASE_Y + 98, 22.8)
  parent.add(glassLiftCabin)
}

/**
 * 构建主跨下方 300m 跨度世界最高人造水幕瀑布与江面水花喷雾（支持昼夜光影水幕与一键开关）
 */
function buildWaterCurtainWaterfall(parent: THREE.Group) {
  waterfallGroup = new THREE.Group()

  // 1. 桥底中央 300m 输水喷淋总管与高空喷头阵列
  const pipeMat = new THREE.MeshStandardMaterial({
    color: '#cbd5e1',
    metalness: 0.55,
    roughness: 0.35,
  })
  const pipeGeo = new THREE.CylinderGeometry(0.42, 0.42, 304, 10)
  pipeGeo.rotateZ(Math.PI / 2)

  const nozzleGeo = new THREE.CylinderGeometry(0.24, 0.16, 1.3, 6)
  const nozzleCountPerSide = 61
  const nozzleInst = new THREE.InstancedMesh(nozzleGeo, pipeMat, nozzleCountPerSide * 2)
  const dummy = new THREE.Object3D()
  let nIdx = 0

  for (const zSide of [-14.8, 14.8]) {
    const pipe = new THREE.Mesh(pipeGeo, pipeMat)
    pipe.position.set(0, 618.2, zSide)
    waterfallGroup.add(pipe)

    for (let k = 0; k < nozzleCountPerSide; k++) {
      const nx = -150 + k * 5
      dummy.position.set(nx, 617.3, zSide)
      dummy.updateMatrix()
      nozzleInst.setMatrixAt(nIdx++, dummy.matrix)
    }
  }
  nozzleInst.instanceMatrix.needsUpdate = true
  waterfallGroup.add(nozzleInst)

  // 2. 双侧高空倾泻水幕着色器片层（x=-150..+150，高 617m 直落北盘江面）
  for (const side of [-1, 1] as const) {
    const curtainGeo = new THREE.PlaneGeometry(300, 617, 56, 56)
    const mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      uniforms: {
        uTime: { value: 0 },
        uSide: { value: side },
        uDayFactor: { value: 0.8 },
        uLightShow: { value: 1.0 },
      },
      vertexShader: `
        uniform float uTime;
        uniform float uSide;
        varying vec2 vUv;
        varying float vFallT;
        void main() {
          vUv = uv;
          float fallT = clamp(1.0 - uv.y, 0.0, 1.0);
          vFallT = fallT;
          vec3 pos = position;
          // 随高度收束汇聚进峡谷狭窄河槽（±150m 顶宽 -> ±74m 落水区），避免水幕边角切入两岸斜坡
          pos.x *= mix(1.0, 0.50, pow(fallT, 1.15));
          // 高空水帘抛物外飘与峡谷气流微摆
          pos.z += uSide * (fallT * 8.0 + pow(fallT, 1.85) * 11.0);
          pos.z += sin(position.x * 0.05 + fallT * 7.5 - uTime * 2.2) * fallT * 3.8;
          vec4 wp = modelMatrix * vec4(pos, 1.0);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uDayFactor;
        uniform float uLightShow;
        varying vec2 vUv;
        varying float vFallT;

        float hash(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
        }
        float noise(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          vec2 u = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
            mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
            u.y
          );
        }
        float fbm(vec2 p) {
          float s = 0.0;
          float a = 0.5;
          for (int i = 0; i < 3; i++) {
            s += a * noise(p);
            p *= 2.08;
            a *= 0.5;
          }
          return s;
        }

        void main() {
          // 喷嘴处呈现分束射流，下落过程中逐步雾化融合为白练水幕
          float jetColumns = cos(vUv.x * 190.0) * 0.5 + 0.5;
          float streamMerge = mix(0.35 + 0.65 * jetColumns, 1.0, smoothstep(0.01, 0.16, vFallT));

          float flowCoarse = fbm(vec2(vUv.x * 24.0, vUv.y * 7.5 + uTime * 1.45));
          float flowFine = fbm(vec2(vUv.x * 62.0 + 4.3, vUv.y * 18.0 + uTime * 2.6));
          float filaments = clamp(flowCoarse * 0.62 + flowFine * 0.48, 0.0, 1.0);

          float edgeX = smoothstep(0.0, 0.11, vUv.x) * smoothstep(1.0, 0.89, vUv.x);
          float topFade = smoothstep(0.0, 0.018, vFallT);
          float bottomMist = 1.0 - smoothstep(0.62, 1.0, vFallT) * 0.55;

          float alpha = filaments * streamMerge * edgeX * topFade * bottomMist * 0.78;
          if (alpha < 0.02) discard;

          // 白昼高对比冰川白水雾 + 阳光微弱虹彩，夜间开启绚丽激光水幕色彩投影
          vec3 dayWater = mix(vec3(0.76, 0.92, 0.99), vec3(0.98, 0.99, 1.0), flowFine);
          vec3 rainbowTint = vec3(
            0.5 + 0.5 * sin(vUv.x * 9.0 + vFallT * 4.0 - uTime * 0.7),
            0.5 + 0.5 * sin(vUv.x * 9.0 + vFallT * 4.0 - uTime * 0.7 + 2.09),
            0.5 + 0.5 * sin(vUv.x * 9.0 + vFallT * 4.0 - uTime * 0.7 + 4.18)
          );
          vec3 nightWater = mix(vec3(0.18, 0.58, 0.85), rainbowTint * 1.25, uLightShow * 0.82);

          vec3 col = mix(nightWater, dayWater + rainbowTint * 0.08, uDayFactor);
          gl_FragColor = vec4(col, alpha);
        }
      `,
    })

    const sheet = new THREE.Mesh(curtainGeo, mat)
    sheet.position.set(0, 309.5, side * 14.9)
    sheet.renderOrder = 6
    waterfallGroup.add(sheet)
    waterfallMats.push(mat)
  }

  // 3. 江面激浪白沫与谷底氤氲水雾团（尺寸贴合 ±74m 河槽宽度并留余量柔化，elevated above y=0 + polygonOffset 防闪烁）
  const splashGeo = new THREE.PlaneGeometry(195, 82, 16, 16)
  splashGeo.rotateX(-Math.PI / 2)
  waterfallSplashMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -3,
    uniforms: {
      uTime: { value: 0 },
      uDayFactor: { value: 0.8 },
      uLightShow: { value: 1.0 },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uDayFactor;
      uniform float uLightShow;
      varying vec2 vUv;

      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
      }
      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
          u.y
        );
      }

      void main() {
        vec2 centered = (vUv - 0.5) * 2.0;
        float dist = length(vec2(centered.x * 0.9, centered.y * 1.15));
        float n = noise(vUv * vec2(14.0, 6.0) + vec2(0.0, uTime * 0.9)) * 0.65
                + noise(vUv * vec2(28.0, 12.0) - vec2(uTime * 0.6, 0.0)) * 0.35;
        float radial = 1.0 - smoothstep(0.18, 0.95, dist + (n - 0.5) * 0.25);
        float alpha = radial * 0.72;
        if (alpha < 0.02) discard;

        vec3 dayFoam = vec3(0.95, 0.98, 1.0);
        vec3 nightFoam = mix(vec3(0.25, 0.65, 0.85), vec3(0.45, 0.92, 0.98), uLightShow);
        gl_FragColor = vec4(mix(nightFoam, dayFoam, uDayFactor), alpha);
      }
    `,
  })
  const splashMesh = new THREE.Mesh(splashGeo, waterfallSplashMat)
  splashMesh.position.set(0, 1.6, 0)
  splashMesh.renderOrder = 7
  waterfallGroup.add(splashMesh)

  waterfallGroup.visible = huajiangStore.waterfallEnabled
  parent.add(waterfallGroup)
}

async function assembleBridgeFromKit(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/huajiang-kit.glb', renderer ?? undefined)
  const root = gltf.scene

  const nodeMap = new Map<string, THREE.Object3D>()
  root.traverse((obj) => {
    if (obj.name) nodeMap.set(obj.name, obj)
  })

  // 升级核心组件材质以保证白昼金属质感与远景高对比清晰度
  cafeGlowMat = new THREE.MeshStandardMaterial({
    color: '#fef3c7',
    emissive: new THREE.Color('#f59e0b'),
    emissiveIntensity: 0.85,
    roughness: 0.3,
  })
  towerFloodMat = new THREE.MeshStandardMaterial({
    color: '#e2e8f0',
    metalness: 0.18,
    roughness: 0.42,
    emissive: new THREE.Color('#fbbf24'),
    emissiveIntensity: 0.12,
  })
  tunnelPortalMat = new THREE.MeshBasicMaterial({ color: '#fcd34d' })

  const towerTemplate = nodeMap.get('HJ_Tower')
  if (towerTemplate) {
    for (const tx of [-MAIN_HALF_SPAN, MAIN_HALF_SPAN]) {
      const tower = towerTemplate.clone(true)
      tower.position.set(tx, TOWER_BASE_Y, 0)
      tower.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          child.castShadow = true
          child.receiveShadow = true
          const mat = child.material as THREE.MeshStandardMaterial
          if (mat?.name?.includes('Cafe') || mat?.name?.includes('Glass')) {
            child.material = cafeGlowMat!
          } else if (mat?.name?.includes('Concrete') || mat?.name?.includes('Tower')) {
            child.material = towerFloodMat!
          }
        }
      })
      parent.add(tower)
    }
  }

  // 铺设 57 段 40m 钢桁梁桥面与风翼稳定板 + 下层观光廊道
  const deckTemplate = nodeMap.get('HJ_DeckSection')
  if (deckTemplate) {
    for (let x = -1120; x <= 1120; x += 40) {
      const seg = deckTemplate.clone(true)
      seg.position.set(x, getDeckY(x), 0)
      seg.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          child.castShadow = true
          child.receiveShadow = true
        }
      })
      parent.add(seg)
    }
  }

  // 两端山体隧道锚与高速隧道洞门
  const anchTemplate = nodeMap.get('HJ_TunnelAnchorage')
  if (anchTemplate) {
    for (const side of [-1, 1] as const) {
      const anch = anchTemplate.clone(true)
      anch.position.set(side * 1148, DECK_BASE_Y, 0)
      if (side < 0) anch.rotation.y = Math.PI
      anch.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          child.castShadow = true
          child.receiveShadow = true
        }
      })
      parent.add(anch)

      // 隧道出口发光洞门，增强夜间车辆驶入峡谷的纵深感
      const portalGlow = new THREE.Mesh(new THREE.PlaneGeometry(24, 9.5), tunnelPortalMat)
      portalGlow.position.set(side * 1139, DECK_BASE_Y + 5.2, 0)
      portalGlow.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2
      parent.add(portalGlow)
    }
  }

  // 高速车流（轿车、大巴、厢式货车共 32 辆）
  const vehicleTemplates = [
    nodeMap.get('HJ_Sedan'),
    nodeMap.get('HJ_Coach'),
    nodeMap.get('HJ_Truck'),
  ].filter((t): t is THREE.Object3D => Boolean(t))

  if (vehicleTemplates.length > 0) {
    const laneConfigs: Array<{ z: number; dir: 1 | -1 }> = [
      { z: -6.4, dir: -1 },
      { z: -2.4, dir: -1 },
      { z: 2.4, dir: 1 },
      { z: 6.4, dir: 1 },
    ]
    const bodyPalette = ['#f8fafc', '#3b82f6', '#ef4444', '#f59e0b', '#10b981', '#e2e8f0']

    for (let i = 0; i < 32; i++) {
      const tpl = vehicleTemplates[i % vehicleTemplates.length]
      const lane = laneConfigs[i % laneConfigs.length]
      const carGroup = new THREE.Group()
      const body = tpl.clone(true)
      body.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          const mat = (child.material as THREE.MeshStandardMaterial).clone()
          if (mat.color.r < 0.7 && mat.color.g < 0.7 && !mat.name.includes('Glass')) {
            mat.color.set(bodyPalette[i % bodyPalette.length])
          }
          child.material = mat
        }
      })
      carGroup.add(body)

      const headMat = new THREE.MeshBasicMaterial({ color: '#fef9c3' })
      const tailMat = new THREE.MeshBasicMaterial({ color: '#ef4444' })
      for (const lz of [-0.95, 0.95]) {
        const hl = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.35, 0.45), headMat)
        hl.position.set(2.4, 0.9, lz)
        carGroup.add(hl)
        const tl = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.35, 0.45), tailMat)
        tl.position.set(-2.4, 0.9, lz)
        carGroup.add(tl)
      }

      if (lane.dir < 0) carGroup.rotation.y = Math.PI
      const startX = -1140 + (i / 32) * 2280
      carGroup.position.set(startX, getDeckY(startX) + 0.5, lane.z)
      parent.add(carGroup)

      vehicles.push({
        group: carGroup,
        x: startX,
        laneZ: lane.z,
        dir: lane.dir,
        speed: 24 + (i % 5) * 4.5,
        headMat,
        tailMat,
      })
    }
  }
}

/**
 * 同步更新昼夜太阳高度角、峡谷云海浓度与夜间泛光灯效
 */
function updateAtmosphere() {
  const hour = huajiangStore.timeOfDay
  const angle = ((hour - 6) / 24) * Math.PI * 2
  const elevation = Math.sin(angle)
  const dayFactor = THREE.MathUtils.clamp((elevation + 0.14) / 0.56, 0, 1)
  const sunsetFactor = THREE.MathUtils.clamp(1 - Math.abs(elevation - 0.05) / 0.25, 0, 1)
  const nightFactor = 1 - dayFactor

  const sunDir = new THREE.Vector3(
    Math.cos(angle) * 1650,
    Math.max(110, Math.sin(angle) * 1450 + 520),
    -920,
  )

  if (sunLightRef.value) {
    sunLightRef.value.position.copy(sunDir)
    sunLightRef.value.intensity = THREE.MathUtils.lerp(0.35, 2.55, dayFactor)
    const cDay = new THREE.Color('#fff7ed')
    const cSunset = new THREE.Color('#fdba74')
    const cNight = new THREE.Color('#818cf8')
    sunLightRef.value.color
      .copy(cNight)
      .lerp(cSunset, sunsetFactor * 0.95)
      .lerp(cDay, Math.max(0, dayFactor - sunsetFactor * 0.45))
  }

  if (hemiLightRef.value) {
    hemiLightRef.value.intensity = THREE.MathUtils.lerp(0.55, 1.05, dayFactor)
  }

  if (skyShaderMat) {
    const zDay = new THREE.Color('#1d4ed8')
    const zNight = new THREE.Color('#020617')
    const hDay = new THREE.Color('#bae6fd')
    const hSunset = new THREE.Color('#fda4af')
    const hNight = new THREE.Color('#0f172a')
    skyShaderMat.uniforms.uZenithColor.value.copy(zNight).lerp(zDay, dayFactor)
    skyShaderMat.uniforms.uHorizonColor.value
      .copy(hNight)
      .lerp(hSunset, sunsetFactor * 0.85)
      .lerp(hDay, Math.max(0, dayFactor - sunsetFactor * 0.5))
    skyShaderMat.uniforms.uSunDir.value.copy(sunDir).normalize()
    skyShaderMat.uniforms.uStarIntensity.value = Math.pow(nightFactor, 1.4)
  }

  if (riverShaderMat) {
    riverShaderMat.uniforms.uSunDir.value.copy(sunDir).normalize()
    riverShaderMat.uniforms.uNightFactor.value = nightFactor
    riverShaderMat.uniforms.uSkyColor.value
      .set('#0f172a')
      .lerp(new THREE.Color('#93c5fd'), dayFactor)
  }

  // 云海浓度 + 远景低阻塞线性/指数雾：远景预设（1800m+）依然能清晰辨识桥梁
  const fogPct = huajiangStore.fogDensity / 100
  if (scene.value) {
    if (!sceneFog) {
      sceneFog = new THREE.FogExp2('#cbd5e1', 0.00014)
      scene.value.fog = sceneFog
    }
    sceneFog.color
      .set('#0b1326')
      .lerp(new THREE.Color('#e2c7a8'), sunsetFactor * 0.65)
      .lerp(new THREE.Color('#d8e6f3'), Math.max(0, dayFactor - sunsetFactor * 0.35))
    // 即使雾量调高，指数衰减仍保持适中，确保远景桥梁轮廓清晰
    sceneFog.density = 0.00003 + fogPct * 0.00017
  }

  for (const mat of cloudLayers) {
    mat.uniforms.uDensity.value = fogPct * 1.15
    mat.uniforms.uCloudColor.value
      .set('#1e293b')
      .lerp(new THREE.Color('#fed7aa'), sunsetFactor * 0.7)
      .lerp(new THREE.Color('#f8fafc'), dayFactor)
    mat.uniforms.uShadowTint.value
      .set('#0f172a')
      .lerp(new THREE.Color('#94a3b8'), dayFactor)
  }

  const lightsOn = huajiangStore.lightsEnabled
  const lampFactor = lightsOn ? THREE.MathUtils.clamp(0.28 + nightFactor * 0.9, 0.25, 1.2) : 0.05
  if (cafeGlowMat) cafeGlowMat.emissiveIntensity = lightsOn ? 0.6 + nightFactor * 1.3 : 0.1
  if (towerFloodMat) towerFloodMat.emissiveIntensity = lightsOn ? 0.06 + nightFactor * 0.42 : 0.02
  if (deckLampMat) {
    deckLampMat.color.set(lightsOn ? (nightFactor > 0.35 ? '#fde68a' : '#fef3c7') : '#475569')
  }
  if (tunnelPortalMat) {
    tunnelPortalMat.color.set(lightsOn ? '#f59e0b' : '#334155')
  }
  if (beaconMat) beaconMat.color.set(lightsOn ? '#ff3b30' : '#450a0a')

  for (const v of vehicles) {
    v.headMat.color.setScalar(lampFactor)
    v.tailMat.color.setRGB(lampFactor, 0.12 * lampFactor, 0.12 * lampFactor)
  }

  for (const wMat of waterfallMats) {
    wMat.uniforms.uDayFactor.value = dayFactor
    wMat.uniforms.uLightShow.value = lightsOn ? 1.0 : 0.15
  }
  if (waterfallSplashMat) {
    waterfallSplashMat.uniforms.uDayFactor.value = dayFactor
    waterfallSplashMat.uniforms.uLightShow.value = lightsOn ? 1.0 : 0.15
  }
}

function updateVehicleDensity() {
  const ratio = huajiangStore.trafficDensity / 100
  const activeCount = Math.round(vehicles.length * ratio)
  vehicles.forEach((v, idx) => {
    v.group.visible = idx < activeCount
  })
}

function flyToPreset(presetId: string) {
  const preset = HUAJIANG_CAMERA_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.position, preset.target, 1.2)
}

watch(
  () => [huajiangStore.timeOfDay, huajiangStore.fogDensity, huajiangStore.lightsEnabled],
  () => updateAtmosphere(),
)

watch(
  () => huajiangStore.trafficDensity,
  () => updateVehicleDensity(),
)

watch(
  () => huajiangStore.waterfallEnabled,
  (enabled) => {
    if (waterfallGroup) waterfallGroup.visible = enabled
  },
)

watch(
  () => huajiangStore.activePresetId,
  (newId) => {
    if (newId !== 'custom') flyToPreset(newId)
  },
)

onMounted(async () => {
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 3.0
    persp.far = 16000
    persp.updateProjectionMatrix()
  }

  // 锁定世界坐标固定阴影视锥，切换机位时彻底杜绝桥体阴影闪烁
  if (sunLightRef.value) {
    const cam = sunLightRef.value.shadow.camera
    cam.left = -1350
    cam.right = 1350
    cam.top = 950
    cam.bottom = -950
    cam.near = 120
    cam.far = 4800
    cam.updateProjectionMatrix()
    sunLightRef.value.shadow.mapSize.set(2048, 2048)
    sunLightRef.value.shadow.bias = -0.0005
    sunLightRef.value.shadow.normalBias = 0.9
  }

  try {
    if (rootGroup.value) {
      rootGroup.value.add(createSkyDome())
      rootGroup.value.add(createKarstCanyonMesh())
      rootGroup.value.add(createBeipanjiangRiver())
      createCanyonCloudLayers(rootGroup.value)
      await assembleBridgeFromKit(rootGroup.value)
      buildSuspensionCables(rootGroup.value)
      buildBridgeLightingAndLift(rootGroup.value)
      buildWaterCurtainWaterfall(rootGroup.value)
      updateVehicleDensity()
      updateAtmosphere()
    }
  } catch (err) {
    console.error('[HuajiangScene] 初始化异常:', err)
  } finally {
    isLoading.value = false
  }
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)
  if (riverShaderMat) riverShaderMat.uniforms.uTime.value = elapsed
  for (const mat of cloudLayers) {
    if (!huajiangStore.isPaused) {
      mat.uniforms.uTime.value = elapsed
    }
  }
  if (!huajiangStore.isPaused && huajiangStore.waterfallEnabled) {
    for (const wMat of waterfallMats) {
      wMat.uniforms.uTime.value = elapsed
    }
    if (waterfallSplashMat) {
      waterfallSplashMat.uniforms.uTime.value = elapsed
    }
  }

  // 207米玻璃观光电梯缓升缓降动画
  if (glassLiftCabin && !huajiangStore.isPaused) {
    const cycle = 0.5 + 0.5 * Math.sin(elapsed * 0.28)
    glassLiftCabin.position.y = TOWER_BASE_Y + 42 + cycle * 204
  }

  if (huajiangStore.isPaused) return

  // 桥面双向车流连续穿梭隧道
  for (const v of vehicles) {
    if (!v.group.visible) continue
    v.x += v.dir * v.speed * dt
    if (v.x > 1200) v.x = -1200
    if (v.x < -1200) v.x = 1200
    v.group.position.x = v.x
    v.group.position.y = getDeckY(v.x) + 0.5
  }
})

onUnmounted(() => {
  vehicles.length = 0
  cloudLayers.length = 0
  waterfallMats.length = 0
  skyShaderMat = null
  riverShaderMat = null
  waterfallSplashMat = null
  waterfallGroup = null
  sceneFog = null
  glassLiftCabin = null
  cafeGlowMat = null
  deckLampMat = null
  towerFloodMat = null
  beaconMat = null
  tunnelPortalMat = null
})

function setCameraDistance(dist: number) {
  rigRef.value?.setDistance(dist, 0.35)
}

function rotateCamera(az: number, pol: number) {
  rigRef.value?.rotateBy(az, pol)
}

function zoomCamera(factor: number) {
  rigRef.value?.zoomBy(factor)
}

defineExpose({
  flyToPreset,
  setCameraDistance,
  rotateCamera,
  zoomCamera,
  isLoading,
})
</script>

<template>
  <TresPerspectiveCamera
    :position="HUAJIANG_CAMERA_PRESETS[0].position"
    :fov="45"
    :near="3"
    :far="16000"
  />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="HUAJIANG_CAMERA_PRESETS[0].position"
    :initial-target="HUAJIANG_CAMERA_PRESETS[0].target"
    :min-distance="65"
    :max-distance="4000"
    :min-polar-angle="0.06"
    :max-polar-angle="Math.PI * 0.92"
    @user-takeover="huajiangStore.markCustomCamera()"
    @distance-change="(d) => (huajiangStore.cameraDistance = Math.round(d))"
  />

  <TresHemisphereLight ref="hemiLightRef" :intensity="0.95" color="#e0f2fe" ground-color="#1e293b" />
  <TresDirectionalLight
    ref="sunLightRef"
    :position="[1250, 1280, -920]"
    :intensity="2.3"
    color="#fff7ed"
    :cast-shadow="true"
  />

  <TresGroup ref="rootGroup" />
</template>
