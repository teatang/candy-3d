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

const bodyMap = new Map<string, BodyRuntime>()
const clickableObjects: THREE.Object3D[] = []
const shaderTimeTargets: THREE.ShaderMaterial[] = []
let earthSurfaceMat: THREE.ShaderMaterial | null = null
let earthCloudMat: THREE.ShaderMaterial | null = null
let saturnRingMat: THREE.ShaderMaterial | null = null

let offsetTween: gsap.core.Tween | null = null
const prevTrackedWorldPos = new THREE.Vector3()
let hasPrevTrackedPos = false

// 用于屏幕投影与点击检测的复用向量
const tmpVec = new THREE.Vector3()
const tmpSunVec = new THREE.Vector3(0, 0, 0)
const raycaster = new THREE.Raycaster()
const pointerNdc = new THREE.Vector2()
let pointerDownPos = { x: 0, y: 0 }

/**
 * 构建深空星海背景粒子（双层星等色彩分布）
 */
function buildStarfield(parent: THREE.Group) {
  const count = 2600
  const positions = new Float32Array(count * 3)
  const colors = new Float32Array(count * 3)
  const starPalette = [
    new THREE.Color('#ffffff'),
    new THREE.Color('#cfe8ff'),
    new THREE.Color('#ffe9c4'),
    new THREE.Color('#d8b4fe'),
  ]

  for (let i = 0; i < count; i++) {
    const r = 680 + Math.random() * 1400
    const theta = Math.random() * Math.PI * 2
    const phi = Math.acos(2 * Math.random() - 1)
    positions[i * 3] = r * Math.sin(phi) * Math.cos(theta)
    positions[i * 3 + 1] = r * Math.cos(phi)
    positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta)
    const c = starPalette[i % starPalette.length]
    const bright = 0.55 + Math.random() * 0.45
    colors[i * 3] = c.r * bright
    colors[i * 3 + 1] = c.g * bright
    colors[i * 3 + 2] = c.b * bright
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))

  const mat = new THREE.PointsMaterial({
    size: 2.2,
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
 * 构建太阳动态光球着色器 + 日冕辉光外壳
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
        vec2 uv1 = vUv + vec2(uTime * 0.012, sin(vUv.y * 10.0 + uTime * 0.4) * 0.008);
        vec2 uv2 = vUv - vec2(uTime * 0.008, cos(vUv.x * 12.0 - uTime * 0.3) * 0.008);
        vec3 texCol = uHasTex > 0.5
          ? mix(texture2D(uTex, uv1).rgb, texture2D(uTex, uv2).rgb, 0.45)
          : vec3(1.0, 0.65, 0.15);

        vec3 V = normalize(cameraPosition - vWorldPos);
        float ndotv = max(dot(normalize(vNormalW), V), 0.0);
        // 临边昏暗与烈焰边缘高光
        vec3 coreBoost = texCol * (1.25 + 0.35 * ndotv);
        vec3 coronaRim = vec3(1.0, 0.38, 0.06) * pow(1.0 - ndotv, 2.2) * 0.9;
        gl_FragColor = vec4(coreBoost + coronaRim, 1.0);
      }
    `,
  })
  shaderTimeTargets.push(surfaceMat)

  const glowMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    uniforms: {},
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
        float rim = pow(clamp(dot(-normalize(vNormalW), V), 0.0, 1.0), 2.8);
        gl_FragColor = vec4(1.0, 0.52, 0.14, rim * 0.58);
      }
    `,
  })

  return { surfaceMat, glowMat }
}

/**
 * 构建地球昼夜双贴图、晨昏线瑞利散射、动态云层与大气光晕着色器
 */
function createEarthMaterials(
  dayTex?: THREE.Texture,
  nightTex?: THREE.Texture,
  cloudTex?: THREE.Texture,
) {
  earthSurfaceMat = new THREE.ShaderMaterial({
    uniforms: {
      uDayTex: { value: dayTex ?? null },
      uNightTex: { value: nightTex ?? null },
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
      uniform vec3 uSunPos;
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;

      void main() {
        vec3 N = normalize(vNormalW);
        vec3 L = normalize(uSunPos - vWorldPos);
        vec3 V = normalize(cameraPosition - vWorldPos);

        float ndotl = dot(N, L);
        float dayBlend = smoothstep(-0.12, 0.18, ndotl);
        float twilight = exp(-pow(ndotl / 0.14, 2.0));

        vec3 dayCol = texture2D(uDayTex, vUv).rgb * (0.22 + 0.92 * max(ndotl, 0.0));
        // 海洋镜面反光（根据蓝色通道近似海面掩码）
        float oceanMask = smoothstep(0.08, 0.25, dayCol.b - dayCol.r);
        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), 42.0) * oceanMask * max(ndotl, 0.0);
        dayCol += vec3(0.55, 0.72, 0.9) * spec * 0.48;

        // 夜侧城市灯火与暗面基础轮廓
        vec3 nightLights = texture2D(uNightTex, vUv).rgb;
        vec3 nightCol = texture2D(uDayTex, vUv).rgb * 0.045 + nightLights * 1.45;

        vec3 col = mix(nightCol, dayCol, dayBlend);
        // 晨昏线橙红瑞利散射辉光
        col += vec3(0.96, 0.42, 0.14) * twilight * 0.22;

        // 向阳侧蔚蓝大气边缘散射
        float rim = pow(1.0 - max(dot(N, V), 0.0), 3.4);
        col += vec3(0.28, 0.65, 1.0) * rim * (0.18 + 0.55 * smoothstep(-0.2, 0.5, ndotl));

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
        float alpha = tex.a * 0.85;
        if (alpha < 0.02) discard;

        vec3 N = normalize(vNormalW);
        vec3 L = normalize(uSunPos - vWorldPos);
        float ndotl = dot(N, L);
        float lit = smoothstep(-0.18, 0.35, ndotl);
        vec3 twilightTint = vec3(1.0, 0.58, 0.32) * exp(-pow(ndotl / 0.16, 2.0)) * 0.35;
        vec3 col = mix(vec3(0.05, 0.07, 0.12), vec3(0.98, 0.99, 1.0), lit) + twilightTint;

        gl_FragColor = vec4(col, alpha * (0.35 + 0.65 * lit));
      }
    `,
  })

  const atmosGlowMat = new THREE.ShaderMaterial({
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
        float rim = pow(clamp(dot(-normalize(vNormalW), V), 0.0, 1.0), 3.6);
        gl_FragColor = vec4(0.28, 0.68, 1.0, rim * 0.62);
      }
    `,
  })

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
  const geo = new THREE.RingGeometry(innerR, outerR, 128, 2)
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

        // 射线-球体求交，计算土星本体投射到环面上的本影
        vec3 toSun = normalize(uSunPos - vWorldPos);
        vec3 oc = vWorldPos - uPlanetPos;
        float b = dot(oc, toSun);
        float c = dot(oc, oc) - uPlanetRadius * uPlanetRadius;
        float shadow = 1.0;
        if (b < 0.0) {
          float disc = b * b - c;
          if (disc > 0.0) {
            shadow = 0.14;
          }
        }
        gl_FragColor = vec4(tex.rgb * (0.28 + 0.85 * shadow), tex.a);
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
function createOrbitLine(radius: number, color: string, isMoon: boolean): THREE.LineLoop {
  const segments = isMoon ? 72 : 160
  const pts: THREE.Vector3[] = []
  for (let i = 0; i < segments; i++) {
    const a = (i / segments) * Math.PI * 2
    pts.push(new THREE.Vector3(Math.cos(a) * radius, 0, Math.sin(a) * radius))
  }
  const geo = new THREE.BufferGeometry().setFromPoints(pts)
  const mat = new THREE.LineBasicMaterial({
    color,
    transparent: true,
    opacity: isMoon ? 0.28 : 0.34,
    depthWrite: false,
  })
  return new THREE.LineLoop(geo, mat)
}

/**
 * 组装太阳、八大行星及其卫星系统
 */
async function buildSolarSystem(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/solar-kit.glb', renderer ?? undefined)
  const textures: Record<string, THREE.Texture> = {}

  gltf.scene.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    if (mesh.isMesh && mesh.name.startsWith('Swatch_')) {
      const key = mesh.name.replace('Swatch_', '')
      const mat = mesh.material as THREE.MeshStandardMaterial
      if (mat?.map) {
        mat.map.wrapS = key === 'SaturnRing' ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping
        mat.map.wrapT = THREE.ClampToEdgeWrapping
        mat.map.needsUpdate = true
        textures[key] = mat.map
      }
    }
  })

  buildStarfield(parent)

  const sphereGeo = new THREE.SphereGeometry(1, 64, 48)
  const moonSphereGeo = new THREE.SphereGeometry(1, 36, 28)

  // 先构建太阳与行星，再挂接卫星
  const ordered = [
    ...CELESTIAL_BODIES.filter((b) => b.category !== 'moon'),
    ...CELESTIAL_BODIES.filter((b) => b.category === 'moon'),
  ]

  for (const data of ordered) {
    const orbitIncGroup = new THREE.Group()
    orbitIncGroup.name = `OrbitInc_${data.id}`
    orbitIncGroup.rotation.z = THREE.MathUtils.degToRad(data.orbitInclinationDeg)

    // 确定父级挂接节点
    let hostGroup: THREE.Group = parent
    if (data.parentId) {
      const parentRuntime = bodyMap.get(data.parentId)
      if (parentRuntime) {
        // 天王星卫星绕赤道倾斜面公转，其他卫星绕行星轨道中心公转
        hostGroup =
          data.parentId === 'uranus' ? parentRuntime.tiltGroup : parentRuntime.positionGroup
      }
    }
    hostGroup.add(orbitIncGroup)

    // 轨道线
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

    // 选择材质与几何体
    let mesh: THREE.Mesh
    let cloudMesh: THREE.Mesh | undefined

    if (data.id === 'sun') {
      const { surfaceMat, glowMat } = createSunMaterials(textures['Sun'])
      mesh = new THREE.Mesh(sphereGeo, surfaceMat)
      mesh.scale.setScalar(data.displayRadius)
      const corona = new THREE.Mesh(sphereGeo, glowMat)
      corona.scale.setScalar(data.displayRadius * 1.24)
      tiltGroup.add(corona)
    } else if (data.id === 'earth') {
      const { earthSurfaceMat: surf, earthCloudMat: cld, atmosGlowMat } = createEarthMaterials(
        textures['EarthDay'],
        textures['EarthNight'],
        textures['EarthClouds'],
      )
      mesh = new THREE.Mesh(sphereGeo, surf)
      mesh.scale.setScalar(data.displayRadius)

      cloudMesh = new THREE.Mesh(sphereGeo, cld)
      cloudMesh.scale.setScalar(data.displayRadius * 1.018)
      tiltGroup.add(cloudMesh)

      const atmos = new THREE.Mesh(sphereGeo, atmosGlowMat)
      atmos.scale.setScalar(data.displayRadius * 1.055)
      tiltGroup.add(atmos)
    } else {
      const tex = textures[data.textureKey]
      const isMoon = data.category === 'moon'
      const mat = new THREE.MeshStandardMaterial({
        map: tex ?? null,
        color: tex ? '#ffffff' : data.color,
        roughness: isMoon || data.id === 'mercury' || data.id === 'mars' ? 0.92 : 0.72,
        metalness: 0.04,
        bumpMap: data.id === 'moon' || data.id === 'mercury' || data.id === 'mars' ? tex : null,
        bumpScale: data.id === 'moon' ? 0.06 : 0.035,
      })
      mesh = new THREE.Mesh(isMoon ? moonSphereGeo : sphereGeo, mat)
      mesh.scale.setScalar(data.displayRadius)
    }

    mesh.name = `Body_${data.id}`
    mesh.userData = { bodyId: data.id }
    tiltGroup.add(mesh)
    clickableObjects.push(mesh)

    // 为微小卫星增加隐形点击热区，确保手机触控与桌面鼠标都能轻松点中
    if (data.category === 'moon') {
      const hitMesh = new THREE.Mesh(
        moonSphereGeo,
        new THREE.MeshBasicMaterial({ visible: false }),
      )
      hitMesh.scale.setScalar(Math.max(1.25, data.displayRadius * 2.2))
      hitMesh.userData = { bodyId: data.id }
      posGroup.add(hitMesh)
      clickableObjects.push(hitMesh)
    }

    // 土星或天王星行星环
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
        // 天王星细微冰环
        const ringGeo = new THREE.RingGeometry(
          data.displayRadius * data.ringInnerScale,
          data.displayRadius * data.ringOuterScale,
          96,
        )
        ringGeo.rotateX(-Math.PI / 2)
        const ringMat = new THREE.MeshBasicMaterial({
          color: '#67e8f9',
          transparent: true,
          opacity: 0.26,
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
 * 计算选定天体在 5 种专业观测机位下的相机相对偏移向量（单位：世界坐标）
 * 受光面 / 晨昏线 / 极区 / 夜侧 / 细节机位
 */
function computeViewOffset(runtime: BodyRuntime, mode: SolarViewMode): THREE.Vector3 {
  const r = runtime.data.displayRadius
  const worldPos = new THREE.Vector3()
  runtime.positionGroup.getWorldPosition(worldPos)

  // 指向太阳的单位方向
  const toSun =
    runtime.data.id === 'sun'
      ? new THREE.Vector3(0.75, 0.25, 0.6).normalize()
      : tmpSunVec.clone().sub(worldPos).normalize()

  const worldUp = new THREE.Vector3(0, 1, 0)
  const tangent = new THREE.Vector3().crossVectors(worldUp, toSun).normalize()
  if (tangent.lengthSq() < 0.01) {
    tangent.set(1, 0, 0)
  }

  // 考虑天体有环时的合适距离倍率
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
      // 沿天体自身自转倾角北极方向俯视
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

/**
 * 停止正在执行的相机飞行补间（用户接管或新目标切换时调用）
 */
function stopOffsetTween() {
  if (offsetTween) {
    offsetTween.kill()
    offsetTween = null
  }
}

/**
 * 使用 GSAP 平滑飞行到目标天体的指定观测机位
 * 全程采用相对位移偏移量补间，即使天体正在高速公转也能丝滑精准落地！
 */
function focusBodyWithMode(bodyId: string, mode: SolarViewMode, duration = 1.05) {
  const runtime = bodyMap.get(bodyId)
  const ctrl = (rigRef.value as unknown as { getControls?: () => unknown } | null)
  if (!runtime || !rigRef.value) return
  void ctrl

  stopOffsetTween()
  const targetPos = new THREE.Vector3()
  runtime.positionGroup.getWorldPosition(targetPos)
  prevTrackedWorldPos.copy(targetPos)
  hasPrevTrackedPos = true

  const desiredOffset = computeViewOffset(runtime, mode)
  const minDist = Math.max(0.85, runtime.data.displayRadius * 1.45)

  // 从当前相机位置与期望目标之间的偏移起飞
  const curCamPos = camera.value ? camera.value.position.clone() : targetPos.clone().add(desiredOffset)
  const startOffset = curCamPos.sub(targetPos)

  // 同步更新 CameraControlsRig 最小安全缩放距离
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
      void minDist
    },
  })
}

// 监听天体或机位切换
watch(
  () => [solarStore.selectedBodyId, solarStore.flyTriggerNonce],
  () => {
    const mode = solarStore.activeViewMode ?? 'terminator'
    focusBodyWithMode(solarStore.selectedBodyId, mode, 1.05)
  },
)

// 监听轨道线显示开关
watch(
  () => solarStore.showOrbits,
  (show) => {
    for (const rt of bodyMap.values()) {
      if (rt.orbitLine) rt.orbitLine.visible = show
    }
  },
)

// 画布点击检测（区分拖动与点击）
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
      // 首次进入平滑定位到地球晨昏线视角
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

  // 更新所有天体公转与自转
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

  // 更新土星环本体投影世界坐标
  const saturnRt = bodyMap.get('saturn')
  if (saturnRt && saturnRingMat) {
    saturnRingMat.uniforms.uPlanetPos.value.copy(saturnRt.worldPos)
  }

  // 若不在 GSAP 飞行中，将选中天体本帧的公转位移增量同步给相机，实现不抢操控的平滑跟拍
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

  // 投影天体标签坐标供 HUD 浮层使用
  if (solarStore.showLabels && camera.value) {
    const w = sizes.width.value
    const h = sizes.height.value
    const projected: ProjectedLabel[] = []
    for (const rt of bodyMap.values()) {
      // 若当前选中的不是卫星且距离很远，隐藏微弱卫星标签以免杂乱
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
