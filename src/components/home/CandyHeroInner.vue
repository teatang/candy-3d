<script setup lang="ts">
import { onMounted, onUnmounted, shallowRef } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 首页 Hero 梦幻简化银河系舞台（Stylized Barred Spiral Milky Way）
 * 1. 加载 Blender 导出的棒旋银心、四条对数螺线旋臂骨架、亮星团与猎户臂太阳系微标（Draco + KTX2）
 * 2. 叠加 14,000 颗带个体闪烁着色器的对数螺线恒星粒子（银心暖金白 -> 旋臂粉紫 -> 外臂极光冰蓝）
 * 3. 叠加 700 团柔焦加法混合星云尘埃团簇与中心银核极光光晕，营造深邃浩瀚的糖果银河视觉奇观
 */
const { renderer } = useTres()
const { onBeforeRender } = useLoop()

const galaxyTiltGroup = shallowRef<THREE.Group | null>(null)
const galaxySpinGroup = shallowRef<THREE.Group | null>(null)
const modelMountGroup = shallowRef<THREE.Group | null>(null)
const bgStarsRef = shallowRef<THREE.Points | null>(null)

let starShaderMat: THREE.ShaderMaterial | null = null
let nebulaSpriteTex: THREE.CanvasTexture | null = null
let coreHaloTex: THREE.CanvasTexture | null = null
let bgStarSpriteTex: THREE.CanvasTexture | null = null

const pointerParallax = { x: 0, y: 0 }
function handlePointerMove(e: PointerEvent) {
  pointerParallax.x = (e.clientX / window.innerWidth - 0.5) * 0.24
  pointerParallax.y = (e.clientY / window.innerHeight - 0.5) * 0.18
}

/**
 * 生成柔焦星云云团贴图
 */
function createNebulaCloudTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 128
  canvas.height = 128
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createRadialGradient(64, 64, 2, 64, 64, 62)
  grad.addColorStop(0.0, 'rgba(255, 255, 255, 0.55)')
  grad.addColorStop(0.35, 'rgba(245, 210, 255, 0.25)')
  grad.addColorStop(0.7, 'rgba(180, 160, 255, 0.06)')
  grad.addColorStop(1.0, 'rgba(180, 160, 255, 0.0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 128, 128)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

/**
 * 生成银核中心高光光晕贴图
 */
function createCoreHaloTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createRadialGradient(128, 128, 4, 128, 128, 124)
  grad.addColorStop(0.0, 'rgba(255, 248, 224, 0.95)')
  grad.addColorStop(0.22, 'rgba(255, 196, 170, 0.60)')
  grad.addColorStop(0.55, 'rgba(232, 110, 200, 0.18)')
  grad.addColorStop(1.0, 'rgba(120, 80, 220, 0.0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 256, 256)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

/**
 * 生成圆形高光微星精灵纹理，确保背景远景恒星全部呈圆润星点而非方形像素块
 */
function createRoundStarSpriteTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 64
  canvas.height = 64
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createRadialGradient(32, 32, 1, 32, 32, 30)
  grad.addColorStop(0.0, 'rgba(255, 255, 255, 1.0)')
  grad.addColorStop(0.35, 'rgba(255, 255, 255, 0.72)')
  grad.addColorStop(0.75, 'rgba(220, 235, 255, 0.16)')
  grad.addColorStop(1.0, 'rgba(220, 235, 255, 0.0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 64, 64)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

// =========================================================================
// 1. 生成 14,000 颗对数螺线银河系恒星粒子
// =========================================================================
const starCount = 14000
const starPos = new Float32Array(starCount * 3)
const starCol = new Float32Array(starCount * 3)
const starSizes = new Float32Array(starCount)
const starPhases = new Float32Array(starCount)

const colBulge = new THREE.Color('#fff1c9')
const colBar = new THREE.Color('#ffb3c6')
const colArmMid = new THREE.Color('#e879f9')
const colArmViolet = new THREE.Color('#8b5cf6')
const colArmOuter = new THREE.Color('#38bdf8')
const colWhite = new THREE.Color('#ffffff')
const tmpC = new THREE.Color()

// 对应 Blender 四条旋臂的起始方位与长度（注意 Blender Y -> Three -Z）
const armDefs = [
  { startAngle: 0.0, startR: 0.62, endR: 2.85, turns: 0.92, weight: 0.34, spread: 0.24 },
  { startAngle: -Math.PI, startR: 0.62, endR: 2.85, turns: 0.92, weight: 0.34, spread: 0.24 },
  { startAngle: -Math.PI * 0.52, startR: 0.55, endR: 2.55, turns: 0.82, weight: 0.16, spread: 0.28 },
  { startAngle: -Math.PI * 1.52, startR: 0.55, endR: 2.55, turns: 0.82, weight: 0.16, spread: 0.28 },
]

for (let i = 0; i < starCount; i++) {
  const roll = Math.random()
  let x = 0
  let y = 0
  let z = 0
  let radialNorm = 0

  if (roll < 0.20) {
    // 银心核球与棒旋中心密集恒星群
    const u = Math.random()
    const ang = Math.random() * Math.PI * 2
    const r = Math.pow(u, 1.35) * 0.78
    const isBar = Math.random() < 0.45
    if (isBar) {
      x = (Math.random() - 0.5) * 1.35
      z = (Math.random() - 0.5) * 0.34 * (1 - Math.abs(x) * 0.45)
      y = (Math.random() - 0.5) * 0.18
    } else {
      x = Math.cos(ang) * r
      z = Math.sin(ang) * r * 0.86
      y = (Math.random() - 0.5) * 0.26 * (1.0 - r * 0.8)
    }
    radialNorm = Math.min(1, Math.hypot(x, z) / 2.85)
  } else {
    // 选择一条对数螺线旋臂分布
    const armRoll = Math.random()
    let chosen = armDefs[0]
    let acc = 0
    for (const a of armDefs) {
      acc += a.weight
      if (armRoll <= acc) {
        chosen = a
        break
      }
    }

    const t = Math.pow(Math.random(), 0.92)
    // Blender (cos(a), sin(a), z) -> glTF (cos(a), z, -sin(a))，因此角度取负匹配旋向
    const angle = -(chosen.startAngle + t * chosen.turns * Math.PI * 2)
    const r = chosen.startR + (chosen.endR - chosen.startR) * Math.pow(t, 0.88)

    // 高斯近似散射（越靠近旋臂脊线越密集）
    const g1 = (Math.random() + Math.random() + Math.random() - 1.5) * 1.4
    const g2 = (Math.random() + Math.random() + Math.random() - 1.5) * 1.4
    const scatter = chosen.spread * (0.45 + t * 0.85)
    x = Math.cos(angle) * r + g1 * scatter
    z = Math.sin(angle) * r + g2 * scatter
    y = (Math.random() - 0.5) * (0.18 * (1.0 - t * 0.55)) + 0.04 * Math.sin(t * Math.PI * 2.5)
    radialNorm = Math.min(1, Math.hypot(x, z) / 2.95)
  }

  starPos[i * 3] = x
  starPos[i * 3 + 1] = y
  starPos[i * 3 + 2] = z

  // 按银心到外臂平滑着色
  if (radialNorm < 0.22) {
    tmpC.copy(colBulge).lerp(colBar, radialNorm / 0.22)
  } else if (radialNorm < 0.52) {
    tmpC.copy(colBar).lerp(colArmMid, (radialNorm - 0.22) / 0.30)
  } else if (radialNorm < 0.78) {
    tmpC.copy(colArmMid).lerp(colArmViolet, (radialNorm - 0.52) / 0.26)
  } else {
    tmpC.copy(colArmViolet).lerp(colArmOuter, (radialNorm - 0.78) / 0.22)
  }

  // 少量超亮白/冰蓝巨星点缀
  if (Math.random() < 0.08) {
    tmpC.lerp(colWhite, 0.65)
    starSizes[i] = 2.6 + Math.random() * 2.4
  } else {
    starSizes[i] = 0.85 + Math.pow(Math.random(), 2.2) * 2.2
  }

  starCol[i * 3] = tmpC.r
  starCol[i * 3 + 1] = tmpC.g
  starCol[i * 3 + 2] = tmpC.b
  starPhases[i] = Math.random() * Math.PI * 2
}

starShaderMat = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  uniforms: {
    uTime: { value: 0 },
    uPixelRatio: { value: typeof window !== 'undefined' ? Math.min(window.devicePixelRatio, 2) : 1 },
  },
  vertexShader: `
    attribute float aSize;
    attribute vec3 aColor;
    attribute float aPhase;
    uniform float uTime;
    uniform float uPixelRatio;
    varying vec3 vColor;
    varying float vTwinkle;

    void main() {
      vColor = aColor;
      vTwinkle = 0.72 + 0.28 * sin(uTime * 2.4 + aPhase);
      vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
      gl_PointSize = aSize * (18.0 / -mvPos.z) * uPixelRatio * vTwinkle;
      gl_Position = projectionMatrix * mvPos;
    }
  `,
  fragmentShader: `
    varying vec3 vColor;
    varying float vTwinkle;

    void main() {
      float d = length(gl_PointCoord - vec2(0.5));
      if (d > 0.5) discard;
      float core = smoothstep(0.5, 0.02, d);
      float glow = pow(core, 2.1);
      gl_FragColor = vec4(vColor * (1.0 + core * 0.4), glow * vTwinkle);
    }
  `,
})

// =========================================================================
// 2. 生成 680 团梦幻旋臂星云尘埃云团
// =========================================================================
const nebulaCount = 680
const nebulaPos = new Float32Array(nebulaCount * 3)
const nebulaCol = new Float32Array(nebulaCount * 3)
for (let i = 0; i < nebulaCount; i++) {
  const chosen = armDefs[i % armDefs.length]
  const t = Math.pow(Math.random(), 0.9)
  const angle = -(chosen.startAngle + t * chosen.turns * Math.PI * 2)
  const r = chosen.startR + (chosen.endR - chosen.startR) * Math.pow(t, 0.88)
  const scatter = chosen.spread * 0.72
  nebulaPos[i * 3] = Math.cos(angle) * r + (Math.random() - 0.5) * scatter
  nebulaPos[i * 3 + 1] = (Math.random() - 0.5) * 0.14
  nebulaPos[i * 3 + 2] = Math.sin(angle) * r + (Math.random() - 0.5) * scatter

  if (t < 0.28) {
    tmpC.copy(colBulge).lerp(colBar, t / 0.28)
  } else if (t < 0.65) {
    tmpC.copy(colArmMid).lerp(colArmViolet, (t - 0.28) / 0.37)
  } else {
    tmpC.copy(colArmViolet).lerp(colArmOuter, (t - 0.65) / 0.35)
  }
  nebulaCol[i * 3] = tmpC.r
  nebulaCol[i * 3 + 1] = tmpC.g
  nebulaCol[i * 3 + 2] = tmpC.b
}

// =========================================================================
// 3. 深空远景微星背景
// =========================================================================
const bgCount = 1200
const bgPos = new Float32Array(bgCount * 3)
const bgCol = new Float32Array(bgCount * 3)
for (let i = 0; i < bgCount; i++) {
  const r = 6.5 + Math.random() * 14.0
  const theta = Math.random() * Math.PI * 2
  const phi = Math.acos(2 * Math.random() - 1)
  bgPos[i * 3] = r * Math.sin(phi) * Math.cos(theta)
  bgPos[i * 3 + 1] = r * Math.cos(phi)
  bgPos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta)
  const c = [colBulge, colArmMid, colArmOuter, colWhite][i % 4]
  bgCol[i * 3] = c.r
  bgCol[i * 3 + 1] = c.g
  bgCol[i * 3 + 2] = c.b
}

nebulaSpriteTex = createNebulaCloudTexture()
coreHaloTex = createCoreHaloTexture()
bgStarSpriteTex = createRoundStarSpriteTexture()

onMounted(async () => {
  window.addEventListener('pointermove', handlePointerMove, { passive: true })
  try {
    const gltf = await loadCompressedGLB('models/candy-mascot.glb', renderer ?? undefined)
    const sceneRoot = gltf.scene.clone(true)

    // 将 Blender 导出的银心与旋臂骨架转化为柔和羽化星云光晕，避免出现生硬实体边界或过曝死白
    sceneRoot.traverse((obj) => {
      const mesh = obj as THREE.Mesh
      if (!mesh.isMesh || !mesh.material) return
      const mat = mesh.material as THREE.MeshStandardMaterial
      if (mesh.name.startsWith('SpiralArm')) {
        // 使用横向边缘羽化着色器，让旋臂光带边缘柔和消融进星空
        mesh.material = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          uniforms: {
            uMap: { value: mat.map ?? null },
            uHasMap: { value: mat.map ? 1.0 : 0.0 },
          },
          vertexShader: `
            varying vec2 vUv;
            void main() {
              vUv = uv;
              gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
            }
          `,
          fragmentShader: `
            uniform sampler2D uMap;
            uniform float uHasMap;
            varying vec2 vUv;
            void main() {
              vec3 texCol = uHasMap > 0.5 ? texture2D(uMap, vUv).rgb : vec3(0.85, 0.5, 1.0);
              // 横向 vUv.x 边缘柔和消隐，纵向两端渐隐
              float edgeU = sin(vUv.x * 3.14159265);
              float edgeV = smoothstep(0.0, 0.14, vUv.y) * smoothstep(1.0, 0.72, vUv.y);
              float alpha = pow(max(edgeU, 0.0), 1.8) * edgeV * 0.22;
              if (alpha < 0.005) discard;
              gl_FragColor = vec4(texCol, alpha);
            }
          `,
        })
      } else if (mesh.name.startsWith('Galactic')) {
        // 银心核球与星系棒改用柔和的临边羽化金粉色体积光，彻底消除纯白过曝
        const isBulge = mesh.name === 'GalacticBulge'
        mesh.material = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          uniforms: {
            uCoreCol: { value: new THREE.Color(isBulge ? '#ffe4a8' : '#ff9fd2') },
            uAlpha: { value: isBulge ? 0.34 : 0.22 },
          },
          vertexShader: `
            varying vec3 vNormalV;
            varying vec3 vViewDir;
            void main() {
              vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
              vNormalV = normalize(normalMatrix * normal);
              vViewDir = normalize(-mvPos.xyz);
              gl_Position = projectionMatrix * mvPos;
            }
          `,
          fragmentShader: `
            uniform vec3 uCoreCol;
            uniform float uAlpha;
            varying vec3 vNormalV;
            varying vec3 vViewDir;
            void main() {
              float fres = pow(max(dot(normalize(vNormalV), normalize(vViewDir)), 0.0), 2.1);
              gl_FragColor = vec4(uCoreCol, fres * uAlpha);
            }
          `,
        })
      }
    })

    if (modelMountGroup.value) {
      modelMountGroup.value.add(sceneRoot)
    }
  } catch (err) {
    console.error('[CandyHeroInner] 加载银河系模型失败:', err)
  }
})

onUnmounted(() => {
  window.removeEventListener('pointermove', handlePointerMove)
  starShaderMat?.dispose()
  nebulaSpriteTex?.dispose()
  coreHaloTex?.dispose()
  bgStarSpriteTex?.dispose()
})

onBeforeRender(({ elapsed, delta }) => {
  const dt = Math.min(delta, 0.05)
  if (starShaderMat) {
    starShaderMat.uniforms.uTime.value = elapsed
  }

  if (galaxySpinGroup.value) {
    galaxySpinGroup.value.rotation.y += dt * 0.14
  }

  if (galaxyTiltGroup.value) {
    const targetRx = 0.44 + pointerParallax.y * 0.65
    const targetRz = -0.18 - pointerParallax.x * 0.55
    galaxyTiltGroup.value.rotation.x += (targetRx - galaxyTiltGroup.value.rotation.x) * 0.06
    galaxyTiltGroup.value.rotation.z += (targetRz - galaxyTiltGroup.value.rotation.z) * 0.06
    galaxyTiltGroup.value.position.y = Math.sin(elapsed * 1.1) * 0.07
  }

  if (bgStarsRef.value) {
    bgStarsRef.value.rotation.y -= dt * 0.015
  }
})
</script>

<template>
  <TresPerspectiveCamera :position="[0, 2.75, 7.65]" :fov="42" :near="0.1" :far="100" />
  <CameraControlsRig
    :initial-position="[0, 2.75, 7.65]"
    :initial-target="[0, -0.22, 0]"
    :min-distance="2.6"
    :max-distance="12.5"
    :enable-pan="false"
  />
  <TresAmbientLight :intensity="0.65" color="#fce7f3" />
  <TresPointLight :position="[0, 0.5, 0]" :intensity="16" color="#ffd9a0" :distance="14" />
  <TresPointLight :position="[3, 2, -2]" :intensity="14" color="#38bdf8" :distance="16" />
  <TresPointLight :position="[-3, -1.5, 2]" :intensity="14" color="#ff5ea8" :distance="16" />

  <!-- 倾斜的银河系主星盘 -->
  <TresGroup ref="galaxyTiltGroup" :rotation="[0.44, 0.1, -0.18]">
    <TresGroup ref="galaxySpinGroup">
      <!-- Blender 棒旋银心与流光旋臂骨架 -->
      <TresGroup ref="modelMountGroup" />

      <!-- 银核中心体积光晕精灵 -->
      <TresSprite :scale="[1.85, 1.85, 1]">
        <TresSpriteMaterial
          :map="coreHaloTex"
          :transparent="true"
          :blending="THREE.AdditiveBlending"
          :depth-write="false"
          :opacity="0.72"
        />
      </TresSprite>

      <!-- 14,000 颗闪烁螺旋恒星粒子 -->
      <TresPoints v-if="starShaderMat" :material="starShaderMat">
        <TresBufferGeometry>
          <TresBufferAttribute :args="[starPos, 3]" attach="attributes-position" />
          <TresBufferAttribute :args="[starCol, 3]" attach="attributes-aColor" />
          <TresBufferAttribute :args="[starSizes, 1]" attach="attributes-aSize" />
          <TresBufferAttribute :args="[starPhases, 1]" attach="attributes-aPhase" />
        </TresBufferGeometry>
      </TresPoints>

      <!-- 680 团梦幻旋臂星云尘埃云团 -->
      <TresPoints>
        <TresBufferGeometry>
          <TresBufferAttribute :args="[nebulaPos, 3]" attach="attributes-position" />
          <TresBufferAttribute :args="[nebulaCol, 3]" attach="attributes-color" />
        </TresBufferGeometry>
        <TresPointsMaterial
          :size="0.68"
          :map="nebulaSpriteTex"
          :vertex-colors="true"
          :transparent="true"
          :opacity="0.34"
          :blending="THREE.AdditiveBlending"
          :size-attenuation="true"
          :depth-write="false"
        />
      </TresPoints>
    </TresGroup>
  </TresGroup>

  <!-- 深空远景圆润星海 -->
  <TresPoints ref="bgStarsRef">
    <TresBufferGeometry>
      <TresBufferAttribute :args="[bgPos, 3]" attach="attributes-position" />
      <TresBufferAttribute :args="[bgCol, 3]" attach="attributes-color" />
    </TresBufferGeometry>
    <TresPointsMaterial
      :size="0.14"
      :map="bgStarSpriteTex"
      :vertex-colors="true"
      :transparent="true"
      :opacity="0.82"
      :blending="THREE.AdditiveBlending"
      :size-attenuation="true"
      :depth-write="false"
    />
  </TresPoints>
</template>
