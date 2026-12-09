<script setup lang="ts">
import { onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import { useLujiazuiStore } from '@/stores/lujiazui'
import { LUJIAZUI_CAMERA_PRESETS } from '@/data/lujiazuiPresets'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 上海陆家嘴建筑群实时 3D 场景组件（1 unit = 1m）
 * 包含地标：
 * - 东方明珠广播电视塔 (468m)、上海中心大厦 (632m)、上海环球金融中心 (492m)、金茂大厦 (420.5m)
 * - 国金中心双子塔 (IFC)、震旦国际大楼、花旗集团大厦、中银大厦、交银金融大厦、明珠环天桥
 * - 黄浦江水面折射与夜景霓虹倒影、霓虹游船与尾迹、浦西外滩万国建筑群剪影、陆家嘴中心绿地
 */
const lujiazuiStore = useLujiazuiStore()
const { scene, renderer, camera } = useTres()
const { onBeforeRender } = useLoop()

const rigRef = ref<InstanceType<typeof CameraControlsRig> | null>(null)
const rootGroup = shallowRef<THREE.Group | null>(null)
const sunLightRef = shallowRef<THREE.DirectionalLight | null>(null)
const hemiLightRef = shallowRef<THREE.HemisphereLight | null>(null)
const isLoading = ref(true)

interface RiverBoat {
  group: THREE.Group
  z: number
  x: number
  speed: number
  dir: 1 | -1
  wakeMat: THREE.ShaderMaterial
}

const riverBoats: RiverBoat[] = []
let skyShaderMat: THREE.ShaderMaterial | null = null
let riverShaderMat: THREE.ShaderMaterial | null = null
let sceneFog: THREE.FogExp2 | null = null

// 夜景高亮材质引用池，便于随时间与「灯光秀」开关动态变化
let pearlRubyMat: THREE.MeshStandardMaterial | null = null
let pearlGlassMat: THREE.MeshStandardMaterial | null = null
let portalGlowMat: THREE.MeshStandardMaterial | null = null
let goldCrownMat: THREE.MeshStandardMaterial | null = null
let auroraNeonMat: THREE.MeshStandardMaterial | null = null
let cityTowerMat: THREE.MeshStandardMaterial | null = null
let bundHeritageMat: THREE.MeshStandardMaterial | null = null
let beaconMat: THREE.MeshBasicMaterial | null = null
let glassCurtainMats: THREE.MeshStandardMaterial[] = []
let envRenderTarget: THREE.WebGLRenderTarget | null = null

function createSkyDome(): THREE.Mesh {
  const geo = new THREE.SphereGeometry(7200, 48, 32)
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
        vec3 sky = mix(uHorizonColor, uZenithColor, pow(h, 0.58));

        float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
        sky += uSunColor * pow(sunDot, 14.0) * 0.42;
        sky += uSunColor * smoothstep(0.996, 0.9995, sunDot) * 1.4;

        if (uStarIntensity > 0.01 && dir.y > 0.06) {
          vec3 p = dir * 340.0;
          vec3 grid = floor(p);
          vec3 f = fract(p) - 0.5;
          float s = hash(grid);
          float d = length(f);
          float star = step(0.9955, s) * smoothstep(0.26, 0.02, d) * smoothstep(0.06, 0.35, dir.y);
          sky += vec3(0.85, 0.92, 1.0) * star * uStarIntensity;
        }

        gl_FragColor = vec4(sky, 1.0);
      }
    `,
  })
  return new THREE.Mesh(geo, skyShaderMat)
}

/**
 * 黄浦江水面着色器：含天空反射、岸线波澜及陆家嘴霓虹水面倒影
 */
function createHuangpuRiver(): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(11000, 11000, 100, 100)
  geo.rotateX(-Math.PI / 2)

  riverShaderMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, -0.5).normalize() },
      uSunColor: { value: new THREE.Color('#fff5d6') },
      uSkyColor: { value: new THREE.Color('#7dd3fc') },
      uDeepColor: { value: new THREE.Color('#0c2d3e') },
      uNeonIntensity: { value: 0.7 },
      uFogColor: { value: new THREE.Color('#1e293b') },
      uFogDensity: { value: 0.00014 },
    },
    vertexShader: `
      uniform float uTime;
      varying vec3 vWorldPos;
      void main() {
        vec3 pos = position;
        pos.y += sin(pos.x * 0.04 + uTime * 1.4) * cos(pos.z * 0.03 + uTime * 1.1) * 0.14;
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
      uniform float uNeonIntensity;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec3 vWorldPos;

      void main() {
        vec2 p = vWorldPos.xz;
        float nx = cos(p.x * 0.12 + uTime * 1.6) * 0.055 + cos(p.y * 0.21 - uTime * 1.9) * 0.035;
        float nz = sin(p.y * 0.14 + uTime * 1.3) * 0.055 + sin(p.x * 0.19 + uTime * 2.1) * 0.035;
        vec3 N = normalize(vec3(nx, 1.0, nz));
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);

        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.4);
        vec3 waterCol = mix(uDeepColor, uSkyColor, clamp(0.08 + fresnel * 0.85, 0.0, 0.9));

        // 陆家嘴摩天大楼霓虹在水面上的拉长倒影光带
        float shimmer = 0.5 + 0.5 * sin(p.y * 0.16 + nx * 18.0 + uTime * 2.4);
        float pearlRef = exp(-pow((p.y + 210.0) / 85.0, 2.0)) * exp(-pow((p.x + 250.0) / 260.0, 2.0));
        float trioRef = exp(-pow((p.y - 140.0) / 150.0, 2.0)) * exp(-pow((p.x + 200.0) / 340.0, 2.0));
        waterCol += vec3(1.0, 0.35, 0.78) * pearlRef * shimmer * uNeonIntensity * 0.55;
        waterCol += vec3(0.28, 0.72, 1.0) * trioRef * shimmer * uNeonIntensity * 0.45;

        vec3 H = normalize(L + V);
        float spec = pow(max(dot(N, H), 0.0), 120.0) * max(L.y * 1.5, 0.04);
        waterCol += uSunColor * spec * 1.1;

        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-pow(dist * uFogDensity, 2.0));
        waterCol = mix(waterCol, uFogColor, clamp(fogFactor, 0.0, 1.0));

        gl_FragColor = vec4(waterCol, 1.0);
      }
    `,
  })

  const mesh = new THREE.Mesh(geo, riverShaderMat)
  mesh.receiveShadow = true
  return mesh
}

function createBoatWakeMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -3,
    polygonOffsetUnits: -3,
    uniforms: {
      uTime: { value: 0 },
      uFogColor: { value: new THREE.Color('#1e293b') },
      uFogDensity: { value: 0.00014 },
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
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec2 vUv;
      varying vec3 vWorldPos;
      void main() {
        float along = 1.0 - vUv.y;
        float lateral = abs(vUv.x - 0.5) * 2.0;
        float vArm = exp(-pow(abs(lateral - (0.08 + along * 0.72)) / (0.06 + along * 0.08), 2.0));
        float ripple = 0.65 + 0.35 * sin(along * 34.0 - uTime * 5.0);
        float alpha = clamp(vArm * ripple * smoothstep(0.0, 0.85, vUv.y) * 0.75, 0.0, 0.85);
        if (alpha < 0.02) discard;
        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-pow(dist * uFogDensity, 2.0));
        gl_FragColor = vec4(mix(vec3(0.88, 0.96, 1.0), uFogColor, clamp(fogFactor, 0.0, 1.0)), alpha);
      }
    `,
  })
}

/**
 * 构建浦东陆家嘴半岛陆地、滨江大道、中心绿地、浦西外滩万国建筑群及周围陪衬高楼群
 */
function buildUrbanGeographyAndBackdrop(parent: THREE.Group) {
  // 1. 浦东陆家嘴半岛（x >= -200）
  const groundMat = new THREE.MeshStandardMaterial({ color: '#1b2230', roughness: 0.92 })
  const greenMat = new THREE.MeshStandardMaterial({ color: '#244734', roughness: 0.90 })
  const roadMat = new THREE.MeshStandardMaterial({ color: '#272f3d', roughness: 0.85 })
  const promenadeMat = new THREE.MeshStandardMaterial({ color: '#475569', roughness: 0.75 })

  const pudongLand = new THREE.Mesh(new THREE.BoxGeometry(2800, 14, 3800), groundMat)
  pudongLand.position.set(1200, -4, 0)
  pudongLand.receiveShadow = true
  parent.add(pudongLand)

  // 滨江大道防汛堤岸
  const seawall = new THREE.Mesh(new THREE.BoxGeometry(24, 9, 3800), promenadeMat)
  seawall.position.set(-194, 1.5, 0)
  parent.add(seawall)

  // 陆家嘴中心绿地
  const park = new THREE.Mesh(new THREE.CylinderGeometry(96, 96, 2.5, 32), greenMat)
  park.position.set(110, 2.6, 55)
  park.receiveShadow = true
  parent.add(park)

  // 世纪大道主干道（从东方明珠向东南延伸穿过三件套）
  const centuryAve = new THREE.Mesh(new THREE.BoxGeometry(1100, 1.2, 34), roadMat)
  centuryAve.position.set(220, 3.2, -45)
  centuryAve.rotation.y = -0.52
  parent.add(centuryAve)

  // 2. 浦西外滩岸线与万国建筑博览群（x < -540）
  const puxiLand = new THREE.Mesh(new THREE.BoxGeometry(2200, 14, 3800), groundMat)
  puxiLand.position.set(-1640, -4, 0)
  puxiLand.receiveShadow = true
  parent.add(puxiLand)

  const bundWall = new THREE.Mesh(new THREE.BoxGeometry(26, 9, 3800), promenadeMat)
  bundWall.position.set(-548, 1.5, 0)
  parent.add(bundWall)

  bundHeritageMat = new THREE.MeshStandardMaterial({
    color: '#9a8368',
    emissive: new THREE.Color('#f59e0b'),
    emissiveIntensity: 0.35,
    roughness: 0.72,
  })
  const bundGeo = new THREE.BoxGeometry(1, 1, 1)
  const bundInst = new THREE.InstancedMesh(bundGeo, bundHeritageMat, 20)
  const dummy = new THREE.Object3D()
  for (let i = 0; i < 20; i++) {
    const bz = -950 + i * 100
    const h = 38 + ((i * 13) % 28)
    dummy.position.set(-605 - (i % 3) * 14, h * 0.5 + 2, bz)
    dummy.scale.set(44, h, 72)
    dummy.updateMatrix()
    bundInst.setMatrixAt(i, dummy.matrix)
  }
  bundInst.instanceMatrix.needsUpdate = true
  parent.add(bundInst)

  // 3. 浦东陪衬摩天楼集群（生成带发光玻璃纹理）
  const winCanvas = document.createElement('canvas')
  winCanvas.width = 256
  winCanvas.height = 512
  const ctx = winCanvas.getContext('2d')!
  ctx.fillStyle = '#162032'
  ctx.fillRect(0, 0, 256, 512)
  for (let y = 8; y < 504; y += 14) {
    for (let x = 8; x < 248; x += 12) {
      if (Math.random() > 0.36) {
        ctx.fillStyle = Math.random() > 0.35 ? '#fde68a' : '#7dd3fc'
        ctx.fillRect(x, y, 7, 8)
      }
    }
  }
  const winTex = new THREE.CanvasTexture(winCanvas)
  winTex.wrapS = THREE.RepeatWrapping
  winTex.wrapT = THREE.RepeatWrapping
  winTex.colorSpace = THREE.SRGBColorSpace

  cityTowerMat = new THREE.MeshStandardMaterial({
    color: '#475569',
    map: winTex,
    emissive: new THREE.Color('#93c5fd'),
    emissiveMap: winTex,
    emissiveIntensity: 0.45,
    roughness: 0.38,
    metalness: 0.45,
  })

  // 38 座周围商业大楼（避开核心四大名塔、IFC 与中心绿地）
  const bgSpecs: Array<[number, number, number, number, number]> = [
    [420, -140, 56, 56, 225],
    [470, -20, 48, 52, 248],
    [510, 175, 54, 48, 215],
    [440, 340, 62, 54, 195],
    [160, 380, 52, 52, 235],
    [20, 320, 54, 46, 210],
    [-80, 260, 48, 48, 175],
    [-40, 430, 56, 52, 185],
    [280, -390, 52, 56, 220],
    [410, -320, 58, 50, 205],
    [570, -240, 60, 60, 190],
    [620, -60, 54, 54, 240],
    [640, 130, 62, 52, 210],
    [580, 310, 56, 56, 175],
    [320, 490, 64, 54, 165],
    [110, -450, 54, 50, 195],
    [-20, -420, 52, 52, 170],
    [760, -180, 60, 55, 180],
    [780, 40, 55, 60, 195],
    [750, 240, 64, 58, 170],
    [490, -480, 54, 54, 160],
    [230, -560, 58, 52, 175],
    [680, -410, 52, 56, 155],
    [880, -80, 65, 65, 160],
    [890, 160, 60, 60, 150],
    [520, 460, 58, 54, 168],
    [140, 560, 62, 52, 158],
    [-60, 590, 54, 50, 148],
    [-115, 205, 86, 62, 54], // 正大广场商业综合体
  ]

  const boxGeo = new THREE.BoxGeometry(1, 1, 1)
  const inst = new THREE.InstancedMesh(boxGeo, cityTowerMat, bgSpecs.length)
  inst.castShadow = true
  inst.receiveShadow = true
  bgSpecs.forEach(([x, z, w, d, h], i) => {
    dummy.position.set(x, h * 0.5 + 2, z)
    dummy.scale.set(w, h, d)
    dummy.updateMatrix()
    inst.setMatrixAt(i, dummy.matrix)
  })
  inst.instanceMatrix.needsUpdate = true
  parent.add(inst)
}

/**
 * 从 lujiazui-kit.glb 提取核心地标建筑并按真实陆家嘴地理布局装配
 */
async function assembleLujiazuiLandmarks(parent: THREE.Group) {
  const gltf = await loadCompressedGLB('models/lujiazui-kit.glb', renderer ?? undefined)
  const kit = gltf.scene

  // 收集动态材质引用，便于昼夜灯光秀切换与白昼幕墙反射增亮
  glassCurtainMats = []
  kit.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    if (!mesh.isMesh || !mesh.material) return
    const mat = mesh.material as THREE.MeshStandardMaterial
    if (mat.name === 'LJZPearlRuby') pearlRubyMat = mat
    if (mat.name === 'LJZPearlGlass') pearlGlassMat = mat
    if (mat.name === 'LJZPortalGlow') portalGlowMat = mat
    if (mat.name === 'LJZGoldCrown') goldCrownMat = mat
    if (mat.name === 'LJZAuroraNeon') auroraNeonMat = mat
    if (mat.name === 'LJZBeacon') beaconMat = mat as unknown as THREE.MeshBasicMaterial
    if (
      mat.name &&
      (mat.name.includes('Glass') ||
        mat.name.includes('Curtain') ||
        mat.name.includes('Tower') ||
        mat.name.includes('Steel'))
    ) {
      glassCurtainMats.push(mat)
    }
  })

  const placeModel = (
    name: string,
    x: number,
    z: number,
    rotY = 0,
    scale: [number, number, number] = [1, 1, 1],
  ) => {
    const proto = kit.getObjectByName(name)
    if (!proto) return
    const inst = proto.clone(true)
    inst.position.set(x, 2, z)
    inst.rotation.y = rotY
    inst.scale.set(scale[0], scale[1], scale[2])
    inst.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true
        o.receiveShadow = true
      }
    })
    parent.add(inst)
  }

  // 核心地标空间布局（遵循真实外滩-浦东空间动线）
  placeModel('LJZ_OrientalPearl', -65, -210, 0.25)
  placeModel('LJZ_MingzhuRing', -15, -145, 0)
  placeModel('LJZ_ShanghaiTower', 295, 245, 0.4)
  placeModel('LJZ_SWFC', 365, 90, 0.25)
  placeModel('LJZ_JinMao', 245, 115, 0.0)
  placeModel('LJZ_IFC', 75, -155, 0.15, [1.0, 1.04, 1.0])
  placeModel('LJZ_IFC', 35, -80, 0.55, [0.95, 0.96, 0.95])
  placeModel('LJZ_Aurora', -135, -65, 0.0)
  placeModel('LJZ_BOC', 190, -245, 0.35)
  placeModel('LJZ_BOCOM', 115, -335, -0.25)

  // 黄浦江观光游船
  const cruiseProto = kit.getObjectByName('LJZ_CruiseShip')
  if (cruiseProto) {
    const configs = [
      { x: -340, z: -600, dir: 1 as const, speed: 24 },
      { x: -410, z: 420, dir: -1 as const, speed: 20 },
      { x: -290, z: 120, dir: 1 as const, speed: 18 },
    ]
    for (const cfg of configs) {
      const bGroup = new THREE.Group()
      const boat = cruiseProto.clone(true)
      boat.rotation.y = -Math.PI / 2
      bGroup.add(boat)

      const wakeMat = createBoatWakeMaterial()
      const wakeGeo = new THREE.PlaneGeometry(36, 130)
      wakeGeo.rotateX(-Math.PI / 2)
      const wakeMesh = new THREE.Mesh(wakeGeo, wakeMat)
      wakeMesh.position.set(0, 0.55, -72)
      bGroup.add(wakeMesh)

      bGroup.position.set(cfg.x, 0, cfg.z)
      bGroup.rotation.y = cfg.dir === 1 ? 0 : Math.PI
      parent.add(bGroup)
      riverBoats.push({
        group: bGroup,
        x: cfg.x,
        z: cfg.z,
        speed: cfg.speed,
        dir: cfg.dir,
        wakeMat,
      })
    }
  }
}

function updateAtmosphere(elapsed = 0) {
  const hour = lujiazuiStore.timeOfDay
  const hazePct = lujiazuiStore.hazeDensity / 100
  const lightsOn = lujiazuiStore.lightShowEnabled

  const sunAngle = ((hour - 6) / 24) * Math.PI * 2
  const sunElev = Math.sin(sunAngle)
  const sunAzimuth = Math.cos(sunAngle)
  const sunDir = new THREE.Vector3(-0.65, sunElev, sunAzimuth * 0.55).normalize()

  const dayWeight = THREE.MathUtils.clamp((sunElev + 0.12) / 0.72, 0, 1)
  const sunsetWeight = Math.exp(-Math.pow((sunElev - 0.06) / 0.18, 2))
  const nightWeight = 1 - dayWeight

  const zenithCol = new THREE.Color('#040715')
    .lerp(new THREE.Color('#1d4ed8'), dayWeight)
    .lerp(new THREE.Color('#3b2054'), sunsetWeight * 0.75)

  const horizonCol = new THREE.Color('#0f172a')
    .lerp(new THREE.Color('#bae6fd'), dayWeight)
    .lerp(new THREE.Color('#f97316'), sunsetWeight * 0.85)

  const fogBaseCol = horizonCol.clone().lerp(new THREE.Color('#94a3b8'), dayWeight * 0.25)
  const density = 0.000035 + hazePct * 0.00038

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
    skyShaderMat.uniforms.uHorizonColor.value.copy(horizonCol)
    skyShaderMat.uniforms.uSunDir.value.copy(sunDir)
    skyShaderMat.uniforms.uSunColor.value.set(sunsetWeight > 0.35 ? '#ffb067' : '#fff6d8')
    skyShaderMat.uniforms.uStarIntensity.value = nightWeight * (1 - hazePct * 0.8)
  }

  const showFactor = lightsOn ? nightWeight * 1.45 + sunsetWeight * 0.72 : 0.04
  if (scene.value) {
    scene.value.environmentIntensity = 0.25 + dayWeight * 1.15
  }

  if (riverShaderMat) {
    riverShaderMat.uniforms.uSunDir.value.copy(sunDir)
    riverShaderMat.uniforms.uSkyColor.value.copy(horizonCol)
    riverShaderMat.uniforms.uDeepColor.value.copy(
      new THREE.Color('#040d1c').lerp(new THREE.Color('#0e3c4c'), dayWeight),
    )
    riverShaderMat.uniforms.uNeonIntensity.value = lightsOn ? 0.15 + nightWeight * 0.95 + sunsetWeight * 0.45 : 0.05
    riverShaderMat.uniforms.uFogColor.value.copy(fogBaseCol)
    riverShaderMat.uniforms.uFogDensity.value = density
  }

  for (const b of riverBoats) {
    b.wakeMat.uniforms.uFogColor.value.copy(fogBaseCol)
    b.wakeMat.uniforms.uFogDensity.value = density
  }

  if (sunLightRef.value) {
    const lp = sunDir.clone().multiplyScalar(1900)
    if (sunElev < 0.08) lp.set(-900, 820, -600)
    sunLightRef.value.position.copy(lp)
    sunLightRef.value.intensity = Math.max(0.42, dayWeight * 2.5 + sunsetWeight * 0.85)
    sunLightRef.value.color.copy(
      new THREE.Color('#93c5fd')
        .lerp(new THREE.Color('#fff4e2'), dayWeight)
        .lerp(new THREE.Color('#ff9d5c'), sunsetWeight * 0.8),
    )
  }

  if (hemiLightRef.value) {
    hemiLightRef.value.intensity = 0.48 + dayWeight * 0.65
    hemiLightRef.value.color.copy(zenithCol.clone().lerp(new THREE.Color('#ffffff'), 0.48))
  }

  if (cityTowerMat) cityTowerMat.emissiveIntensity = showFactor * 0.92
  if (bundHeritageMat) {
    bundHeritageMat.emissiveIntensity = lightsOn ? nightWeight * 0.72 + sunsetWeight * 0.36 : 0.04
  }
  for (const gm of glassCurtainMats) {
    // 夜晚与黄昏维持霓虹/室内窗格发光，正午压低自发光以便呈现清透玻璃天光反射
    if (gm !== pearlGlassMat && gm !== auroraNeonMat && gm !== portalGlowMat && gm !== goldCrownMat) {
      gm.emissiveIntensity = lightsOn ? nightWeight * 1.15 + sunsetWeight * 0.55 : 0.04
    }
  }
  if (pearlRubyMat) pearlRubyMat.emissiveIntensity = showFactor * 0.8
  if (pearlGlassMat) {
    pearlGlassMat.emissiveIntensity = showFactor * 1.15
    if (lightsOn) {
      pearlGlassMat.emissive.setHSL(0.78 + 0.12 * Math.sin(elapsed * 0.5), 0.85, 0.58)
    }
  }
  if (portalGlowMat) portalGlowMat.emissiveIntensity = showFactor * 1.5
  if (goldCrownMat) goldCrownMat.emissiveIntensity = showFactor * 1.1
  if (auroraNeonMat) {
    auroraNeonMat.emissiveIntensity = showFactor * 1.35
    if (lightsOn) {
      auroraNeonMat.emissive.setHSL(0.56 + 0.08 * Math.cos(elapsed * 0.7), 0.9, 0.62)
    }
  }
  if (beaconMat) beaconMat.color.set('#ff3b30')
}

function flyToPreset(presetId: string) {
  const preset = LUJIAZUI_CAMERA_PRESETS.find((p) => p.id === presetId)
  if (!preset || !rigRef.value) return
  rigRef.value.flyTo(preset.position, preset.target, 1.2)
}

watch(
  () => [lujiazuiStore.timeOfDay, lujiazuiStore.hazeDensity, lujiazuiStore.lightShowEnabled],
  () => updateAtmosphere(),
)

watch(
  () => lujiazuiStore.activePresetId,
  (newId) => {
    if (newId !== 'custom') flyToPreset(newId)
  },
)

onMounted(async () => {
  if (camera.value && 'near' in camera.value) {
    const persp = camera.value as THREE.PerspectiveCamera
    persp.near = 2.5
    persp.far = 14000
    persp.updateProjectionMatrix()
  }

  if (sunLightRef.value) {
    const cam = sunLightRef.value.shadow.camera
    cam.left = -1200
    cam.right = 1200
    cam.top = 900
    cam.bottom = -900
    cam.near = 100
    cam.far = 4200
    cam.updateProjectionMatrix()
    sunLightRef.value.shadow.mapSize.set(2048, 2048)
    sunLightRef.value.shadow.bias = -0.0005
    sunLightRef.value.shadow.normalBias = 0.85
  }

  try {
    // 构造轻量天空环境反射贴图，让陆家嘴玻璃幕墙在晴昼下反射晴空云彩而非全黑
    if (renderer instanceof THREE.WebGLRenderer && scene.value) {
      const envScene = new THREE.Scene()
      const envDome = new THREE.Mesh(
        new THREE.SphereGeometry(100, 24, 16),
        new THREE.MeshBasicMaterial({ color: '#93c5fd', side: THREE.BackSide }),
      )
      const envHorizon = new THREE.Mesh(
        new THREE.CylinderGeometry(98, 98, 52, 24, 1, true),
        new THREE.MeshBasicMaterial({ color: '#e0f2fe', side: THREE.BackSide }),
      )
      envHorizon.position.y = -6
      const envGround = new THREE.Mesh(
        new THREE.CircleGeometry(98, 24),
        new THREE.MeshBasicMaterial({ color: '#1e293b', side: THREE.DoubleSide }),
      )
      envGround.rotation.x = Math.PI / 2
      envGround.position.y = -32
      envScene.add(envDome, envHorizon, envGround)

      const pmrem = new THREE.PMREMGenerator(renderer)
      envRenderTarget = pmrem.fromScene(envScene, 0.04)
      scene.value.environment = envRenderTarget.texture
      scene.value.environmentIntensity = 1.0
      pmrem.dispose()
      envDome.geometry.dispose()
      ;(envDome.material as THREE.Material).dispose()
      envHorizon.geometry.dispose()
      ;(envHorizon.material as THREE.Material).dispose()
      envGround.geometry.dispose()
      ;(envGround.material as THREE.Material).dispose()
    }

    if (rootGroup.value) {
      rootGroup.value.add(createSkyDome())
      rootGroup.value.add(createHuangpuRiver())
      buildUrbanGeographyAndBackdrop(rootGroup.value)
      await assembleLujiazuiLandmarks(rootGroup.value)
      updateAtmosphere()
    }
  } catch (err) {
    console.error('[LujiazuiScene] 初始化异常:', err)
  } finally {
    isLoading.value = false
  }
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)
  if (riverShaderMat) riverShaderMat.uniforms.uTime.value = elapsed
  for (const b of riverBoats) b.wakeMat.uniforms.uTime.value = elapsed

  // 夜景灯光秀流动色彩与游船航行
  if (lujiazuiStore.lightShowEnabled) {
    if (pearlGlassMat) {
      pearlGlassMat.emissive.setHSL(0.78 + 0.12 * Math.sin(elapsed * 0.45), 0.85, 0.58)
    }
    if (auroraNeonMat) {
      auroraNeonMat.emissive.setHSL(0.56 + 0.08 * Math.cos(elapsed * 0.65), 0.9, 0.6)
    }
  }

  if (lujiazuiStore.isPaused) return
  for (const boat of riverBoats) {
    boat.z += boat.dir * boat.speed * dt
    if (boat.z > 1300) boat.z = -1300
    if (boat.z < -1300) boat.z = 1300
    boat.group.position.z = boat.z
  }
})

onUnmounted(() => {
  riverBoats.length = 0
  skyShaderMat = null
  riverShaderMat = null
  sceneFog = null
  pearlRubyMat = null
  pearlGlassMat = null
  portalGlowMat = null
  goldCrownMat = null
  auroraNeonMat = null
  cityTowerMat = null
  bundHeritageMat = null
  beaconMat = null
  glassCurtainMats = []
  if (scene.value?.environment === envRenderTarget?.texture) {
    scene.value.environment = null
  }
  envRenderTarget?.dispose()
  envRenderTarget = null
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
    :position="LUJIAZUI_CAMERA_PRESETS[0].position"
    :fov="45"
    :near="2.5"
    :far="14000"
  />
  <CameraControlsRig
    ref="rigRef"
    :initial-position="LUJIAZUI_CAMERA_PRESETS[0].position"
    :initial-target="LUJIAZUI_CAMERA_PRESETS[0].target"
    :min-distance="65"
    :max-distance="3600"
    :max-polar-angle="Math.PI * 0.492"
    @user-takeover="lujiazuiStore.markCustomCamera()"
    @distance-change="(d) => (lujiazuiStore.cameraDistance = Math.round(d))"
  />

  <TresHemisphereLight ref="hemiLightRef" :intensity="0.95" color="#dbeafe" ground-color="#1e293b" />
  <TresDirectionalLight
    ref="sunLightRef"
    :position="[-950, 720, -450]"
    :intensity="2.3"
    color="#fff4e0"
    :cast-shadow="true"
  />

  <TresGroup ref="rootGroup" />
</template>
