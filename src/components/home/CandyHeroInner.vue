<script setup lang="ts">
import { onMounted, shallowRef } from 'vue'
import * as THREE from 'three'
import { useLoop, useTres } from '@tresjs/core'
import { loadCompressedGLB } from '@/composables/useModelLoader'
import CameraControlsRig from '@/components/common/CameraControlsRig.vue'

/**
 * 首页 Hero 3D 核心舞台（SFC 编译模板版）
 * 加载 Blender 导出并经过 Draco + KTX2 压缩的糖果宝石晶体模型，搭配星尘粒子环绕旋转
 */
const { renderer } = useTres()
const { onBeforeRender } = useLoop()

const mascotGroup = shallowRef<THREE.Group | null>(null)
const starsRef = shallowRef<THREE.Points | null>(null)

const starCount = 420
const starPositions = new Float32Array(starCount * 3)
const starColors = new Float32Array(starCount * 3)
const palette = [
  new THREE.Color('#ff5ea8'),
  new THREE.Color('#a855f7'),
  new THREE.Color('#38bdf8'),
  new THREE.Color('#fde047'),
]

for (let i = 0; i < starCount; i++) {
  const r = 4.0 + Math.random() * 8.5
  const theta = Math.random() * Math.PI * 2
  const phi = Math.acos(2 * Math.random() - 1)
  starPositions[i * 3] = r * Math.sin(phi) * Math.cos(theta)
  starPositions[i * 3 + 1] = r * Math.cos(phi) * 0.65
  starPositions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta)
  const c = palette[i % palette.length]
  starColors[i * 3] = c.r
  starColors[i * 3 + 1] = c.g
  starColors[i * 3 + 2] = c.b
}

onMounted(async () => {
  try {
    const gltf = await loadCompressedGLB('models/candy-mascot.glb', renderer ?? undefined)
    const sceneRoot = gltf.scene.clone(true)
    sceneRoot.scale.setScalar(1.12)
    if (mascotGroup.value) {
      mascotGroup.value.add(sceneRoot)
    }
  } catch (err) {
    console.error('[CandyHeroInner] 加载 candy-mascot.glb 失败:', err)
  }
})

onBeforeRender(({ elapsed, delta }) => {
  if (mascotGroup.value) {
    mascotGroup.value.rotation.y += delta * 0.36
    mascotGroup.value.position.y = Math.sin(elapsed * 1.3) * 0.16
    mascotGroup.value.rotation.z = Math.sin(elapsed * 0.7) * 0.08
  }
  if (starsRef.value) {
    starsRef.value.rotation.y -= delta * 0.05
  }
})
</script>

<template>
  <TresPerspectiveCamera :position="[0, 0.9, 5.4]" :fov="42" :near="0.1" :far="100" />
  <CameraControlsRig
    :initial-position="[0, 0.9, 5.4]"
    :initial-target="[0, 0, 0]"
    :min-distance="3.2"
    :max-distance="9.5"
    :enable-pan="false"
  />
  <TresAmbientLight :intensity="0.9" color="#f5e9ff" />
  <TresDirectionalLight :position="[5, 6, 5]" :intensity="2.3" color="#fff2f8" />
  <TresPointLight :position="[-4, -2, 4]" :intensity="18" color="#ff4da6" :distance="18" />
  <TresPointLight :position="[4, 2, -3]" :intensity="16" color="#38bdf8" :distance="18" />

  <TresGroup ref="mascotGroup" :position="[0, 0, 0]" />

  <TresPoints ref="starsRef">
    <TresBufferGeometry>
      <TresBufferAttribute :args="[starPositions, 3]" attach="attributes-position" />
      <TresBufferAttribute :args="[starColors, 3]" attach="attributes-color" />
    </TresBufferGeometry>
    <TresPointsMaterial
      :size="0.065"
      :vertex-colors="true"
      :transparent="true"
      :opacity="0.88"
      :size-attenuation="true"
    />
  </TresPoints>
</template>
