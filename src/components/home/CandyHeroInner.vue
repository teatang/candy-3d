<script setup lang="ts">
import { onMounted, onUnmounted, shallowRef } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 首页 Hero 3D 核心舞台
 * 展示糖果切面宝石核心、多层流光轨道光环、呼吸动态彩色光源与悬浮星尘粒子
 */
const { renderer } = useTres()
const { onBeforeRender } = useLoop()

const mascotGroup = shallowRef<THREE.Group | null>(null)
const auraRingOuter = shallowRef<THREE.Mesh | null>(null)
const auraRingInner = shallowRef<THREE.Mesh | null>(null)
const starsRef = shallowRef<THREE.Points | null>(null)
const pinkLightRef = shallowRef<THREE.PointLight | null>(null)
const cyanLightRef = shallowRef<THREE.PointLight | null>(null)

// 鼠标视差柔和倾斜反馈
const pointerParallax = { x: 0, y: 0 }
function handlePointerMove(e: PointerEvent) {
  pointerParallax.x = (e.clientX / window.innerWidth - 0.5) * 0.25
  pointerParallax.y = (e.clientY / window.innerHeight - 0.5) * 0.18
}

const starCount = 520
const starPositions = new Float32Array(starCount * 3)
const starColors = new Float32Array(starCount * 3)
const palette = [
  new THREE.Color('#ff5ea8'),
  new THREE.Color('#a855f7'),
  new THREE.Color('#38bdf8'),
  new THREE.Color('#fde047'),
]

for (let i = 0; i < starCount; i++) {
  const r = 3.8 + Math.random() * 9.0
  const theta = Math.random() * Math.PI * 2
  const phi = Math.acos(2 * Math.random() - 1)
  starPositions[i * 3] = r * Math.sin(phi) * Math.cos(theta)
  starPositions[i * 3 + 1] = r * Math.cos(phi) * 0.72
  starPositions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta)
  const c = palette[i % palette.length]
  starColors[i * 3] = c.r
  starColors[i * 3 + 1] = c.g
  starColors[i * 3 + 2] = c.b
}

onMounted(async () => {
  window.addEventListener('pointermove', handlePointerMove, { passive: true })
  try {
    const gltf = await loadCompressedGLB('models/candy-mascot.glb', renderer ?? undefined)
    const sceneRoot = gltf.scene.clone(true)
    sceneRoot.scale.setScalar(1.16)
    if (mascotGroup.value) {
      mascotGroup.value.add(sceneRoot)
    }
  } catch (err) {
    console.error('[CandyHeroInner] 加载主视觉模型失败:', err)
  }
})

onUnmounted(() => {
  window.removeEventListener('pointermove', handlePointerMove)
})

onBeforeRender(({ elapsed, delta }) => {
  if (mascotGroup.value) {
    mascotGroup.value.rotation.y += delta * 0.42
    mascotGroup.value.position.y = Math.sin(elapsed * 1.45) * 0.18
    mascotGroup.value.rotation.x += (pointerParallax.y - mascotGroup.value.rotation.x) * 0.05
    mascotGroup.value.rotation.z =
      Math.sin(elapsed * 0.85) * 0.09 - pointerParallax.x * 0.35
  }
  if (auraRingOuter.value) {
    auraRingOuter.value.rotation.z += delta * 0.25
    auraRingOuter.value.rotation.x = Math.PI * 0.38 + Math.sin(elapsed * 0.6) * 0.12
  }
  if (auraRingInner.value) {
    auraRingInner.value.rotation.z -= delta * 0.38
    auraRingInner.value.rotation.y = Math.cos(elapsed * 0.7) * 0.25
  }
  if (starsRef.value) {
    starsRef.value.rotation.y -= delta * 0.06
    starsRef.value.rotation.x += (pointerParallax.y * 0.5 - starsRef.value.rotation.x) * 0.03
  }
  if (pinkLightRef.value) {
    pinkLightRef.value.position.x = Math.cos(elapsed * 0.9) * 4.5
    pinkLightRef.value.position.z = Math.sin(elapsed * 0.9) * 4.5
  }
  if (cyanLightRef.value) {
    cyanLightRef.value.position.x = Math.cos(elapsed * 0.9 + Math.PI) * 4.5
    cyanLightRef.value.position.z = Math.sin(elapsed * 0.9 + Math.PI) * 4.5
  }
})
</script>

<template>
  <TresPerspectiveCamera :position="[0, 0.85, 5.35]" :fov="42" :near="0.1" :far="100" />
  <CameraControlsRig
    :initial-position="[0, 0.85, 5.35]"
    :initial-target="[0, 0, 0]"
    :min-distance="3.1"
    :max-distance="9.5"
    :enable-pan="false"
  />
  <TresAmbientLight :intensity="0.95" color="#f5e9ff" />
  <TresDirectionalLight :position="[5, 6, 5]" :intensity="2.4" color="#fff2f8" />
  <TresPointLight ref="pinkLightRef" :position="[-4, -1.5, 4]" :intensity="22" color="#ff4da6" :distance="20" />
  <TresPointLight ref="cyanLightRef" :position="[4, 2, -3]" :intensity="20" color="#38bdf8" :distance="20" />

  <TresGroup ref="mascotGroup" :position="[0, 0, 0]" />

  <!-- 流光外环轨道 -->
  <TresMesh ref="auraRingOuter" :rotation="[1.2, 0.2, 0]">
    <TresTorusGeometry :args="[2.28, 0.014, 16, 120]" />
    <TresMeshBasicMaterial color="#ff77c8" :transparent="true" :opacity="0.45" />
  </TresMesh>

  <TresMesh ref="auraRingInner" :rotation="[-0.9, 0.4, 0.3]">
    <TresTorusGeometry :args="[2.52, 0.011, 16, 120]" />
    <TresMeshBasicMaterial color="#38bdf8" :transparent="true" :opacity="0.38" />
  </TresMesh>

  <TresPoints ref="starsRef">
    <TresBufferGeometry>
      <TresBufferAttribute :args="[starPositions, 3]" attach="attributes-position" />
      <TresBufferAttribute :args="[starColors, 3]" attach="attributes-color" />
    </TresBufferGeometry>
    <TresPointsMaterial
      :size="0.068"
      :vertex-colors="true"
      :transparent="true"
      :opacity="0.9"
      :size-attenuation="true"
    />
  </TresPoints>
</template>
