<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import gsap from 'gsap'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import {
  CELESTIAL_BODIES,
  type CelestialBodyData,
  type SolarViewMode,
} from '@/data/solarSystemData'
import { useSolarStore } from '@/stores/solar'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

export interface ProjectedLabel {
  id: string
  name: string
  enName: string
  category: CelestialBodyData['category']
  color: string
  x: number
  y: number
  visible: boolean
}

const emit = defineEmits<{
  labelsUpdate: [labels: ProjectedLabel[]]
}>()

const solarStore = useSolarStore()
const { renderer, camera, sizes } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const isLoading = ref(true)

interface BodyRuntime {
  data: CelestialBodyData
  orbitInclinationGroup: THREE.Group
  positionGroup: THREE.Group
  tiltGroup: THREE.Group
  spinMesh: THREE.Mesh
  cloudMesh?: THREE.Mesh
  orbitLine?: THREE.LineLoop
  angle: number
  worldPos: THREE.Vector3
}

/** 火星与木星之间主小行星带单颗小行星轨道与自转状态 */
interface AsteroidInstanceState {
  meshIndex: number
  instanceIndex: number
  radius: number
  angle: number
  yOffset: number
  orbitSpeed: number
  rotX: number
  rotY: number
  rotZ: number
  spinX: number
  spinY: number
  spinZ: number
  sx: number
  sy: number
  sz: number
}

const bodyMap = new Map<string, BodyRuntime>()
const clickableObjects: THREE.Object3D[] = []
const shaderTimeTargets: THREE.ShaderMaterial[] = []
const asteroidBeltMeshes: THREE.InstancedMesh[] = []
const asteroidStates: AsteroidInstanceState[] = []
let asteroidBeltGroup: THREE.Group | null = null
let asteroidGuideGroup: THREE.Group | null = null
const asteroidDummy = new THREE.Object3D()

let earthSurfaceMat: THREE.ShaderMaterial | null = null
let earthCloudMat: THREE.ShaderMaterial | null = null
let saturnRingMat: THREE.ShaderMaterial | null = null

let offsetTween: gsap.core.Tween | null = null
const prevTrackedWorldPos = new THREE.Vector3()
let hasPrevTrackedPos = false

const tmpVec = new THREE.Vector3()
const tmpSunVec = new THREE.Vector3(0, 0, 0)
const raycaster = new THREE.Raycaster()
const pointerNdc = new THREE.Vector2()
let pointerDownPos = { x: 0, y: 0 }

/**
 * 构建深空星海背景粒子（双层星等色彩分布）
 */
function buildStarfield(parent: THREE.Group) {
  const count = 3200
  const positions = new Float32Array(count * 3)
  const colors = new Float32Array(count * 3)
  const starPalette = [
    new THREE.Color('#ffffff'),
    new THREE.Color('#cfe8ff'),
    new THREE.Color('#ffe9c4'),
    new THREE.Color('#d8b4fe'),
  ]

  for (let i = 0; i < count; i++) {
    const r = 720 + Math.random() * 1500
    const theta = Math.random() * Math.PI * 2
    const phi = Math.acos(2 * Math.random() - 1)
    positions[i * 3] = r * Math.sin(phi) * Math.cos(theta)
    positions[i * 3 + 1] = r * Math.cos(phi)
    positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta)
    const c = starPalette[i % starPalette.length]
    const bright = 0.48 + Math.random() * 0.52
    colors[i * 3] = c.r * bright
    colors[i * 3 + 1] = c.g * bright
    colors[i * 3 + 2] = c.b * bright
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))

  const mat = new THREE.PointsMaterial({
    size: 2.1,
    vertexColors: true,
    transparent: true,
    opacity: 0.92,
    sizeAttenuation: true,
    depthWrite: false,
  })
  const points = new THREE.Points(geo, mat)
  points.name = 'DeepSpaceStars'
  parent.add(points)
}

/**
 * 创建通用行星大气瑞利散射边缘光晕着色器
 */
function createAtmosphereRimMaterial(colorHex: string, strength = 0.42, power = 3.4) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uColor: { value: new THREE.Color(colorHex) },
      uStrength: { value: strength },
      uPower: { value: power },
      uSunPos: { value: new THREE.Vector3(0, 0, 0) },
    },
    vertexShader: `
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uStrength;
      uniform float uPower;
      uniform vec3 uSunPos;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vec3 N = normalize(vNormalW);
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunPos - vWorldPos);
        float rim = pow(clamp(dot(-N, V), 0.0, 1.0), uPower);
        float sunSide = 0.35 + 0.65 * smoothstep(-0.35, 0.55, dot(-N, L));
        gl_FragColor = vec4(uColor, rim * uStrength * sunSide);
      }
    `,
  })
}

/**
 * 构建太阳动态光球着色器 + 双层日冕辉光外壳
 */
function createSunMaterials(sunTex?: THREE.Texture) {
  const surfaceMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uTex: { value: sunTex ?? null },
      uHasTex: { value: sunTex ? 1.0 : 0.0 },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform sampler2D uTex;
      uniform float uHasTex;
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;

      void main() {
        vec2 uv1 = vUv + vec2(uTime * 0.010, sin(vUv.y * 12.0 + uTime * 0.42) * 0.006);
        vec2 uv2 = vUv - vec2(uTime * 0.007, cos(vUv.x * 14.0 - uTime * 0.32) * 0.006);
        vec3 texCol = uHasTex > 0.5
          ? mix(texture2D(uTex, uv1).rgb, texture2D(uTex, uv2).rgb, 0.48)
          : vec3(1.0, 0.65, 0.15);

        vec3 V = normalize(cameraPosition - vWorldPos);
        float ndotv = max(dot(normalize(vNormalW), V), 0.0);
        vec3 coreBoost = texCol * (1.28 + 0.38 * ndotv);
        vec3 coronaRim = vec3(1.0, 0.42, 0.08) * pow(1.0 - ndotv, 2.0) * 1.05;
        gl_FragColor = vec4(coreBoost + coronaRim, 1.0);
      }
    `,
  })
  shaderTimeTargets.push(surfaceMat)

  const glowMatInner = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    vertexShader: `
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vec3 V = normalize(cameraPosition - vWorldPos);
        float rim = pow(clamp(dot(-normalize(vNormalW), V), 0.0, 1.0), 2.5);
        gl_FragColor = vec4(1.0, 0.58, 0.18, rim * 0.62);
      }
    `,
  })

  const glowMatOuter = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    vertexShader: `
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vec3 V = normalize(cameraPosition - vWorldPos);
        float rim = pow(clamp(dot(-normalize(vNormalW), V), 0.0, 1.0), 4.5);
        gl_FragColor = vec4(1.0, 0.38, 0.10, rim * 0.34);
      }
    `,
  })

  return { surfaceMat, glowMatInner, glowMatOuter }
}

/**
 * 构建地球昼夜双贴图、切线空间地形法线（大洋/平原/山脉立体阴影）、粗糙度高光与云层大气着色器
 */
function createEarthMaterials(
  dayTex?: THREE.Texture,
  nightTex?: THREE.Texture,
  cloudTex?: THREE.Texture,
  normalTex?: THREE.Texture,
  roughTex?: THREE.Texture,
) {
  earthSurfaceMat = new THREE.ShaderMaterial({
    uniforms: {
      uDayTex: { value: dayTex ?? null },
      uNightTex: { value: nightTex ?? null },
      uNormalTex: { value: normalTex ?? null },
      uRoughTex: { value: roughTex ?? null },
      uHasNormal: { value: normalTex ? 1.0 : 0.0 },
      uHasRough: { value: roughTex ? 1.0 : 0.0 },
      uSunPos: { value: new THREE.Vector3(0, 0, 0) },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform sampler2D uDayTex;
      uniform sampler2D uNightTex;
      uniform sampler2D uNormalTex;
      uniform sampler2D uRoughTex;
      uniform float uHasNormal;
      uniform float uHasRough;
      uniform vec3 uSunPos;
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;

      void main() {
        vec3 baseN = normalize(vNormalW);
        vec3 L = normalize(uSunPos - vWorldPos);
        vec3 V = normalize(cameraPosition - vWorldPos);

        // 从切线空间法线贴图解码精确山脉/平原/海岸法线（大洋区域保持完全平滑）
        vec3 N = baseN;
        if (uHasNormal > 0.5) {
          vec3 mapN = texture2D(uNormalTex, vUv).xyz * 2.0 - 1.0;
          mapN.xy *= 1.85;
          vec3 upRef = abs(baseN.y) < 0.995 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
          vec3 T = normalize(cross(upRef, baseN));
          vec3 B = cross(baseN, T);
          N = normalize(T * mapN.x + B * mapN.y + baseN * mapN.z);
        }

        float rough = uHasRough > 0.5 ? texture2D(uRoughTex, vUv).r : 0.65;
        float ndotl = dot(N, L);
        float baseNdotL = dot(baseN, L);
        float dayBlend = smoothstep(-0.11, 0.16, baseNdotL);
        float twilight = exp(-pow(baseNdotL / 0.13, 2.0));

        vec3 rawDay = texture2D(uDayTex, vUv).rgb;
        vec3 dayCol = rawDay * (0.14 + 0.98 * max(ndotl, 0.0));

        // 海洋低粗糙度镜面太阳反光（山脉与平原呈哑光漫反射）
        float oceanSpecMask = 1.0 - smoothstep(0.18, 0.45, rough);
        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), 68.0) * oceanSpecMask * max(baseNdotL, 0.0);
        dayCol += vec3(0.72, 0.86, 1.0) * spec * 0.62;

        // 有机夜光城市集群
        vec3 nightLights = texture2D(uNightTex, vUv).rgb;
        vec3 nightCol = rawDay * 0.04 + nightLights * 1.55;

        vec3 col = mix(nightCol, dayCol, dayBlend);
        col += vec3(0.98, 0.44, 0.15) * twilight * 0.24;

        // 蔚蓝瑞利大气边缘散射
        float rim = pow(1.0 - max(dot(baseN, V), 0.0), 3.3);
        col += vec3(0.28, 0.66, 1.0) * rim * (0.20 + 0.62 * smoothstep(-0.2, 0.5, baseNdotL));

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  })

  earthCloudMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uCloudTex: { value: cloudTex ?? null },
      uSunPos: { value: new THREE.Vector3(0, 0, 0) },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vNormalW = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform sampler2D uCloudTex;
      uniform vec3 uSunPos;
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;

      void main() {
        vec4 tex = texture2D(uCloudTex, vUv);
        float alpha = tex.a * 0.86;
        if (alpha < 0.02) discard;

        vec3 N = normalize(vNormalW);
        vec3 L = normalize(uSunPos - vWorldPos);
        float ndotl = dot(N, L);
        float lit = smoothstep(-0.18, 0.34, ndotl);
        vec3 twilightTint = vec3(1.0, 0.56, 0.30) * exp(-pow(ndotl / 0.15, 2.0)) * 0.36;
        vec3 col = mix(vec3(0.05, 0.07, 0.12), vec3(0.99, 0.99, 1.0), lit) + twilightTint;

        gl_FragColor = vec4(col, alpha * (0.34 + 0.66 * lit));
      }
    `,
  })

  const atmosGlowMat = createAtmosphereRimMaterial('#45a6ff', 0.65, 3.6)

  return { earthSurfaceMat, earthCloudMat, atmosGlowMat }
}

/**
 * 构建带径向 UV 映射的土星环几何体与本体投影着色器
 */
function createSaturnRingMesh(
  innerR: number,
  outerR: number,
  ringTex?: THREE.Texture,
  planetRadius = 4.6,
): THREE.Mesh {
  const geo = new THREE.RingGeometry(innerR, outerR, 160, 2)
  geo.rotateX(-Math.PI / 2)
  const pos = geo.attributes.position
  const uv = geo.attributes.uv
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i)
    const z = pos.getZ(i)
    const r = Math.sqrt(x * x + z * z)
    const u = THREE.MathUtils.clamp((r - innerR) / (outerR - innerR), 0, 1)
    uv.setXY(i, u, 0.5)
  }

  saturnRingMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: {
      uRingTex: { value: ringTex ?? null },
      uSunPos: { value: new THREE.Vector3(0, 0, 0) },
      uPlanetPos: { value: new THREE.Vector3(0, 0, 0) },
      uPlanetRadius: { value: planetRadius },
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
      uniform sampler2D uRingTex;
      uniform vec3 uSunPos;
      uniform vec3 uPlanetPos;
      uniform float uPlanetRadius;
      varying vec2 vUv;
      varying vec3 vWorldPos;

      void main() {
        vec4 tex = texture2D(uRingTex, vUv);
        if (tex.a < 0.02) discard;

        vec3 toSun = normalize(uSunPos - vWorldPos);
        vec3 oc = vWorldPos - uPlanetPos;
        float b = dot(oc, toSun);
        float c = dot(oc, oc) - uPlanetRadius * uPlanetRadius;
        float shadow = 1.0;
        if (b < 0.0) {
          float disc = b * b - c;
          if (disc > 0.0) {
            shadow = 0.12;
          }
        }
        gl_FragColor = vec4(tex.rgb * (0.28 + 0.86 * shadow), tex.a);
      }
    `,
  })

  const ringMesh = new THREE.Mesh(geo, saturnRingMat)
  ringMesh.name = 'SaturnRingSystem'
  return ringMesh
}

/**
 * 构建闭合圆形轨道线
 */
function createOrbitLine(radius: number, color: string, isMoon: boolean, opacity?: number): THREE.LineLoop {
  const segments = isMoon ? 84 : 180
  const pts: THREE.Vector3[] = []
  for (let i = 0; i < segments; i++) {
    const a = (i / segments) * Math.PI * 2
    pts.push(new THREE.Vector3(Math.cos(a) * radius, 0, Math.sin(a) * radius))
  }
  const geo = new THREE.BufferGeometry().setFromPoints(pts)
  const mat = new THREE.LineBasicMaterial({
    color,
    transparent: true,
    opacity: opacity ?? (isMoon ? 0.28 : 0.34),
    depthWrite: false,
  })
  return new THREE.LineLoop(geo, mat)
}

/**
 * 构建火星与木星轨道之间的「主小行星带」(2,100 颗不规则 3D 岩石小行星 InstancedMesh)
 * 分布范围：r = 69.5 ~ 80.5（火星 r=62 与木星 r=88 之间）
 */
function buildMainAsteroidBelt(parent: THREE.Group, asteroidGeos: THREE.BufferGeometry[]) {
  if (asteroidGeos.length === 0) return

  asteroidBeltGroup = new THREE.Group()
  asteroidBeltGroup.name = 'MainAsteroidBelt'
  asteroidBeltGroup.visible = solarStore.showAsteroidBelt
  parent.add(asteroidBeltGroup)

  // 小行星带内外边界参考细线
  asteroidGuideGroup = new THREE.Group()
  asteroidGuideGroup.visible = solarStore.showOrbits && solarStore.showAsteroidBelt
  const innerGuide = createOrbitLine(69.5, '#78716c', false, 0.16)
  const outerGuide = createOrbitLine(80.5, '#78716c', false, 0.16)
  asteroidGuideGroup.add(innerGuide, outerGuide)
  parent.add(asteroidGuideGroup)

  const rockMat = new THREE.MeshStandardMaterial({
    color: '#ffffff',
    roughness: 0.92,
    metalness: 0.09,
    flatShading: true,
  })

  const perMeshCount = 700 // 3 种原型各 700 颗 = 2,100 颗小行星
  const cCarbon = new THREE.Color('#6b6560')
  const cSilicate = new THREE.Color('#a89784')
  const cMetallic = new THREE.Color('#8d97a5')
  const tmpCol = new THREE.Color()

  for (let mIdx = 0; mIdx < 3; mIdx++) {
    const geo = asteroidGeos[mIdx % asteroidGeos.length]
    const inst = new THREE.InstancedMesh(geo, rockMat, perMeshCount)
    inst.name = `AsteroidBeltSwarm_${mIdx}`
    inst.frustumCulled = false

    for (let i = 0; i < perMeshCount; i++) {
      // 略微模拟柯克伍德共振缝的径向集中分布（70.0 ~ 80.2）
      let r = 70.0 + Math.random() * 10.2
      if (Math.abs(r - 74.2) < 0.45 && Math.random() < 0.65) {
        r += r < 74.2 ? -0.9 : 0.9
      }

      const angle = Math.random() * Math.PI * 2
      const yOffset = (Math.random() - 0.5) * (Math.random() < 0.75 ? 2.4 : 4.8)
      // 开普勒式差速公转（介于火星 0.16 与木星 0.09 之间）
      const orbitSpeed = 0.105 + (1 - (r - 70.0) / 10.2) * 0.035

      const isLargeBoulder = i % 24 === 0
      const baseScale = isLargeBoulder
        ? 0.28 + Math.random() * 0.24
        : 0.075 + Math.pow(Math.random(), 1.8) * 0.21

      const sx = baseScale * (0.75 + Math.random() * 0.55)
      const sy = baseScale * (0.65 + Math.random() * 0.5)
      const sz = baseScale * (0.75 + Math.random() * 0.55)

      const state: AsteroidInstanceState = {
        meshIndex: mIdx,
        instanceIndex: i,
        radius: r,
        angle,
        yOffset,
        orbitSpeed,
        rotX: Math.random() * Math.PI * 2,
        rotY: Math.random() * Math.PI * 2,
        rotZ: Math.random() * Math.PI * 2,
        spinX: (Math.random() - 0.5) * 1.4,
        spinY: (Math.random() - 0.5) * 1.4,
        spinZ: (Math.random() - 0.5) * 1.4,
        sx,
        sy,
        sz,
      }
      asteroidStates.push(state)

      // 混合 C 型碳质、S 型硅酸盐、M 型金属小行星色调
      const typeRoll = Math.random()
      if (typeRoll < 0.55) {
        tmpCol.copy(cCarbon).offsetHSL(0, 0, (Math.random() - 0.5) * 0.08)
      } else if (typeRoll < 0.88) {
        tmpCol.copy(cSilicate).offsetHSL(0, 0, (Math.random() - 0.5) * 0.08)
      } else {
        tmpCol.copy(cMetallic).offsetHSL(0, 0, (Math.random() - 0.5) * 0.06)
      }
      inst.setColorAt(i, tmpCol)

      asteroidDummy.position.set(Math.cos(angle) * r, yOffset, Math.sin(angle) * r)
      asteroidDummy.rotation.set(state.rotX, state.rotY, state.rotZ)
      asteroidDummy.scale.set(sx, sy, sz)
      asteroidDummy.updateMatrix()
      inst.setMatrixAt(i, asteroidDummy.matrix)
    }

    inst.instanceMatrix.needsUpdate = true
    if (inst.instanceColor) inst.instanceColor.needsUpdate = true
    asteroidBeltGroup.add(inst)
    asteroidBeltMeshes.push(inst)
  }
}

/**
 * 组装太阳、八大行星、矮行星谷神星、主小行星带及卫星系统
 */
async function buildSolarSystem(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/solar-kit.glb', renderer ?? undefined)
  const textures: Record<string, THREE.Texture> = {}
  const asteroidGeos: THREE.BufferGeometry[] = []

  const maxAniso = renderer && 'capabilities' in renderer ? Math.min(4, renderer.capabilities.getMaxAnisotropy()) : 1
  gltf.scene.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    if (mesh.isMesh && mesh.name.startsWith('Swatch_')) {
      const key = mesh.name.replace('Swatch_', '')
      const mat = mesh.material as THREE.MeshStandardMaterial
      if (mat?.map) {
        if (key.endsWith('Normal') || key.endsWith('Rough')) {
          mat.map.colorSpace = THREE.NoColorSpace
        }
        mat.map.wrapS = key === 'SaturnRing' ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping
        mat.map.wrapT = THREE.ClampToEdgeWrapping
        mat.map.anisotropy = maxAniso
        mat.map.needsUpdate = true
        textures[key] = mat.map
      }
    } else if (mesh.isMesh && mesh.name.startsWith('Asteroid')) {
      asteroidGeos.push(mesh.geometry)
    }
  })

  buildStarfield(parent)
  buildMainAsteroidBelt(parent, asteroidGeos)

  // 超高细分球体网格（128x96 行星 / 72x54 卫星）确保近景细节机位边缘圆润且法线光照细腻
  const planetSphereGeo = new THREE.SphereGeometry(1, 128, 96)
  const moonSphereGeo = new THREE.SphereGeometry(1, 72, 54)

  // 行星级微弱大气散射外壳配置
  const atmosphereConfigs: Record<string, { color: string; strength: number; scale: number }> = {
    venus: { color: '#fbbf24', strength: 0.36, scale: 1.045 },
    mars: { color: '#fb923c', strength: 0.28, scale: 1.04 },
    jupiter: { color: '#fed7aa', strength: 0.25, scale: 1.032 },
    saturn: { color: '#fef08a', strength: 0.22, scale: 1.032 },
    uranus: { color: '#67e8f9', strength: 0.38, scale: 1.045 },
    neptune: { color: '#60a5fa', strength: 0.44, scale: 1.048 },
    titan: { color: '#f59e0b', strength: 0.54, scale: 1.07 },
  }

  const ordered = [
    ...CELESTIAL_BODIES.filter((b) => b.category !== 'moon'),
    ...CELESTIAL_BODIES.filter((b) => b.category === 'moon'),
  ]

  for (const data of ordered) {
    const orbitIncGroup = new THREE.Group()
    orbitIncGroup.name = `OrbitInc_${data.id}`
    orbitIncGroup.rotation.z = THREE.MathUtils.degToRad(data.orbitInclinationDeg)

    let hostGroup: THREE.Group = parent
    if (data.parentId) {
      const parentRuntime = bodyMap.get(data.parentId)
      if (parentRuntime) {
        hostGroup =
          data.parentId === 'uranus' ? parentRuntime.tiltGroup : parentRuntime.positionGroup
      }
    }
    hostGroup.add(orbitIncGroup)

    let orbitLine: THREE.LineLoop | undefined
    if (data.orbitRadius > 0) {
      orbitLine = createOrbitLine(data.orbitRadius, data.color, data.category === 'moon')
      orbitLine.visible = solarStore.showOrbits
      orbitIncGroup.add(orbitLine)
    }

    const posGroup = new THREE.Group()
    posGroup.name = `Pos_${data.id}`
    posGroup.position.set(
      Math.cos(data.initialAngle) * data.orbitRadius,
      0,
      Math.sin(data.initialAngle) * data.orbitRadius,
    )
    orbitIncGroup.add(posGroup)

    const tiltGroup = new THREE.Group()
    tiltGroup.name = `Tilt_${data.id}`
    tiltGroup.rotation.z = THREE.MathUtils.degToRad(data.axialTiltDeg)
    posGroup.add(tiltGroup)

    let mesh: THREE.Mesh
    let cloudMesh: THREE.Mesh | undefined

    if (data.id === 'sun') {
      const { surfaceMat, glowMatInner, glowMatOuter } = createSunMaterials(textures['Sun'])
      mesh = new THREE.Mesh(planetSphereGeo, surfaceMat)
      mesh.scale.setScalar(data.displayRadius)

      const coronaInner = new THREE.Mesh(planetSphereGeo, glowMatInner)
      coronaInner.scale.setScalar(data.displayRadius * 1.18)
      const coronaOuter = new THREE.Mesh(planetSphereGeo, glowMatOuter)
      coronaOuter.scale.setScalar(data.displayRadius * 1.38)
      tiltGroup.add(coronaInner, coronaOuter)
    } else if (data.id === 'earth') {
      const { earthSurfaceMat: surf, earthCloudMat: cld, atmosGlowMat } = createEarthMaterials(
        textures['EarthDay'],
        textures['EarthNight'],
        textures['EarthClouds'],
        textures['EarthNormal'],
        textures['EarthRough'],
      )
      mesh = new THREE.Mesh(planetSphereGeo, surf)
      mesh.scale.setScalar(data.displayRadius)

      cloudMesh = new THREE.Mesh(planetSphereGeo, cld)
      cloudMesh.scale.setScalar(data.displayRadius * 1.016)
      tiltGroup.add(cloudMesh)

      const atmos = new THREE.Mesh(planetSphereGeo, atmosGlowMat)
      atmos.scale.setScalar(data.displayRadius * 1.052)
      tiltGroup.add(atmos)
    } else {
      const tex = textures[data.textureKey]
      const normalTex = textures[`${data.textureKey}Normal`] ?? null
      const roughTex = textures[`${data.textureKey}Rough`] ?? null
      const isMoon = data.category === 'moon'
      const isRocky =
        isMoon ||
        data.id === 'mercury' ||
        data.id === 'mars' ||
        data.id === 'ceres'

      // 火卫一、火卫二采用雕刻不规则岩石网格，还原真实非球形天体轮廓
      const isIrregularMoon =
        (data.id === 'phobos' || data.id === 'deimos') && asteroidGeos.length > 0
      const chosenGeo = isIrregularMoon
        ? asteroidGeos[data.id === 'phobos' ? 0 : 1]
        : isMoon
          ? moonSphereGeo
          : planetSphereGeo

      const normalStrengthMap: Record<string, number> = {
        moon: 1.85,
        mercury: 1.75,
        mars: 1.70,
        ceres: 1.80,
        io: 1.55,
        europa: 1.45,
        jupiter: 0.55,
        saturn: 0.42,
        venus: 0.52,
        uranus: 0.35,
        neptune: 0.50,
      }
      const nScale = normalStrengthMap[data.id] ?? (isMoon ? 1.4 : 0.6)

      const mat = new THREE.MeshStandardMaterial({
        map: tex ?? null,
        color: tex ? '#ffffff' : data.color,
        roughness: roughTex ? 1.0 : isRocky ? 0.92 : 0.72,
        roughnessMap: roughTex,
        metalness: 0.04,
        normalMap: normalTex,
        normalScale: new THREE.Vector2(nScale, nScale),
      })
      mesh = new THREE.Mesh(chosenGeo, mat)
      mesh.scale.setScalar(data.displayRadius)

      const atmosCfg = atmosphereConfigs[data.id]
      if (atmosCfg) {
        const atmosMesh = new THREE.Mesh(
          isMoon ? moonSphereGeo : planetSphereGeo,
          createAtmosphereRimMaterial(atmosCfg.color, atmosCfg.strength, 3.3),
        )
        atmosMesh.scale.setScalar(data.displayRadius * atmosCfg.scale)
        tiltGroup.add(atmosMesh)
      }
    }

    mesh.name = `Body_${data.id}`
    mesh.userData = { bodyId: data.id }
    tiltGroup.add(mesh)
    clickableObjects.push(mesh)

    if (data.category === 'moon' || data.category === 'dwarf') {
      const hitMesh = new THREE.Mesh(
        moonSphereGeo,
        new THREE.MeshBasicMaterial({ visible: false }),
      )
      hitMesh.scale.setScalar(Math.max(1.25, data.displayRadius * 2.1))
      hitMesh.userData = { bodyId: data.id }
      posGroup.add(hitMesh)
      clickableObjects.push(hitMesh)
    }

    if (data.hasRings && data.ringInnerScale && data.ringOuterScale) {
      if (data.id === 'saturn') {
        const ring = createSaturnRingMesh(
          data.displayRadius * data.ringInnerScale,
          data.displayRadius * data.ringOuterScale,
          textures['SaturnRing'],
          data.displayRadius,
        )
        tiltGroup.add(ring)
      } else {
        const ringGeo = new THREE.RingGeometry(
          data.displayRadius * data.ringInnerScale,
          data.displayRadius * data.ringOuterScale,
          128,
        )
        ringGeo.rotateX(-Math.PI / 2)
        const ringMat = new THREE.MeshBasicMaterial({
          color: '#7dd3fc',
          transparent: true,
          opacity: 0.28,
          side: THREE.DoubleSide,
          depthWrite: false,
        })
        tiltGroup.add(new THREE.Mesh(ringGeo, ringMat))
      }
    }

    const worldPos = new THREE.Vector3()
    posGroup.getWorldPosition(worldPos)

    bodyMap.set(data.id, {
      data,
      orbitInclinationGroup: orbitIncGroup,
      positionGroup: posGroup,
      tiltGroup,
      spinMesh: mesh,
      cloudMesh,
      orbitLine,
      angle: data.initialAngle,
      worldPos,
    })
  }
}

/**
 * 计算选定天体在 5 种专业观测机位下的相机相对偏移向量
 */
function computeViewOffset(runtime: BodyRuntime, mode: SolarViewMode): THREE.Vector3 {
  const r = runtime.data.displayRadius
  const worldPos = new THREE.Vector3()
  runtime.positionGroup.getWorldPosition(worldPos)

  const toSun =
    runtime.data.id === 'sun'
      ? new THREE.Vector3(0.75, 0.25, 0.6).normalize()
      : tmpSunVec.clone().sub(worldPos).normalize()

  const worldUp = new THREE.Vector3(0, 1, 0)
  const tangent = new THREE.Vector3().crossVectors(worldUp, toSun).normalize()
  if (tangent.lengthSq() < 0.01) {
    tangent.set(1, 0, 0)
  }

  const ringFactor = runtime.data.hasRings ? 1.55 : 1.0

  switch (mode) {
    case 'dayside': {
      const dist = r * 4.4 * ringFactor
      return toSun
        .clone()
        .multiplyScalar(dist)
        .add(new THREE.Vector3(0, r * 1.15 * ringFactor, 0))
    }
    case 'terminator': {
      const dist = r * 4.2 * ringFactor
      return tangent
        .clone()
        .multiplyScalar(dist * 0.94)
        .add(toSun.clone().multiplyScalar(dist * 0.22))
        .add(new THREE.Vector3(0, r * 0.95 * ringFactor, 0))
    }
    case 'polar': {
      const poleDir = new THREE.Vector3(0, 1, 0).applyQuaternion(
        runtime.tiltGroup.getWorldQuaternion(new THREE.Quaternion()),
      )
      const dist = r * 4.8 * ringFactor
      return poleDir.multiplyScalar(dist).add(toSun.clone().multiplyScalar(r * 0.6))
    }
    case 'nightside': {
      const dist = r * 4.3 * ringFactor
      return toSun
        .clone()
        .multiplyScalar(-dist)
        .add(tangent.clone().multiplyScalar(r * 1.2))
        .add(new THREE.Vector3(0, r * 0.75, 0))
    }
    case 'detail': {
      const dist = r * (runtime.data.hasRings ? 3.2 : 2.35)
      return tangent
        .clone()
        .multiplyScalar(dist * 0.75)
        .add(toSun.clone().multiplyScalar(dist * 0.62))
        .add(new THREE.Vector3(0, r * 0.45, 0))
    }
  }
}

function stopOffsetTween() {
  if (offsetTween) {
    offsetTween.kill()
    offsetTween = null
  }
}

/**
 * 使用 GSAP 平滑飞行到目标天体的指定观测机位
 */
function focusBodyWithMode(bodyId: string, mode: SolarViewMode, duration = 1.05) {
  const runtime = bodyMap.get(bodyId)
  if (!runtime || !rigRef.value) return

  stopOffsetTween()
  const targetPos = new THREE.Vector3()
  runtime.positionGroup.getWorldPosition(targetPos)
  prevTrackedWorldPos.copy(targetPos)
  hasPrevTrackedPos = true

  const desiredOffset = computeViewOffset(runtime, mode)
  const curCamPos = camera.value
    ? camera.value.position.clone()
    : targetPos.clone().add(desiredOffset)
  const startOffset = curCamPos.sub(targetPos)

  const state = {
    ox: startOffset.x,
    oy: startOffset.y,
    oz: startOffset.z,
  }

  if (duration <= 0) {
    rigRef.value.flyTo(
      [targetPos.x + desiredOffset.x, targetPos.y + desiredOffset.y, targetPos.z + desiredOffset.z],
      [targetPos.x, targetPos.y, targetPos.z],
      0,
    )
    return
  }

  offsetTween = gsap.to(state, {
    ox: desiredOffset.x,
    oy: desiredOffset.y,
    oz: desiredOffset.z,
    duration,
    ease: 'power3.inOut',
    onUpdate: () => {
      const liveTarget = new THREE.Vector3()
      runtime.positionGroup.getWorldPosition(liveTarget)
      prevTrackedWorldPos.copy(liveTarget)
      rigRef.value?.flyTo(
        [liveTarget.x + state.ox, liveTarget.y + state.oy, liveTarget.z + state.oz],
        [liveTarget.x, liveTarget.y, liveTarget.z],
        0,
      )
    },
    onComplete: () => {
      offsetTween = null
    },
  })
}

watch(
  () => [solarStore.selectedBodyId, solarStore.flyTriggerNonce],
  () => {
    const mode = solarStore.activeViewMode ?? 'terminator'
    focusBodyWithMode(solarStore.selectedBodyId, mode, 1.05)
  },
)

watch(
  () => [solarStore.showOrbits, solarStore.showAsteroidBelt],
  ([showOrbits, showBelt]) => {
    for (const rt of bodyMap.values()) {
      if (rt.orbitLine) rt.orbitLine.visible = showOrbits
    }
    if (asteroidBeltGroup) {
      asteroidBeltGroup.visible = showBelt
    }
    if (asteroidGuideGroup) {
      asteroidGuideGroup.visible = showOrbits && showBelt
    }
  },
)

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
  const hits = raycaster.intersectObjects(clickableObjects, false)
  if (hits.length > 0) {
    const bodyId = hits[0].object.userData?.bodyId as string | undefined
    if (bodyId) {
      solarStore.selectBody(bodyId, true)
    }
  }
}

onMounted(async () => {
  try {
    if (rootGroup.value) {
      await buildSolarSystem(rootGroup.value)
      focusBodyWithMode(solarStore.selectedBodyId, solarStore.activeViewMode ?? 'terminator', 0.1)
    }
  } catch (err) {
    console.error('[SolarSystemScene] 初始化失败:', err)
  } finally {
    isLoading.value = false
  }

  const dom = renderer?.domElement
  if (dom) {
    dom.addEventListener('pointerdown', handlePointerDown)
    dom.addEventListener('pointerup', handlePointerUp)
  }
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)
  for (const mat of shaderTimeTargets) {
    mat.uniforms.uTime.value = elapsed
  }

  const simDt = solarStore.isPaused ? 0 : dt * solarStore.timeScale

  for (const rt of bodyMap.values()) {
    if (simDt > 0) {
      if (solarStore.showRevolution && rt.data.orbitRadius > 0) {
        rt.angle += rt.data.orbitSpeed * simDt
        rt.positionGroup.position.set(
          Math.cos(rt.angle) * rt.data.orbitRadius,
          0,
          Math.sin(rt.angle) * rt.data.orbitRadius,
        )
      }
      if (solarStore.showRotation) {
        rt.spinMesh.rotation.y += rt.data.rotationSpeed * simDt
        if (rt.cloudMesh) {
          rt.cloudMesh.rotation.y += rt.data.rotationSpeed * 1.18 * simDt
        }
      }
    }
    rt.positionGroup.getWorldPosition(rt.worldPos)
  }

  // 更新主小行星带 2,100 颗岩石小行星公转与三轴翻滚自转
  if (simDt > 0 && solarStore.showAsteroidBelt && asteroidBeltMeshes.length > 0) {
    const doRev = solarStore.showRevolution
    const doRot = solarStore.showRotation
    if (doRev || doRot) {
      for (const st of asteroidStates) {
        if (doRev) st.angle += st.orbitSpeed * simDt
        if (doRot) {
          st.rotX += st.spinX * simDt
          st.rotY += st.spinY * simDt
          st.rotZ += st.spinZ * simDt
        }
        asteroidDummy.position.set(
          Math.cos(st.angle) * st.radius,
          st.yOffset,
          Math.sin(st.angle) * st.radius,
        )
        asteroidDummy.rotation.set(st.rotX, st.rotY, st.rotZ)
        asteroidDummy.scale.set(st.sx, st.sy, st.sz)
        asteroidDummy.updateMatrix()
        asteroidBeltMeshes[st.meshIndex].setMatrixAt(st.instanceIndex, asteroidDummy.matrix)
      }
      for (const inst of asteroidBeltMeshes) {
        inst.instanceMatrix.needsUpdate = true
      }
    }
  }

  const saturnRt = bodyMap.get('saturn')
  if (saturnRt && saturnRingMat) {
    saturnRingMat.uniforms.uPlanetPos.value.copy(saturnRt.worldPos)
  }

  const tracked = bodyMap.get(solarStore.selectedBodyId)
  if (tracked && rigRef.value && !offsetTween) {
    if (hasPrevTrackedPos) {
      const dx = tracked.worldPos.x - prevTrackedWorldPos.x
      const dy = tracked.worldPos.y - prevTrackedWorldPos.y
      const dz = tracked.worldPos.z - prevTrackedWorldPos.z
      rigRef.value.applyTargetDelta(dx, dy, dz)
    }
    prevTrackedWorldPos.copy(tracked.worldPos)
    hasPrevTrackedPos = true
  }

  if (solarStore.showLabels && camera.value) {
    const w = sizes.width.value
    const h = sizes.height.value
    const projected: ProjectedLabel[] = []
    for (const rt of bodyMap.values()) {
      if (
        rt.data.category === 'moon' &&
        rt.data.parentId !== solarStore.selectedBodyId &&
        rt.data.id !== solarStore.selectedBodyId
      ) {
        continue
      }
      tmpVec.copy(rt.worldPos)
      tmpVec.y += rt.data.displayRadius * 1.25
      tmpVec.project(camera.value)
      const visible = tmpVec.z < 1 && tmpVec.z > -1
      const sx = (tmpVec.x * 0.5 + 0.5) * w
      const sy = (-tmpVec.y * 0.5 + 0.5) * h
      projected.push({
        id: rt.data.id,
        name: rt.data.name,
        enName: rt.data.enName,
        category: rt.data.category,
        color: rt.data.color,
        x: sx,
        y: sy,
        visible: visible && sx > -40 && sx < w + 40 && sy > -20 && sy < h + 20,
      })
    }
    emit('labelsUpdate', projected)
  } else {
    emit('labelsUpdate', [])
  }
})

onUnmounted(() => {
  stopOffsetTween()
  const dom = renderer?.domElement
  if (dom) {
    dom.removeEventListener('pointerdown', handlePointerDown)
    dom.removeEventListener('pointerup', handlePointerUp)
  }
  bodyMap.clear()
  clickableObjects.length = 0
  shaderTimeTargets.length = 0
  asteroidBeltMeshes.length = 0
  asteroidStates.length = 0
  asteroidBeltGroup = null
  asteroidGuideGroup = null
  earthSurfaceMat = null
  earthCloudMat = null
  saturnRingMat = null
})

function handleUserTakeover() {
  stopOffsetTween()
  solarStore.markUserTakeover()
}

function rotateCamera(az: number, pol: number) {
  rigRef.value?.rotateBy(az, pol)
}

function zoomCamera(factor: number) {
  rigRef.value?.zoomBy(factor)
}

defineExpose({
  isLoading,
  rotateCamera,
  zoomCamera,
})
</script>

<template>
  <TresPerspectiveCamera :position="[45, 8, 60]" :fov="45" :near="0.2" :far="5000" />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="[45, 8, 60]"
    :initial-target="[45, 0, 0]"
    :min-distance="0.9"
    :max-distance="420"
    :enable-pan="true"
    @user-takeover="handleUserTakeover"
  />

  <TresAmbientLight :intensity="0.22" color="#b8c9eb" />
  <TresPointLight :position="[0, 0, 0]" :intensity="2.8" :distance="0" :decay="0" color="#fff4dc" />

  <TresGroup ref="rootGroup" />
</template>
