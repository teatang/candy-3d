<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import { useBridgeStore } from '@/stores/bridge'
import { BRIDGE_CAMERA_PRESETS } from '@/data/bridgePresets'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 金门大桥实时 3D 场景组件
 * 完整包含：
 * 1. Blender 导入的 Art Deco 阶梯桥塔、六车道钢桁架桥面、汽车与航船模型（Draco + KTX2）
 * 2. 悬索主缆、密集垂直吊索、桥墩防撞围堰与南北锚碇
 * 3. 海湾地形（马林海岬、旧金山半岛）与远处旧金山城市天际线（含夜间亮窗）
 * 4. 自定义海浪着色器与无闪烁船行 V 型浪花尾迹（高出波峰 + polygonOffset + 雾融合）
 * 5. 固定世界空间阴影视锥，切换机位时阴影零闪烁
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

// 关键坐标常量（1 unit = 1m）
const TOWER_X = 640
const DECK_HALF_LEN = 1120
const DECK_Y = 64
const TOWER_TOP_Y = 226
const CABLE_Z = 13.8

// 动态更新引用池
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

const vehicles: TrafficVehicle[] = []
const vessels: BayVessel[] = []
const beaconMaterials: THREE.MeshBasicMaterial[] = []
const streetLampMaterials: THREE.MeshBasicMaterial[] = []
let oceanShaderMat: THREE.ShaderMaterial | null = null
let skyShaderMat: THREE.ShaderMaterial | null = null
let cityWindowMat: THREE.MeshStandardMaterial | null = null
let coastalFogGroup: THREE.Group | null = null
let sceneFog: THREE.FogExp2 | null = null

/**
 * 计算主缆在任意横向坐标 x 处的抛物线悬垂高度
 */
function getCableHeightAtX(x: number): number {
  const absX = Math.abs(x)
  if (absX <= TOWER_X) {
    // 主跨抛物线：塔顶 y=226 垂至跨中 y=70
    const t = absX / TOWER_X
    return 70 + (TOWER_TOP_Y - 70) * t * t
  }
  // 边跨斜拉悬链线：从塔顶 y=226 垂至锚碇 y=66
  const sideLen = DECK_HALF_LEN - TOWER_X
  const u = Math.min(1, (absX - TOWER_X) / sideLen)
  const sag = 10 * u * (1 - u)
  return TOWER_TOP_Y - (TOWER_TOP_Y - 66) * u - sag
}

/**
 * 创建高空天穹渐变着色器（昼夜晨昏动态变化）
 */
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
      uStarIntensity: { value: { value: 0 } as unknown as number },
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

        // 太阳光晕散射
        float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
        sky += uSunColor * pow(sunDot, 14.0) * 0.45;
        sky += uSunColor * smoothstep(0.996, 0.9995, sunDot) * 1.6;

        // 夜晚繁星点缀
        if (uStarIntensity > 0.01 && dir.y > 0.05) {
          vec3 grid = floor(dir * 260.0);
          float s = hash(grid);
          float star = step(0.9965, s) * smoothstep(0.05, 0.35, dir.y);
          sky += vec3(0.85, 0.92, 1.0) * star * uStarIntensity * 1.1;
        }

        gl_FragColor = vec4(sky, 1.0);
      }
    `,
  })
  // 修正 uniform 声明格式
  skyShaderMat.uniforms.uStarIntensity = { value: 0 }
  const mesh = new THREE.Mesh(geo, skyShaderMat)
  mesh.name = 'SkyDome'
  return mesh
}

/**
 * 创建海湾动态水面着色器（含菲涅尔天空反射、阳光闪烁、海雾距离融合）
 */
function createOceanWater(): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(11000, 11000, 140, 140)
  geo.rotateX(-Math.PI / 2)

  oceanShaderMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, -0.5).normalize() },
      uSunColor: { value: new THREE.Color('#fff5d6') },
      uSkyColor: { value: new THREE.Color('#7dd3fc') },
      uDeepColor: { value: new THREE.Color('#082f49') },
      uFogColor: { value: new THREE.Color('#9ec5e0') },
      uFogDensity: { value: 0.00022 },
    },
    vertexShader: `
      uniform float uTime;
      varying vec3 vWorldPos;
      varying float vWaveH;

      void main() {
        vec3 pos = position;
        // 严格限制波高在 +-0.22m 以内，保证船只浪花始终在波峰之上、切换机位零闪烁
        float w1 = sin(pos.x * 0.028 + uTime * 1.35) * cos(pos.z * 0.022 + uTime * 1.05);
        float w2 = sin(pos.x * 0.065 - uTime * 1.85 + pos.z * 0.045);
        float h = (w1 * 0.14 + w2 * 0.08);
        pos.y += h;
        vWaveH = h;
        vec4 wp = modelMatrix * vec4(pos, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform vec3 uSkyColor;
      uniform vec3 uDeepColor;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec3 vWorldPos;
      varying float vWaveH;

      void main() {
        // 解析计算多频水面波纹法线，避免屏幕空间导数在远景闪烁
        vec2 p = vWorldPos.xz;
        float nx = cos(p.x * 0.09 + uTime * 1.7) * 0.06 + cos(p.x * 0.23 - p.y * 0.18 + uTime * 2.3) * 0.045;
        float nz = sin(p.y * 0.11 + uTime * 1.4) * 0.06 + sin(p.x * 0.17 + p.y * 0.27 - uTime * 2.1) * 0.045;
        vec3 N = normalize(vec3(nx, 1.0, nz));
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);

        // 菲涅尔反射混合海天色
        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.6);
        fresnel = clamp(0.08 + fresnel * 0.86, 0.0, 0.92);
        vec3 waterCol = mix(uDeepColor, uSkyColor, fresnel);

        // 波峰微弱亮泽
        waterCol += vec3(0.04, 0.08, 0.09) * smoothstep(0.08, 0.22, vWaveH);

        // 阳光海面镜面光斑
        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), 140.0) * max(L.y * 1.6, 0.05);
        waterCol += uSunColor * spec * 1.35;

        // 指数雾融合（与 Three.js FogExp2 完全一致）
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

/**
 * 创建船行 Kelvin V 型浪花尾迹材质（稳定世界/UV 坐标 + polygonOffset 防闪烁）
 */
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
        // vUv.y = 1.0 为船头，0.0 为尾流末端；vUv.x = 0.5 为中心线
        float along = 1.0 - vUv.y;
        float lateral = abs(vUv.x - 0.5) * 2.0;

        // 典型 Kelvin V 型尾迹展开角（约 19.5°）
        float vArmCenter = 0.06 + along * 0.78;
        float armDist = abs(lateral - vArmCenter);
        float armFoam = exp(-pow(armDist / (0.045 + along * 0.06), 2.0));

        // 船尾螺旋桨中心湍流白沫
        float centerFoam = exp(-pow(lateral / (0.11 + along * 0.14), 2.0)) * 0.72;

        // 确定性流动涟漪（基于 UV 而不依赖易抖动的屏幕导数）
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

/**
 * 构建马林海岬（北岸）与旧金山半岛（南岸）海岸山丘地形
 */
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

      // 靠近桥台与海岸边缘平滑降至海平面以下
      const edgeFade = isNorth
        ? THREE.MathUtils.smoothstep(-wx, 960, 1320)
        : THREE.MathUtils.smoothstep(wx, 960, 1320)

      const ridge =
        Math.sin(wx * 0.0028) * Math.cos(wz * 0.0024) * 95 +
        Math.sin(wx * 0.0065 + wz * 0.0052) * 44 +
        Math.cos(wz * 0.011) * 18

      const baseElev = isNorth ? 145 : 88
      let y = (baseElev + ridge) * edgeFade - 14 * (1 - edgeFade)

      // 为桥面引桥留出平坦通道（|z| < 42）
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
 * 生成旧金山远景天际线（含夜间自发光窗户纹理、泛美金字塔与 Salesforce 大厦轮廓）
 */
function buildSanFranciscoSkyline(parent: THREE.Group) {
  const skylineGroup = new THREE.Group()
  skylineGroup.name = 'SanFranciscoSkyline'

  // 程序化大楼玻璃窗发光贴图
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

  // 城市陆地基座
  const baseIsland = new THREE.Mesh(
    new THREE.BoxGeometry(2600, 32, 2200),
    new THREE.MeshStandardMaterial({ color: '#27303f', roughness: 0.92 }),
  )
  baseIsland.position.set(2450, 8, 1700)
  skylineGroup.add(baseIsland)

  // 泛美金字塔标志性尖塔
  const pyramid = new THREE.Mesh(new THREE.ConeGeometry(46, 290, 4), cityWindowMat)
  pyramid.rotation.y = Math.PI / 4
  pyramid.position.set(2240, 165, 1650)
  skylineGroup.add(pyramid)

  // Salesforce 椭圆摩天高塔
  const salesforce = new THREE.Mesh(new THREE.CylinderGeometry(32, 42, 345, 20), cityWindowMat)
  salesforce.position.set(2480, 192, 1820)
  skylineGroup.add(salesforce)

  // 周边 54 座梯度摩天大楼集群
  const boxGeo = new THREE.BoxGeometry(1, 1, 1)
  const inst = new THREE.InstancedMesh(boxGeo, cityWindowMat, 54)
  const dummy = new THREE.Object3D()
  for (let i = 0; i < 54; i++) {
    const angle = (i / 54) * Math.PI * 2 + (i % 5) * 0.3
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
 * 构建主缆、密集吊索、桥面灯柱、塔顶航标与南北锚碇
 */
function buildBridgeCablesAndDetails(parent: THREE.Group) {
  const cableMat = new THREE.MeshStandardMaterial({
    color: '#c83b2b',
    roughness: 0.42,
    metalness: 0.45,
  })
  const concreteMat = new THREE.MeshStandardMaterial({
    color: '#888c92',
    roughness: 0.88,
    metalness: 0.04,
  })

  // 1. 南北主缆（粗壮管径 1.48m，确保远景视图中轮廓清晰锐利）
  for (const zSign of [-1, 1]) {
    const pts: THREE.Vector3[] = []
    const steps = 120
    for (let i = 0; i <= steps; i++) {
      const x = -DECK_HALF_LEN + (i / steps) * (DECK_HALF_LEN * 2)
      pts.push(new THREE.Vector3(x, getCableHeightAtX(x), zSign * CABLE_Z))
    }
    const curve = new THREE.CatmullRomCurve3(pts)
    const tubeGeo = new THREE.TubeGeometry(curve, 140, 1.48, 10, false)
    const cableMesh = new THREE.Mesh(tubeGeo, cableMat)
    cableMesh.castShadow = true
    cableMesh.name = zSign > 0 ? 'MainCableSouth' : 'MainCableNorth'
    parent.add(cableMesh)
  }

  // 2. 垂直吊索（使用单次 InstancedMesh 绘制 216 根，保证性能与清晰度）
  const ropeCoords: Array<{ x: number; z: number; h: number }> = []
  for (let x = -DECK_HALF_LEN + 40; x <= DECK_HALF_LEN - 40; x += 20) {
    if (Math.abs(Math.abs(x) - TOWER_X) < 18) continue
    const topY = getCableHeightAtX(x)
    const h = topY - DECK_Y
    if (h > 2.5) {
      ropeCoords.push({ x, z: -CABLE_Z, h })
      ropeCoords.push({ x, z: CABLE_Z, h })
    }
  }
  const ropeGeo = new THREE.CylinderGeometry(0.32, 0.32, 1, 6)
  const ropeInst = new THREE.InstancedMesh(ropeGeo, cableMat, ropeCoords.length)
  const dummy = new THREE.Object3D()
  ropeCoords.forEach((rc, idx) => {
    dummy.position.set(rc.x, DECK_Y + rc.h * 0.5, rc.z)
    dummy.scale.set(1, rc.h, 1)
    dummy.updateMatrix()
    ropeInst.setMatrixAt(idx, dummy.matrix)
  })
  ropeInst.instanceMatrix.needsUpdate = true
  ropeInst.castShadow = true
  ropeInst.name = 'SuspenderRopes'
  parent.add(ropeInst)

  // 3. 南北锚碇房屋与引桥连接台
  for (const xSign of [-1, 1]) {
    const anch = new THREE.Mesh(new THREE.BoxGeometry(72, 74, 44), concreteMat)
    anch.position.set(xSign * (DECK_HALF_LEN + 34), 34, 0)
    anch.castShadow = true
    anch.receiveShadow = true
    parent.add(anch)

    // 延伸引桥公路接入两岸山体
    const approach = new THREE.Mesh(new THREE.BoxGeometry(360, 8, 26), concreteMat)
    approach.position.set(xSign * (DECK_HALF_LEN + 240), DECK_Y - 3, 0)
    approach.receiveShadow = true
    parent.add(approach)
  }

  // 4. 桥塔航空红色信标与桥面路灯发光体
  const beaconGeo = new THREE.SphereGeometry(2.1, 12, 12)
  for (const tx of [-TOWER_X, TOWER_X]) {
    for (const tz of [-CABLE_Z, CABLE_Z]) {
      const bMat = new THREE.MeshBasicMaterial({ color: '#ff3b30' })
      beaconMaterials.push(bMat)
      const beacon = new THREE.Mesh(beaconGeo, bMat)
      beacon.position.set(tx, 231.5, tz)
      parent.add(beacon)
    }
  }

  const lampGeo = new THREE.SphereGeometry(0.85, 8, 8)
  const lampMat = new THREE.MeshBasicMaterial({ color: '#fde68a' })
  streetLampMaterials.push(lampMat)
  const lampPositions: Array<[number, number]> = []
  for (let x = -DECK_HALF_LEN + 20; x <= DECK_HALF_LEN - 20; x += 60) {
    lampPositions.push([x, -10.8], [x, 10.8])
  }
  const lampInst = new THREE.InstancedMesh(lampGeo, lampMat, lampPositions.length)
  lampPositions.forEach(([lx, lz], i) => {
    dummy.position.set(lx, DECK_Y + 7.2, lz)
    dummy.scale.set(1, 1, 1)
    dummy.updateMatrix()
    lampInst.setMatrixAt(i, dummy.matrix)
  })
  lampInst.instanceMatrix.needsUpdate = true
  parent.add(lampInst)
}

/**
 * 构建海峡漂浮海雾薄纱层（Karl the Fog）
 */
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

/**
 * 从 Blender 导出的 golden-gate-kit.glb 组装桥塔、实例化桥面、车辆与船只
 */
async function assembleKitModels(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/golden-gate-kit.glb', renderer ?? undefined)
  const kit = gltf.scene

  // 1. 放置南北两座桥塔（Blender X 沿桥，Y 桥宽 -> glTF -Z，Z 高 -> glTF Y）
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

  // 2. 将 GG_DeckSection 转换为 InstancedMesh 沿 2240m 铺设（56 段 = 仅数个 DrawCall）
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

    // 按材质合并为实例化渲染以大幅提升帧率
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

  // 3. 实例化 54 辆过桥车辆（轿车/巴士/卡车）与车灯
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
    const model = proto.clone(true)
    vGroup.add(model)

    const headMat = new THREE.MeshBasicMaterial({ color: '#fff9d6' })
    const tailMat = new THREE.MeshBasicMaterial({ color: '#ff2d20' })
    const isLarge = proto === busProto || proto === truckProto
    const halfLen = isLarge ? 5.6 : 2.25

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

  // 4. 放置穿梭海湾的货轮与帆船（自带无闪烁 V 型尾迹浪花）
  const cargoProto = kit.getObjectByName('GG_CargoShip')
  const sailProto = kit.getObjectByName('GG_Sailboat')

  const vesselConfigs = [
    { proto: cargoProto, x: -160, z: -450, dir: 1 as const, speed: 22, wakeW: 92, wakeL: 340 },
    { proto: cargoProto, x: 260, z: 580, dir: -1 as const, speed: 18, wakeW: 86, wakeL: 320 },
    { proto: sailProto, x: -340, z: 180, dir: 1 as const, speed: 13, wakeW: 26, wakeL: 110 },
    { proto: sailProto, x: 95, z: -220, dir: -1 as const, speed: 15, wakeW: 26, wakeL: 110 },
    { proto: sailProto, x: 420, z: -640, dir: 1 as const, speed: 12, wakeW: 24, wakeL: 100 },
  ]

  for (const cfg of vesselConfigs) {
    if (!cfg.proto) continue
    const vGroup = new THREE.Group()
    const shipModel = cfg.proto.clone(true)
    // 船头原沿 +X 方向，绕 Y 旋转 -PI/2 使其沿 +Z 方向航行穿过桥底
    shipModel.rotation.y = -Math.PI / 2
    shipModel.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true
        o.receiveShadow = true
      }
    })
    vGroup.add(shipModel)

    // 浪花网格严格置于海浪波峰之上（y = 0.56），彻底防止切换视角时与海面 Z-Fighting 闪烁
    const wakeMat = createWakeMaterial()
    const wakeGeo = new THREE.PlaneGeometry(cfg.wakeW, cfg.wakeL)
    wakeGeo.rotateX(-Math.PI / 2)
    const wakeMesh = new THREE.Mesh(wakeGeo, wakeMat)
    wakeMesh.position.set(0, 0.56, -cfg.wakeL * 0.43)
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

/**
 * 根据时间（0..24h）与雾效百分比更新天空、光照、海雾、城市夜灯及车灯
 */
function updateAtmosphere() {
  const hour = bridgeStore.timeOfDay
  const fogPct = bridgeStore.fogDensity / 100

  // 太阳位置弧线（6:00 日出，12:30 最高，18:45 日落）
  const sunAngle = ((hour - 6) / 24) * Math.PI * 2
  const sunElev = Math.sin(sunAngle)
  const sunAzimuth = Math.cos(sunAngle)
  const sunDir = new THREE.Vector3(sunAzimuth * 0.65, sunElev, -0.55).normalize()

  const dayWeight = THREE.MathUtils.clamp((sunElev + 0.12) / 0.72, 0, 1)
  const sunsetWeight = Math.exp(-Math.pow((sunElev - 0.08) / 0.19, 2))
  const nightWeight = 1 - dayWeight

  // 天空颜色插值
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

  // 海雾颜色混合，使远景桥体轮廓在雾中依然具有清晰对比度
  const fogBaseCol = horizonCol.clone().lerp(new THREE.Color('#cbd5e1'), dayWeight * 0.35)
  // 控制最大雾浓度，确保远景机位仍可看清标志性国际橙桥塔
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
    // 夜间保留柔和月光角度以维持桥塔立体阴影不突变闪烁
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

  if (cityWindowMat) {
    cityWindowMat.emissiveIntensity = 0.15 + nightWeight * 1.45 + sunsetWeight * 0.55
  }

  if (coastalFogGroup) {
    coastalFogGroup.children.forEach((m) => {
      const mat = (m as THREE.Mesh).material as THREE.MeshBasicMaterial
      mat.opacity = fogPct * 0.46 * (0.4 + dayWeight * 0.6)
      mat.color.copy(fogBaseCol)
    })
  }

  // 路灯与车辆夜间照明强度
  const nightGlow = nightWeight > 0.35 || fogPct > 0.55
  for (const lMat of streetLampMaterials) {
    lMat.color.set(nightGlow ? '#fef08a' : '#78716c')
  }
  for (const v of vehicles) {
    v.headlightMat.color.set(nightGlow ? '#ffffff' : '#cbd5e1')
    v.taillightMat.color.set(nightGlow ? '#ff3322' : '#991b1b')
  }
}

/**
 * 响应机位预设切换（通过 GSAP 平滑飞行）
 */
function flyToPreset(presetId: string) {
  const preset = BRIDGE_CAMERA_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.position, preset.target, 1.2)
}

watch(
  () => [bridgeStore.timeOfDay, bridgeStore.fogDensity],
  () => updateAtmosphere(),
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
  // 配置相机远近裁剪面以彻底避免大跨度海湾场景 Z-Fighting
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 2.0
    persp.far = 14000
    persp.updateProjectionMatrix()
  }

  // 配置固定阴影视锥，切换机位时阴影绝对稳定不闪烁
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
      buildSanFranciscoSkyline(rootGroup.value)
      buildBridgeCablesAndDetails(rootGroup.value)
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

  // 更新海浪和浪花时间（即使暂停车辆，海面微澜仍保留自然呼吸感）
  if (oceanShaderMat) {
    oceanShaderMat.uniforms.uTime.value = elapsed
  }
  for (const v of vessels) {
    v.wakeMat.uniforms.uTime.value = elapsed
  }

  // 塔顶航空信标周期性闪烁
  const pulse = 0.45 + 0.55 * Math.sin(elapsed * 3.1)
  for (const bMat of beaconMaterials) {
    bMat.color.setRGB(1.0 * pulse + 0.25, 0.14 * pulse, 0.1 * pulse)
  }

  // 海雾随海风缓缓飘过桥跨
  if (coastalFogGroup) {
    coastalFogGroup.children.forEach((m, idx) => {
      m.position.x = -1100 + (((elapsed * 14 + idx * 165) % 2200))
    })
  }

  if (bridgeStore.isPaused) return

  // 更新桥面穿梭车流（受车流密度滑块实时控制数量与速度）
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

  // 更新海湾航行船只位置
  for (const vessel of vessels) {
    vessel.z += vessel.direction * vessel.speed * dt
    if (vessel.z > 1800) vessel.z = -1800
    if (vessel.z < -1800) vessel.z = 1800
    vessel.group.position.z = vessel.z
  }
})

onUnmounted(() => {
  vehicles.length = 0
  vessels.length = 0
  beaconMaterials.length = 0
  streetLampMaterials.length = 0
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
