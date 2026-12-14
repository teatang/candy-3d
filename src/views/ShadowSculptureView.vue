<script setup lang="ts">
import { ref } from 'vue'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useLocaleStore } from '@/stores/locale'
import { useShadowSculptureStore } from '@/stores/shadowSculpture'
import { SHADOW_ANGLE_PRESETS } from '@/data/shadowSculptureData'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import ShadowSculptureScene from '@/components/shadow/ShadowSculptureScene.vue'
import ShadowSculptureHud from '@/components/shadow/ShadowSculptureHud.vue'

/**
 * 影子雕塑 3D 美术馆探索主页面
 * 支持旋转废弃金属观察双聚光灯在不同墙面投射的雄鹿、大象与雄鹰剪影
 */
const appStore = useAppStore()
const shadowStore = useShadowSculptureStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof ShadowSculptureScene> | null>(null)

function handleSelectPreset(id: string) {
  if (shadowStore.isDemoPlaying) shadowStore.stopDemo()
  shadowStore.applyPreset(id)
  sceneRef.value?.flyToPreset(id)
}

function handleChangeDistance(dist: number) {
  if (shadowStore.isDemoPlaying) shadowStore.stopDemo()
  shadowStore.cameraDistance = dist
  shadowStore.markCustomCamera()
  sceneRef.value?.setCameraDistance(dist)
}

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    shadowStore.autoSpin = !shadowStore.autoSpin
  } else if (e.key === 'p' || e.key === 'P') {
    shadowStore.toggleDemo()
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === 'r' || e.key === 'R') {
    handleSelectPreset('dual-magic')
  } else if (e.key === '1' || e.key === '2' || e.key === '3' || e.key === '4' || e.key === '5') {
    const preset = SHADOW_ANGLE_PRESETS[Number(e.key) - 1]
    if (preset) handleSelectPreset(preset.id)
  } else if (e.key === 'q' || e.key === 'Q') {
    shadowStore.stopDemo()
    shadowStore.yawDeg = (shadowStore.yawDeg - 15 + 360) % 360
  } else if (e.key === 'e' || e.key === 'E') {
    shadowStore.stopDemo()
    shadowStore.yawDeg = (shadowStore.yawDeg + 15) % 360
  } else if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') {
    sceneRef.value?.rotateCamera(-0.14, 0)
  } else if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') {
    sceneRef.value?.rotateCamera(0.14, 0)
  } else if (e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') {
    sceneRef.value?.zoomCamera(0.86)
  } else if (e.key === 'ArrowDown' || e.key === 's' || e.key === 'S') {
    sceneRef.value?.zoomCamera(1.16)
  }
})
</script>

<template>
  <div class="relative h-screen w-screen overflow-hidden bg-[#101116] select-none">
    <TresCanvas :shadows="true" :antialias="true" window-size>
      <ShadowSculptureScene ref="sceneRef" />
    </TresCanvas>

    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/80 backdrop-blur-md"
    >
      <div
        class="h-10 w-10 animate-spin rounded-full border-2 border-amber-400 border-t-transparent"
      />
      <p class="mt-3 text-sm font-medium text-zinc-200">
        {{ localeStore.t.shadowSculpture.loading }}
      </p>
    </div>

    <ShadowSculptureHud
      @select-preset="handleSelectPreset"
      @change-distance="handleChangeDistance"
    />
  </div>
</template>
