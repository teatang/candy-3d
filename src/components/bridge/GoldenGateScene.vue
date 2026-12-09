<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import { useBridgeStore } from '@/stores/bridge'
import { BRIDGE_CAMERA_PRESETS } from '@/data/bridgePresets'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 金门大桥超精细实时 3D 场景组件
 * 包含要素：
 * 1. Blender 导入的精细 Art Deco 四级阶梯桥塔、带中央隔离栏与观景凸台的六车道桥面、车轮细化车辆、货轮/帆船/观光渡轮
 * 2. 双排垂直吊索与主缆铸钢索夹（Cable Clamp Collars）、南桥墩椭圆形防撞围堰、福特堡钢拱引桥与古砖堡垒
 * 3. 马林海岬 Point Bonita 旋转探照灯塔、恶魔岛（Alcatraz）轮廓、远景旧金山天际线
 * 4. 实时风浪驱动的海浪白沫着色器、无闪烁 V 型 Kelvin 尾迹浪花、桥塔夜间亮灯与盘旋海鸥群
 * 5. 固定世界空间 2048x2048 阴影视锥，切换机位时阴影与浪花零闪烁
 */

const bridgeStore = useBridgeStore()
const { scene, renderer, camera } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const sunLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const hemiLightRef = shallowRef<THREE.HemisphereLight | null>(null)
const isLoading = ref(true)
const loadError = ref<string | null>(null)

const TOWER_X = 640
const DECK_HALF_LEN = 1120
const DECK_Y = 64
const TOWER_TOP_Y = 226
const CABLE_Z = 13.8

interface TrafficVehicle {
  group: THREE.Group
  laneZ: number
  direction: 1 | -1
  progress: number
  speed: number
  headlightMat: THREE.MeshBasicMaterial
  taillightMat: THREE.MeshBasicMaterial
}

interface BayVessel {
  group: THREE.Group
  x: number
  z: number
  speed: number
  direction: 1 | -1
  wakeMat: THREE.ShaderMaterial
}

interface SeagullState {
  group: THREE.Group
  leftWing: THREE.Mesh
  rightWing: THREE.Mesh
  centerX: number
  centerZ: number
  radius: number
  baseY: number
  angle: number
  speed: number
  flapPhase: number
}

const vehicles: TrafficVehicle[] = []
const vessels: BayVessel[] = []
const seagulls: SeagullState[] = []
const beaconMaterials: THREE.MeshBasicMaterial[] = []
const streetLampMaterials: THREE.MeshBasicMaterial[] = []
const towerFloodLights: THREE.PointLight[] = []
let seagullsGroup: THREE.Group | null = null
let lighthouseBeamGroup: THREE.Group | null = null
let lighthouseBeamMat: THREE.MeshBasicMaterial | null = null
let alcatrazBeaconMat: THREE.MeshBasicMaterial | null = null
let oceanShaderMat: THREE.ShaderMaterial | null = null
let skyShaderMat: THREE.ShaderMaterial | null = null
let cityWindowMat: THREE.MeshStandardMaterial | null = null
let coastalFogGroup: THREE.Group | null = null
let sceneFog: THREE.FogExp2 | null = null

function getCableHeightAtX(x: number): number {
  const absX = Math.abs(x)
  if (absX <= TOWER_X) {
    const t = absX / TOWER_X
    return 70 + (TOWER_TOP_Y - 70) * t * t
  }
  const sideLen = DECK_HALF_LEN - TOWER_X
  const u = Math.min(1, (absX - TOWER_X) / sideLen)
  const sag = 10 * u * (1 - u)
  return TOWER_TOP_Y - (TOWER_TOP_Y - 66) * u - sag
}

function createSkyDome(): THREE.Mesh {
  const geo = new THREE.SphereGeometry(6800, 48, 32)
  skyShaderMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uZenithColor: { value: new THREE.Color('#1d4ed8') },
      uHorizonColor: { value: new THREE.Color('#bae6fd') },
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, -0.5).normalize() },
      uSunColor: { value: new THREE.Color('#fff5d6') },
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
        float h = clamp(dir.y, 0.0, 1.0);
        vec3 sky = mix(uHorizonColor, uZenithColor, pow(h, 0.55));

        float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
        sky += uSunColor * pow(sunDot, 14.0) * 0.45;
        sky += uSunColor * smoothstep(0.996, 0.9995, sunDot) * 1.6;

        if (uStarIntensity > 0.01 && dir.y > 0.05) {
          vec3 p = dir * 340.0;
          vec3 grid = floor(p);
          vec3 f = fract(p) - 0.5;
          float s = hash(grid);
          float d = length(f);
          float star = step(0.995, s) * smoothstep(0.28, 0.02, d) * smoothstep(0.05, 0.35, dir.y);
          sky += vec3(0.85, 0.92, 1.0) * star * uStarIntensity * 1.15;
        }

        gl_FragColor = vec4(sky, 1.0);
      }
    `,
  })
  const mesh = new THREE.Mesh(geo, skyShaderMat)
  mesh.name = 'SkyDome'
  return mesh
}

/**
 * 创建受实时「海湾风浪强度」滑块控制的海面波浪与浪尖白沫着色器
 * 注意：最大波高严格控制在 +-0.38m 内，保证 y=0.68 处的船行浪花永不穿插闪烁
 */
function createOceanWater(): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(11000, 11000, 150, 150)
  geo.rotateX(-Math.PI / 2)

  oceanShaderMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uWaveStrength: { value: 0.38 },
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, -0.5).normalize() },
      uSunColor: { value: new THREE.Color('#fff5d6') },
      uSkyColor: { value: new THREE.Color('#7dd3fc') },
      uDeepColor: { value: new THREE.Color('#082f49') },
      uFogColor: { value: new THREE.Color('#9ec5e0') },
      uFogDensity: { value: 0.00022 },
    },
    vertexShader: `
      uniform float uTime;
      uniform float uWaveStrength;
      varying vec3 vWorldPos;
      varying float vWaveH;

      void main() {
        vec3 pos = position;
        float spd = 0.8 + uWaveStrength * 0.9;
        float w1 = sin(pos.x * 0.026 + uTime * 1.25 * spd) * cos(pos.z * 0.021 + uTime * 0.95 * spd);
        float w2 = sin(pos.x * 0.062 - uTime * 1.75 * spd + pos.z * 0.044);
        float amp = 0.06 + uWaveStrength * 0.30;
        float h = (w1 * 0.65 + w2 * 0.35) * amp;
        pos.y += h;
        vWaveH = h / max(amp, 0.01);
        vec4 wp = modelMatrix * vec4(pos, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uWaveStrength;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform vec3 uSkyColor;
      uniform vec3 uDeepColor;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec3 vWorldPos;
      varying float vWaveH;

      void main() {
        vec2 p = vWorldPos.xz;
        float spd = 0.85 + uWaveStrength * 0.85;
        float chop = 0.45 + uWaveStrength * 0.95;
        float nx = (cos(p.x * 0.09 + uTime * 1.7 * spd) * 0.06 + cos(p.x * 0.23 - p.y * 0.18 + uTime * 2.3 * spd) * 0.045) * chop;
        float nz = (sin(p.y * 0.11 + uTime * 1.4 * spd) * 0.06 + sin(p.x * 0.17 + p.y * 0.27 - uTime * 2.1 * spd) * 0.045) * chop;
        vec3 N = normalize(vec3(nx, 1.0, nz));
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);

        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.6);
        fresnel = clamp(0.08 + fresnel * 0.86, 0.0, 0.92);
        vec3 waterCol = mix(uDeepColor, uSkyColor, fresnel);

        // 大风浪时波峰涌现白色浪花碎沫
        float crest = smoothstep(0.45, 0.98, vWaveH) * smoothstep(0.35, 1.0, uWaveStrength);
        float capNoise = 0.5 + 0.5 * sin(p.x * 0.42 + uTime * 2.0) * cos(p.y * 0.37 - uTime * 1.6);
        waterCol = mix(waterCol, vec3(0.88, 0.95, 1.0), crest * capNoise * 0.42);

        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), 130.0) * max(L.y * 1.6, 0.05);
        waterCol += uSunColor * spec * 1.35;

        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-pow(dist * uFogDensity, 2.0));
        waterCol = mix(waterCol, uFogColor, clamp(fogFactor, 0.0, 1.0));

        gl_FragColor = vec4(waterCol, 1.0);
      }
    `,
  })

  const mesh = new THREE.Mesh(geo, oceanShaderMat)
  mesh.receiveShadow = true
  mesh.name = 'SanFranciscoBayOcean'
  return mesh
}

function createWakeMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -3,
    polygonOffsetUnits: -3,
    uniforms: {
      uTime: { value: 0 },
      uFoamColor: { value: new THREE.Color('#f0f9ff') },
      uFogColor: { value: new THREE.Color('#9ec5e0') },
      uFogDensity: { value: 0.00022 },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uFoamColor;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec2 vUv;
      varying vec3 vWorldPos;

      void main() {
        float along = 1.0 - vUv.y;
        float lateral = abs(vUv.x - 0.5) * 2.0;

        float vArmCenter = 0.06 + along * 0.78;
        float armDist = abs(lateral - vArmCenter);
        float armFoam = exp(-pow(armDist / (0.045 + along * 0.06), 2.0));

        float centerFoam = exp(-pow(lateral / (0.11 + along * 0.14), 2.0)) * 0.72;
        float ripple = 0.65 + 0.35 * sin(along * 46.0 - uTime * 6.5) * cos(lateral * 22.0);
        float bowCrest = smoothstep(0.90, 0.99, vUv.y) * exp(-pow(lateral / 0.22, 2.0));

        float fadeTail = smoothstep(0.0, 0.78, vUv.y);
        float alpha = clamp((armFoam * 0.85 + centerFoam * 0.58 + bowCrest * 0.9) * ripple * fadeTail, 0.0, 0.92);
        if (alpha < 0.02) discard;

        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-pow(dist * uFogDensity, 2.0));
        vec3 col = mix(uFoamColor, uFogColor, clamp(fogFactor, 0.0, 1.0));

        gl_FragColor = vec4(col, alpha);
      }
    `,
  })
}

function buildCoastalHeadlands(parent: THREE.Group) {
  const matMarin = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.92,
    metalness: 0.02,
  })

  const createTerrainPatch = (
    name: string,
    centerX: number,
    centerZ: number,
    width: number,
    depth: number,
    isNorth: boolean,
  ) => {
    const geo = new THREE.PlaneGeometry(width, depth, 72, 72)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position
    const colors = new Float32Array(pos.count * 3)
    const cRock = new THREE.Color('#47433b')
    const cGrass = new THREE.Color('#4f623d')
    const cDry = new THREE.Color('#7c704c')
    const tmpC = new THREE.Color()

    for (let i = 0; i < pos.count; i++) {
      const lx = pos.getX(i)
      const lz = pos.getZ(i)
      const wx = centerX + lx
      const wz = centerZ + lz

      const edgeFade = isNorth
        ? THREE.MathUtils.smoothstep(-wx, 960, 1320)
        : THREE.MathUtils.smoothstep(wx, 960, 1320)

      const ridge =
        Math.sin(wx * 0.0028) * Math.cos(wz * 0.0024) * 95 +
        Math.sin(wx * 0.0065 + wz * 0.0052) * 44 +
        Math.cos(wz * 0.011) * 18

      const baseElev = isNorth ? 145 : 88
      let y = (baseElev + ridge) * edgeFade - 14 * (1 - edgeFade)

      const roadClear = THREE.MathUtils.smoothstep(Math.abs(wz), 24, 140)
      y = THREE.MathUtils.lerp(Math.min(y, 58), y, roadClear)
      pos.setY(i, y)

      const hNorm = THREE.MathUtils.clamp(y / 220, 0, 1)
      if (y < 14) {
        tmpC.copy(cRock)
      } else {
        tmpC.copy(cGrass).lerp(cDry, hNorm * 0.75)
      }
      colors[i * 3] = tmpC.r
      colors[i * 3 + 1] = tmpC.g
      colors[i * 3 + 2] = tmpC.b
    }

    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    geo.computeVertexNormals()
    const mesh = new THREE.Mesh(geo, matMarin)
    mesh.position.set(centerX, 0, centerZ)
    mesh.receiveShadow = true
    mesh.castShadow = true
    mesh.name = name
    parent.add(mesh)
  }

  createTerrainPatch('MarinHeadlands', -2200, 0, 2600, 4600, true)
  createTerrainPatch('SanFranciscoPeninsula', 2200, -150, 2600, 4200, false)
}

/**
 * 构建海湾历史地标细节：
 * 1. 南塔椭圆形防撞围堰（South Pier Elliptical Fender）
 * 2. 福特堡历史红砖军事堡垒与跨越其上空的钢拱引桥（Fort Point + Steel Arch）
 * 3. 北岸海岬灯塔（带动态旋转探照光束）与远方恶魔岛（Alcatraz Island）
 */
function buildBayLandmarks(parent: THREE.Group) {
  const concreteMat = new THREE.MeshStandardMaterial({ color: '#8f949b', roughness: 0.88 })
  const steelMat = new THREE.MeshStandardMaterial({ color: '#c83b2b', roughness: 0.45, metalness: 0.44 })
  const brickMat = new THREE.MeshStandardMaterial({ color: '#8c3f32', roughness: 0.90 })
  const whiteTowerMat = new THREE.MeshStandardMaterial({ color: '#f1f5f9', roughness: 0.55 })

  // 1. 南塔外围椭圆形防撞围堰护墙
  const fenderGeo = new THREE.TorusGeometry(32, 3.8, 10, 40)
  fenderGeo.rotateX(Math.PI / 2)
  const southFender = new THREE.Mesh(fenderGeo, concreteMat)
  southFender.position.set(TOWER_X, 2.2, 0)
  southFender.scale.set(0.75, 1, 1.28)
  southFender.receiveShadow = true
  parent.add(southFender)

  // 2. 南岸福特堡红砖堡垒 + 上方标志性钢拱引桥
  const fortGroup = new THREE.Group()
  fortGroup.position.set(1065, 6, 0)
  const fortBase = new THREE.Mesh(new THREE.BoxGeometry(66, 16, 48), brickMat)
  fortBase.castShadow = true
  fortBase.receiveShadow = true
  fortGroup.add(fortBase)
  const fortSeawall = new THREE.Mesh(new THREE.BoxGeometry(90, 8, 72), concreteMat)
  fortSeawall.position.y = -4
  fortGroup.add(fortSeawall)
  parent.add(fortGroup)

  // 福特堡上空的南端钢铁拱桥（x = 965..1125）
  for (const zSign of [-1, 1]) {
    const archPts: THREE.Vector3[] = []
    for (let i = 0; i <= 24; i++) {
      const t = i / 24
      const ax = 965 + t * 160
      const ay = 14 + Math.sin(t * Math.PI) * 44
      archPts.push(new THREE.Vector3(ax, ay, zSign * 13.4))
    }
    const archCurve = new THREE.CatmullRomCurve3(archPts)
    const archMesh = new THREE.Mesh(new THREE.TubeGeometry(archCurve, 32, 1.15, 8, false), steelMat)
    archMesh.castShadow = true
    parent.add(archMesh)

    // 拱上立柱连接至桥面
    for (let i = 2; i < 23; i += 3) {
      const p = archPts[i]
      const colH = DECK_Y - 7 - p.y
      if (colH > 1.5) {
        const col = new THREE.Mesh(new THREE.BoxGeometry(1.1, colH, 1.1), steelMat)
        col.position.set(p.x, p.y + colH * 0.5, p.z)
        parent.add(col)
      }
    }
  }

  // 3. 北岸 Lime Point / Point Bonita 海岸灯塔 + 旋转探照光束
  const lhGroup = new THREE.Group()
  lhGroup.position.set(-1190, 26, -340)
  const lhBase = new THREE.Mesh(new THREE.CylinderGeometry(8, 11, 16, 16), concreteMat)
  const lhTower = new THREE.Mesh(new THREE.CylinderGeometry(4.2, 5.8, 28, 16), whiteTowerMat)
  lhTower.position.y = 20
  const lhLantern = new THREE.Mesh(
    new THREE.CylinderGeometry(3.8, 3.8, 5, 16),
    new THREE.MeshBasicMaterial({ color: '#fef08a' }),
  )
  lhLantern.position.y = 36
  lhGroup.add(lhBase, lhTower, lhLantern)

  lighthouseBeamGroup = new THREE.Group()
  lighthouseBeamGroup.position.y = 36
  lighthouseBeamMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uOpacity: { value: 0.22 },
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
      uniform float uOpacity;
      varying vec2 vUv;
      varying vec3 vNormalV;
      varying vec3 vViewDir;
      void main() {
        // 沿光束长度渐隐（vUv.y=1 为灯源端，0 为远端）且在边缘角度软羽化
        float along = pow(clamp(vUv.y, 0.0, 1.0), 1.6);
        float edge = pow(abs(dot(normalize(vNormalV), normalize(vViewDir))), 1.4);
        gl_FragColor = vec4(1.0, 0.96, 0.72, along * edge * uOpacity);
      }
    `,
  }) as unknown as THREE.MeshBasicMaterial
  const coneGeo = new THREE.ConeGeometry(42, 460, 24, 1, true)
  coneGeo.translate(0, -230, 0)
  coneGeo.rotateX(Math.PI / 2)
  const beam1 = new THREE.Mesh(coneGeo, lighthouseBeamMat)
  const beam2 = new THREE.Mesh(coneGeo, lighthouseBeamMat)
  beam2.rotation.y = Math.PI
  lighthouseBeamGroup.add(beam1, beam2)
  lhGroup.add(lighthouseBeamGroup)
  parent.add(lhGroup)

  // 4. 恶魔岛（Alcatraz Island）远景轮廓与灯塔
  const alcGroup = new THREE.Group()
  alcGroup.position.set(1480, 0, -1080)
  const alcRock = new THREE.Mesh(new THREE.ConeGeometry(160, 44, 9), new THREE.MeshStandardMaterial({ color: '#4c5244', roughness: 0.95 }))
  alcRock.position.y = 14
  alcRock.scale.set(1.4, 0.7, 0.9)
  const alcHall = new THREE.Mesh(new THREE.BoxGeometry(90, 18, 32), whiteTowerMat)
  alcHall.position.y = 26
  const alcLight = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 3.2, 26, 10), whiteTowerMat)
  alcLight.position.set(35, 34, 0)
  alcatrazBeaconMat = new THREE.MeshBasicMaterial({ color: '#fef08a' })
  const alcBulb = new THREE.Mesh(new THREE.SphereGeometry(3.2, 8, 8), alcatrazBeaconMat)
  alcBulb.position.set(35, 48, 0)
  alcGroup.add(alcRock, alcHall, alcLight, alcBulb)
  parent.add(alcGroup)
}

function buildSanFranciscoSkyline(parent: THREE.Group) {
  const skylineGroup = new THREE.Group()
  skylineGroup.name = 'SanFranciscoSkyline'

  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 512
  const ctx = canvas.getContext('2d')!
  ctx.fillStyle = '#1e293b'
  ctx.fillRect(0, 0, 256, 512)
  for (let y = 8; y < 504; y += 14) {
    for (let x = 8; x < 248; x += 12) {
      const lit = Math.random() > 0.35
      if (lit) {
        ctx.fillStyle = Math.random() > 0.3 ? '#fde68a' : '#bae6fd'
        ctx.fillRect(x, y, 7, 8)
      } else {
        ctx.fillStyle = '#0f172a'
        ctx.fillRect(x, y, 7, 8)
      }
    }
  }
  const winTex = new THREE.CanvasTexture(canvas)
  winTex.wrapS = THREE.RepeatWrapping
  winTex.wrapT = THREE.RepeatWrapping
  winTex.colorSpace = THREE.SRGBColorSpace

  cityWindowMat = new THREE.MeshStandardMaterial({
    color: '#64748b',
    map: winTex,
    emissive: new THREE.Color('#fbbf24'),
    emissiveMap: winTex,
    emissiveIntensity: 0.25,
    roughness: 0.45,
    metalness: 0.35,
  })

  const baseIsland = new THREE.Mesh(
    new THREE.BoxGeometry(2600, 32, 2200),
    new THREE.MeshStandardMaterial({ color: '#27303f', roughness: 0.92 }),
  )
  baseIsland.position.set(2450, 8, 1700)
  skylineGroup.add(baseIsland)

  const pyramid = new THREE.Mesh(new THREE.ConeGeometry(46, 290, 4), cityWindowMat)
  pyramid.rotation.y = Math.PI / 4
  pyramid.position.set(2240, 165, 1650)
  skylineGroup.add(pyramid)

  const salesforce = new THREE.Mesh(new THREE.CylinderGeometry(32, 42, 345, 20), cityWindowMat)
  salesforce.position.set(2480, 192, 1820)
  skylineGroup.add(salesforce)

  const boxGeo = new THREE.BoxGeometry(1, 1, 1)
  const inst = new THREE.InstancedMesh(boxGeo, cityWindowMat, 58)
  const dummy = new THREE.Object3D()
  for (let i = 0; i < 58; i++) {
    const angle = (i / 58) * Math.PI * 2 + (i % 5) * 0.3
    const radius = 140 + ((i * 73) % 720)
    const bx = 2420 + Math.cos(angle) * radius * 1.15
    const bz = 1720 + Math.sin(angle) * radius * 0.88
    const w = 38 + ((i * 19) % 52)
    const d = 38 + ((i * 23) % 52)
    const h = 75 + ((i * 41) % 210) * (1 - radius / 1200)
    dummy.position.set(bx, 20 + h * 0.5, bz)
    dummy.scale.set(w, h, d)
    dummy.updateMatrix()
    inst.setMatrixAt(i, dummy.matrix)
  }
  inst.instanceMatrix.needsUpdate = true
  skylineGroup.add(inst)

  parent.add(skylineGroup)
}

/**
 * 构建主缆、双股垂直吊索、铸钢索夹（Cable Bands）、塔身夜景投光灯与桥面路灯发光体
 */
function buildBridgeCablesAndDetails(parent: THREE.Group) {
  const cableMat = new THREE.MeshStandardMaterial({
    color: '#c83b2b',
    roughness: 0.42,
    metalness: 0.48,
  })
  const bandMat = new THREE.MeshStandardMaterial({
    color: '#9b2b1f',
    roughness: 0.48,
    metalness: 0.58,
  })
  const concreteMat = new THREE.MeshStandardMaterial({
    color: '#888c92',
    roughness: 0.88,
    metalness: 0.04,
  })

  // 1. 南北主缆（粗壮管径 1.52m 确保远景清晰）
  for (const zSign of [-1, 1]) {
    const pts: THREE.Vector3[] = []
    const steps = 120
    for (let i = 0; i <= steps; i++) {
      const x = -DECK_HALF_LEN + (i / steps) * (DECK_HALF_LEN * 2)
      pts.push(new THREE.Vector3(x, getCableHeightAtX(x), zSign * CABLE_Z))
    }
    const curve = new THREE.CatmullRomCurve3(pts)
    const tubeGeo = new THREE.TubeGeometry(curve, 140, 1.52, 12, false)
    const cableMesh = new THREE.Mesh(tubeGeo, cableMat)
    cableMesh.castShadow = true
    cableMesh.name = zSign > 0 ? 'MainCableSouth' : 'MainCableNorth'
    parent.add(cableMesh)
  }

  // 2. 双股平行垂直吊索 + 主缆铸钢索夹环
  const ropeCoords: Array<{ x: number; z: number; h: number }> = []
  const bandCoords: Array<{ x: number; y: number; z: number; slopeAngle: number }> = []

  for (let x = -DECK_HALF_LEN + 40; x <= DECK_HALF_LEN - 40; x += 20) {
    if (Math.abs(Math.abs(x) - TOWER_X) < 18) continue
    const topY = getCableHeightAtX(x)
    const nextY = getCableHeightAtX(x + 1.0)
    const slopeAngle = Math.atan2(nextY - topY, 1.0)
    const h = topY - DECK_Y
    if (h > 2.5) {
      for (const zSign of [-1, 1]) {
        const z = zSign * CABLE_Z
        // 每处索夹垂下前后双股平行吊索（还原真实金门大桥设计）
        ropeCoords.push({ x: x - 0.52, z, h })
        ropeCoords.push({ x: x + 0.52, z, h })
        bandCoords.push({ x, y: topY, z, slopeAngle })
      }
    }
  }

  const ropeGeo = new THREE.CylinderGeometry(0.24, 0.24, 1, 6)
  const ropeInst = new THREE.InstancedMesh(ropeGeo, cableMat, ropeCoords.length)
  const dummy = new THREE.Object3D()
  ropeCoords.forEach((rc, idx) => {
    dummy.position.set(rc.x, DECK_Y + rc.h * 0.5, rc.z)
    dummy.rotation.set(0, 0, 0)
    dummy.scale.set(1, rc.h, 1)
    dummy.updateMatrix()
    ropeInst.setMatrixAt(idx, dummy.matrix)
  })
  ropeInst.instanceMatrix.needsUpdate = true
  ropeInst.castShadow = true
  parent.add(ropeInst)

  // 主缆铸钢索夹
  const bandGeo = new THREE.CylinderGeometry(2.05, 2.05, 2.4, 10)
  bandGeo.rotateZ(Math.PI / 2)
  const bandInst = new THREE.InstancedMesh(bandGeo, bandMat, bandCoords.length)
  bandCoords.forEach((bc, idx) => {
    dummy.position.set(bc.x, bc.y, bc.z)
    dummy.rotation.set(0, 0, bc.slopeAngle)
    dummy.scale.set(1, 1, 1)
    dummy.updateMatrix()
    bandInst.setMatrixAt(idx, dummy.matrix)
  })
  bandInst.instanceMatrix.needsUpdate = true
  parent.add(bandInst)

  // 3. 南北锚碇与引桥
  for (const xSign of [-1, 1]) {
    const anch = new THREE.Mesh(new THREE.BoxGeometry(76, 76, 46), concreteMat)
    anch.position.set(xSign * (DECK_HALF_LEN + 34), 34, 0)
    anch.castShadow = true
    anch.receiveShadow = true
    parent.add(anch)

    const approach = new THREE.Mesh(new THREE.BoxGeometry(360, 8, 26), concreteMat)
    approach.position.set(xSign * (DECK_HALF_LEN + 240), DECK_Y - 3, 0)
    approach.receiveShadow = true
    parent.add(approach)
  }

  // 4. 桥塔航空红色信标 + 夜间塔身投光灯 + 桥面路灯发光体（与 Blender 灯臂位置精确对齐）
  const beaconGeo = new THREE.SphereGeometry(2.2, 12, 12)
  for (const tx of [-TOWER_X, TOWER_X]) {
    for (const tz of [-CABLE_Z, CABLE_Z]) {
      const bMat = new THREE.MeshBasicMaterial({ color: '#ff3b30' })
      beaconMaterials.push(bMat)
      const beacon = new THREE.Mesh(beaconGeo, bMat)
      beacon.position.set(tx, 232.2, tz)
      parent.add(beacon)
    }

    // 塔身夜间暖橙建筑投光灯（点亮门式横梁与退台塔柱）
    const flood = new THREE.PointLight('#ffb060', 0, 520, 1.15)
    flood.position.set(tx, 130, 46)
    parent.add(flood)
    towerFloodLights.push(flood)
  }

  const lampGeo = new THREE.SphereGeometry(0.85, 8, 8)
  const lampMat = new THREE.MeshBasicMaterial({ color: '#fde68a' })
  streetLampMaterials.push(lampMat)
  const lampPositions: Array<[number, number]> = []
  for (let x = -DECK_HALF_LEN + 20; x <= DECK_HALF_LEN - 20; x += 40) {
    lampPositions.push([x, -10.0], [x, 10.0])
  }
  const lampInst = new THREE.InstancedMesh(lampGeo, lampMat, lampPositions.length)
  lampPositions.forEach(([lx, lz], i) => {
    dummy.position.set(lx, DECK_Y + 7.45, lz)
    dummy.rotation.set(0, 0, 0)
    dummy.scale.set(1, 1, 1)
    dummy.updateMatrix()
    lampInst.setMatrixAt(i, dummy.matrix)
  })
  lampInst.instanceMatrix.needsUpdate = true
  parent.add(lampInst)
}

/**
 * 构建海峡盘旋飞翔的海湾海鸥群（带双翼扑动动画）
 */
function buildSeagulls(parent: THREE.Group) {
  seagullsGroup = new THREE.Group()
  seagullsGroup.name = 'BaySeagulls'
  seagullsGroup.visible = bridgeStore.seagullsEnabled

  const wingGeo = new THREE.BoxGeometry(2.1, 0.14, 0.72)
  wingGeo.translate(1.05, 0, 0)
  const bodyGeo = new THREE.ConeGeometry(0.32, 2.0, 6)
  bodyGeo.rotateX(Math.PI / 2)
  const gullMat = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.65 })

  for (let i = 0; i < 16; i++) {
    const gGroup = new THREE.Group()
    const body = new THREE.Mesh(bodyGeo, gullMat)
    const leftWing = new THREE.Mesh(wingGeo, gullMat)
    const rightWing = new THREE.Mesh(wingGeo, gullMat)
    rightWing.scale.x = -1
    gGroup.add(body, leftWing, rightWing)
    seagullsGroup.add(gGroup)

    seagulls.push({
      group: gGroup,
      leftWing,
      rightWing,
      centerX: ((i % 4) - 1.5) * 320,
      centerZ: ((i % 3) - 1) * 180,
      radius: 95 + (i % 5) * 35,
      baseY: 115 + (i % 6) * 28,
      angle: (i / 16) * Math.PI * 2,
      speed: 0.24 + (i % 4) * 0.05,
      flapPhase: i * 0.9,
    })
  }
  parent.add(seagullsGroup)
}

function buildCoastalFogBank(parent: THREE.Group) {
  coastalFogGroup = new THREE.Group()
  coastalFogGroup.name = 'KarlTheFogBank'

  const canvas = document.createElement('canvas')
  canvas.width = 128
  canvas.height = 128
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createRadialGradient(64, 64, 6, 64, 64, 62)
  grad.addColorStop(0, 'rgba(235, 244, 255, 0.34)')
  grad.addColorStop(0.55, 'rgba(220, 234, 248, 0.14)')
  grad.addColorStop(1, 'rgba(220, 234, 248, 0.0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 128, 128)
  const fogTex = new THREE.CanvasTexture(canvas)

  const mat = new THREE.MeshBasicMaterial({
    map: fogTex,
    transparent: true,
    depthWrite: false,
    opacity: 0.25,
    side: THREE.DoubleSide,
  })

  const planeGeo = new THREE.PlaneGeometry(540, 540)
  planeGeo.rotateX(-Math.PI / 2)
  for (let i = 0; i < 14; i++) {
    const m = new THREE.Mesh(planeGeo, mat)
    m.position.set(-900 + i * 135, 42 + (i % 4) * 18, ((i * 211) % 720) - 360)
    coastalFogGroup.add(m)
  }
  parent.add(coastalFogGroup)
}

async function assembleKitModels(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/golden-gate-kit.glb', renderer ?? undefined)
  const kit = gltf.scene

  // 1. 南北桥塔
  const towerProto = kit.getObjectByName('GG_Tower')
  if (towerProto) {
    for (const tx of [-TOWER_X, TOWER_X]) {
      const tower = towerProto.clone(true)
      tower.position.set(tx, 0, 0)
      tower.traverse((obj) => {
        if ((obj as THREE.Mesh).isMesh) {
          obj.castShadow = true
          obj.receiveShadow = true
        }
      })
      parent.add(tower)
    }
  }

  // 2. 实例化 56 段超精细桥面桁架
  const deckProto = kit.getObjectByName('GG_DeckSection')
  if (deckProto) {
    const sectionCount = 56
    const startX = -DECK_HALF_LEN + 20
    deckProto.updateMatrixWorld(true)

    const childMeshes: THREE.Mesh[] = []
    deckProto.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        childMeshes.push(obj as THREE.Mesh)
      }
    })

    const dummy = new THREE.Object3D()
    for (const srcMesh of childMeshes) {
      const inst = new THREE.InstancedMesh(srcMesh.geometry, srcMesh.material, sectionCount)
      inst.castShadow = true
      inst.receiveShadow = true
      const localMat = srcMesh.matrixWorld.clone()
      const offsetMat = new THREE.Matrix4()
      for (let i = 0; i < sectionCount; i++) {
        dummy.position.set(startX + i * 40, DECK_Y, 0)
        dummy.rotation.set(0, 0, 0)
        dummy.scale.set(1, 1, 1)
        dummy.updateMatrix()
        offsetMat.multiplyMatrices(dummy.matrix, localMat)
        inst.setMatrixAt(i, offsetMat)
      }
      inst.instanceMatrix.needsUpdate = true
      parent.add(inst)
    }
  }

  // 3. 实例化 54 辆六车道穿梭车辆
  const sedanProto = kit.getObjectByName('GG_Sedan')
  const busProto = kit.getObjectByName('GG_Bus')
  const truckProto = kit.getObjectByName('GG_Truck')
  const vehicleProtos = [sedanProto, sedanProto, sedanProto, busProto, truckProto].filter(
    Boolean,
  ) as THREE.Object3D[]

  const lanes = [
    { z: -7.8, dir: 1 as const },
    { z: -5.0, dir: 1 as const },
    { z: -2.2, dir: 1 as const },
    { z: 2.2, dir: -1 as const },
    { z: 5.0, dir: -1 as const },
    { z: 7.8, dir: -1 as const },
  ]

  const lightGeo = new THREE.BoxGeometry(0.35, 0.35, 1.45)
  for (let i = 0; i < 54; i++) {
    const proto = vehicleProtos[i % vehicleProtos.length]
    if (!proto) continue
    const lane = lanes[i % lanes.length]
    const vGroup = new THREE.Group()
    vGroup.add(proto.clone(true))

    const headMat = new THREE.MeshBasicMaterial({ color: '#fff9d6' })
    const tailMat = new THREE.MeshBasicMaterial({ color: '#ff2d20' })
    const isLarge = proto === busProto || proto === truckProto
    const halfLen = isLarge ? 5.75 : 2.3

    const headMesh = new THREE.Mesh(lightGeo, headMat)
    headMesh.position.set(halfLen, 0.72, 0)
    const tailMesh = new THREE.Mesh(lightGeo, tailMat)
    tailMesh.position.set(-halfLen, 0.78, 0)
    vGroup.add(headMesh, tailMesh)

    vGroup.rotation.y = lane.dir === 1 ? 0 : Math.PI
    vGroup.position.set(0, DECK_Y + 0.85, lane.z)
    parent.add(vGroup)

    vehicles.push({
      group: vGroup,
      laneZ: lane.z,
      direction: lane.dir,
      progress: (i / 54 + (i % 3) * 0.04) % 1,
      speed: (isLarge ? 0.012 : 0.017) + (i % 5) * 0.0018,
      headlightMat: headMat,
      taillightMat: tailMat,
    })
  }

  // 4. 放置穿梭海湾的货轮、帆船与双层观光渡轮（自带无闪烁 V 型尾迹浪花）
  const cargoProto = kit.getObjectByName('GG_CargoShip')
  const sailProto = kit.getObjectByName('GG_Sailboat')
  const ferryProto = kit.getObjectByName('GG_Ferry')

  const vesselConfigs = [
    { proto: cargoProto, x: -160, z: -450, dir: 1 as const, speed: 22, wakeW: 94, wakeL: 340 },
    { proto: cargoProto, x: 260, z: 580, dir: -1 as const, speed: 18, wakeW: 88, wakeL: 320 },
    { proto: ferryProto, x: -30, z: -120, dir: 1 as const, speed: 25, wakeW: 48, wakeL: 185 },
    { proto: ferryProto, x: 350, z: 240, dir: -1 as const, speed: 23, wakeW: 48, wakeL: 185 },
    { proto: sailProto, x: -340, z: 180, dir: 1 as const, speed: 13, wakeW: 26, wakeL: 110 },
    { proto: sailProto, x: 95, z: -260, dir: -1 as const, speed: 15, wakeW: 26, wakeL: 110 },
    { proto: sailProto, x: 430, z: -640, dir: 1 as const, speed: 12, wakeW: 24, wakeL: 100 },
  ]

  for (const cfg of vesselConfigs) {
    if (!cfg.proto) continue
    const vGroup = new THREE.Group()
    const shipModel = cfg.proto.clone(true)
    shipModel.rotation.y = -Math.PI / 2
    shipModel.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true
        o.receiveShadow = true
      }
    })
    vGroup.add(shipModel)

    // 浪花网格严格置于海浪最大波峰之上（y = 0.68），彻底避免任何风浪强度下的 Z-Fighting 闪烁
    const wakeMat = createWakeMaterial()
    const wakeGeo = new THREE.PlaneGeometry(cfg.wakeW, cfg.wakeL)
    wakeGeo.rotateX(-Math.PI / 2)
    const wakeMesh = new THREE.Mesh(wakeGeo, wakeMat)
    wakeMesh.position.set(0, 0.68, -cfg.wakeL * 0.43)
    wakeMesh.renderOrder = 2
    vGroup.add(wakeMesh)

    vGroup.position.set(cfg.x, 0, cfg.z)
    vGroup.rotation.y = cfg.dir === 1 ? 0 : Math.PI
    parent.add(vGroup)

    vessels.push({
      group: vGroup,
      x: cfg.x,
      z: cfg.z,
      speed: cfg.speed,
      direction: cfg.dir,
      wakeMat,
    })
  }
}

function updateAtmosphere() {
  const hour = bridgeStore.timeOfDay
  const fogPct = bridgeStore.fogDensity / 100
  const wavePct = bridgeStore.waveIntensity / 100

  const sunAngle = ((hour - 6) / 24) * Math.PI * 2
  const sunElev = Math.sin(sunAngle)
  const sunAzimuth = Math.cos(sunAngle)
  const sunDir = new THREE.Vector3(sunAzimuth * 0.65, sunElev, -0.55).normalize()

  const dayWeight = THREE.MathUtils.clamp((sunElev + 0.12) / 0.72, 0, 1)
  const sunsetWeight = Math.exp(-Math.pow((sunElev - 0.08) / 0.19, 2))
  const nightWeight = 1 - dayWeight

  const zenithDay = new THREE.Color('#1e4fb8')
  const zenithSunset = new THREE.Color('#3b2358')
  const zenithNight = new THREE.Color('#040714')
  const zenithCol = zenithNight
    .clone()
    .lerp(zenithDay, dayWeight)
    .lerp(zenithSunset, sunsetWeight * 0.75)

  const horizonDay = new THREE.Color('#bae6fd')
  const horizonSunset = new THREE.Color('#fb923c')
  const horizonNight = new THREE.Color('#0f1a33')
  const horizonCol = horizonNight
    .clone()
    .lerp(horizonDay, dayWeight)
    .lerp(horizonSunset, sunsetWeight * 0.9)

  const fogBaseCol = horizonCol.clone().lerp(new THREE.Color('#cbd5e1'), dayWeight * 0.35)
  const density = 0.00004 + fogPct * 0.00046

  if (scene.value) {
    if (!sceneFog) {
      sceneFog = new THREE.FogExp2(fogBaseCol.getHex(), density)
      scene.value.fog = sceneFog
    } else {
      sceneFog.color.copy(fogBaseCol)
      sceneFog.density = density
    }
  }

  if (skyShaderMat) {
    skyShaderMat.uniforms.uZenithColor.value.copy(zenithCol)
    skyShaderMat.uniforms.uHorizonColor.value.copy(horizonCol.clone().lerp(fogBaseCol, fogPct * 0.45))
    skyShaderMat.uniforms.uSunDir.value.copy(sunDir)
    skyShaderMat.uniforms.uSunColor.value.set(sunsetWeight > 0.35 ? '#ffb067' : '#fff6d8')
    skyShaderMat.uniforms.uStarIntensity.value = nightWeight * (1 - fogPct * 0.85)
  }

  if (oceanShaderMat) {
    oceanShaderMat.uniforms.uWaveStrength.value = wavePct
    oceanShaderMat.uniforms.uSunDir.value.copy(sunDir)
    oceanShaderMat.uniforms.uSunColor.value.set(sunsetWeight > 0.35 ? '#ffa95c' : '#fff7e0')
    oceanShaderMat.uniforms.uSkyColor.value.copy(horizonCol)
    oceanShaderMat.uniforms.uDeepColor.value.copy(
      new THREE.Color('#04101f').lerp(new THREE.Color('#0c4a6e'), dayWeight),
    )
    oceanShaderMat.uniforms.uFogColor.value.copy(fogBaseCol)
    oceanShaderMat.uniforms.uFogDensity.value = density
  }

  for (const v of vessels) {
    v.wakeMat.uniforms.uFogColor.value.copy(fogBaseCol)
    v.wakeMat.uniforms.uFogDensity.value = density
    v.wakeMat.uniforms.uFoamColor.value.copy(
      new THREE.Color('#64748b').lerp(new THREE.Color('#f8fafc'), 0.35 + dayWeight * 0.65),
    )
  }

  if (sunLightRef.value) {
    const lightPos = sunDir.clone().multiplyScalar(1800)
    if (sunElev < 0.08) {
      lightPos.set(-600, 750, -900)
    }
    sunLightRef.value.position.copy(lightPos)
    sunLightRef.value.intensity = Math.max(0.45, dayWeight * 2.6 + sunsetWeight * 0.8)
    sunLightRef.value.color.copy(
      new THREE.Color('#93c5fd')
        .lerp(new THREE.Color('#fff5e4'), dayWeight)
        .lerp(new THREE.Color('#ff9d5c'), sunsetWeight * 0.85),
    )
  }

  if (hemiLightRef.value) {
    hemiLightRef.value.intensity = 0.42 + dayWeight * 0.68
    hemiLightRef.value.color.copy(zenithCol.clone().lerp(new THREE.Color('#ffffff'), 0.45))
  }

  const lightsOn = bridgeStore.floodlightsEnabled
  const nightGlow = lightsOn && (nightWeight > 0.25 || fogPct > 0.55)

  if (cityWindowMat) {
    cityWindowMat.emissiveIntensity = 0.15 + nightWeight * 1.45 + sunsetWeight * 0.55
  }

  // 桥塔投光灯与灯塔探照光束亮度
  for (const fl of towerFloodLights) {
    fl.intensity = lightsOn ? (nightWeight * 2200 + sunsetWeight * 850 + 40) : 0
  }
  if (lighthouseBeamGroup && lighthouseBeamMat) {
    lighthouseBeamGroup.visible = lightsOn && (nightWeight > 0.15 || fogPct > 0.45)
    const beamShader = lighthouseBeamMat as unknown as THREE.ShaderMaterial
    if (beamShader.uniforms?.uOpacity) {
      beamShader.uniforms.uOpacity.value = 0.16 + nightWeight * 0.22 + fogPct * 0.10
    }
  }
  if (alcatrazBeaconMat) {
    alcatrazBeaconMat.color.set(lightsOn ? '#fef08a' : '#475569')
  }

  if (coastalFogGroup) {
    coastalFogGroup.children.forEach((m) => {
      const mat = (m as THREE.Mesh).material as THREE.MeshBasicMaterial
      mat.opacity = fogPct * 0.46 * (0.4 + dayWeight * 0.6)
      mat.color.copy(fogBaseCol)
    })
  }

  for (const lMat of streetLampMaterials) {
    lMat.color.set(lightsOn && (nightGlow || sunsetWeight > 0.2) ? '#fef08a' : '#78716c')
  }
  for (const v of vehicles) {
    v.headlightMat.color.set(nightGlow ? '#ffffff' : '#cbd5e1')
    v.taillightMat.color.set(nightGlow ? '#ff3322' : '#991b1b')
  }
}

function flyToPreset(presetId: string) {
  const preset = BRIDGE_CAMERA_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.position, preset.target, 1.2)
}

watch(
  () => [
    bridgeStore.timeOfDay,
    bridgeStore.fogDensity,
    bridgeStore.waveIntensity,
    bridgeStore.floodlightsEnabled,
  ],
  () => updateAtmosphere(),
)

watch(
  () => bridgeStore.seagullsEnabled,
  (show) => {
    if (seagullsGroup) {
      seagullsGroup.visible = show
    }
  },
)

watch(
  () => bridgeStore.activePresetId,
  (newId) => {
    if (newId !== 'custom') {
      flyToPreset(newId)
    }
  },
)

onMounted(async () => {
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 2.0
    persp.far = 14000
    persp.updateProjectionMatrix()
  }

  if (sunLightRef.value) {
    const cam = sunLightRef.value.shadow.camera
    cam.left = -1350
    cam.right = 1350
    cam.top = 650
    cam.bottom = -650
    cam.near = 100
    cam.far = 4200
    cam.updateProjectionMatrix()
    sunLightRef.value.shadow.mapSize.set(2048, 2048)
    sunLightRef.value.shadow.bias = -0.0005
    sunLightRef.value.shadow.normalBias = 0.85
  }

  try {
    if (rootGroup.value) {
      rootGroup.value.add(createSkyDome())
      rootGroup.value.add(createOceanWater())
      buildCoastalHeadlands(rootGroup.value)
      buildBayLandmarks(rootGroup.value)
      buildSanFranciscoSkyline(rootGroup.value)
      buildBridgeCablesAndDetails(rootGroup.value)
      buildSeagulls(rootGroup.value)
      buildCoastalFogBank(rootGroup.value)
      await assembleKitModels(rootGroup.value)
      updateAtmosphere()
    }
  } catch (err) {
    loadError.value = err instanceof Error ? err.message : '场景加载失败'
    console.error('[GoldenGateScene] 初始化异常:', err)
  } finally {
    isLoading.value = false
  }
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)

  if (oceanShaderMat) {
    oceanShaderMat.uniforms.uTime.value = elapsed
  }
  for (const v of vessels) {
    v.wakeMat.uniforms.uTime.value = elapsed
  }

  // 塔顶航空信标闪烁
  const pulse = 0.45 + 0.55 * Math.sin(elapsed * 3.1)
  for (const bMat of beaconMaterials) {
    bMat.color.setRGB(
      bridgeStore.floodlightsEnabled ? 1.0 * pulse + 0.25 : 0.35,
      bridgeStore.floodlightsEnabled ? 0.14 * pulse : 0.1,
      0.1,
    )
  }

  // 海岸灯塔探照光束旋转
  if (lighthouseBeamGroup && lighthouseBeamGroup.visible) {
    lighthouseBeamGroup.rotation.y += dt * 0.65
  }

  // 海雾漂移速度随风浪联动
  const windScale = 0.7 + (bridgeStore.waveIntensity / 100) * 1.4
  if (coastalFogGroup) {
    coastalFogGroup.children.forEach((m, idx) => {
      m.position.x = -1100 + ((elapsed * 14 * windScale + idx * 165) % 2200)
    })
  }

  if (bridgeStore.isPaused) return

  // 盘旋海鸥飞行与拍翅动画
  if (bridgeStore.seagullsEnabled) {
    for (const g of seagulls) {
      g.angle += g.speed * dt
      const gx = g.centerX + Math.cos(g.angle) * g.radius
      const gz = g.centerZ + Math.sin(g.angle) * g.radius
      const gy = g.baseY + Math.sin(elapsed * 1.6 + g.flapPhase) * 6.5
      g.group.position.set(gx, gy, gz)
      g.group.rotation.y = -g.angle
      const flap = Math.sin(elapsed * 7.5 + g.flapPhase) * 0.48
      g.leftWing.rotation.z = flap
      g.rightWing.rotation.z = -flap
    }
  }

  // 车流模拟
  const activeCount = Math.max(
    0,
    Math.round((bridgeStore.trafficDensity / 100) * vehicles.length),
  )
  const speedScale = 0.65 + (bridgeStore.trafficDensity / 100) * 0.65
  const spanLength = DECK_HALF_LEN * 2 + 120

  vehicles.forEach((v, idx) => {
    const active = idx < activeCount
    v.group.visible = active
    if (!active) return

    v.progress = (v.progress + v.speed * speedScale * dt) % 1
    const xPos =
      v.direction === 1
        ? -DECK_HALF_LEN - 60 + v.progress * spanLength
        : DECK_HALF_LEN + 60 - v.progress * spanLength
    v.group.position.x = xPos
  })

  // 航船速度受控更新
  const vesselMult = bridgeStore.vesselSpeed / 100
  if (vesselMult > 0) {
    for (const vessel of vessels) {
      vessel.z += vessel.direction * vessel.speed * vesselMult * dt
      if (vessel.z > 1800) vessel.z = -1800
      if (vessel.z < -1800) vessel.z = 1800
      vessel.group.position.z = vessel.z
    }
  }
})

onUnmounted(() => {
  vehicles.length = 0
  vessels.length = 0
  seagulls.length = 0
  beaconMaterials.length = 0
  streetLampMaterials.length = 0
  towerFloodLights.length = 0
  seagullsGroup = null
  lighthouseBeamGroup = null
  lighthouseBeamMat = null
  alcatrazBeaconMat = null
  oceanShaderMat = null
  skyShaderMat = null
  cityWindowMat = null
  coastalFogGroup = null
  sceneFog = null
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
  loadError,
})
</script>

<template>
  <TresPerspectiveCamera
    :position="BRIDGE_CAMERA_PRESETS[0].position"
    :fov="46"
    :near="2"
    :far="14000"
  />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="BRIDGE_CAMERA_PRESETS[0].position"
    :initial-target="BRIDGE_CAMERA_PRESETS[0].target"
    :min-distance="35"
    :max-distance="3800"
    :max-polar-angle="Math.PI * 0.492"
    @user-takeover="bridgeStore.markCustomCamera()"
    @distance-change="(d) => (bridgeStore.cameraDistance = Math.round(d))"
  />

  <TresHemisphereLight ref="hemiLightRef" :intensity="0.95" color="#dbeafe" ground-color="#1e293b" />
  <TresDirectionalLight
    ref="sunLightRef"
    :position="[850, 720, -680]"
    :intensity="2.4"
    color="#fff4e0"
    :cast-shadow="true"
  />

  <TresGroup ref="rootGroup" />
</template>
