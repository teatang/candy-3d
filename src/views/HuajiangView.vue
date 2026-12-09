<script setup lang="ts">
import { ref } from 'vue'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useHuajiangStore } from '@/stores/huajiang'
import { useLocaleStore } from '@/stores/locale'
import { HUAJIANG_CAMERA_PRESETS } from '@/data/huajiangPresets'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import HuajiangScene from '@/components/huajiang/HuajiangScene.vue'
import HuajiangHud from '@/components/huajiang/HuajiangHud.vue'

/**
 * 贵州花江峡谷大桥 3D 实时探索主页面
 */
const appStore = useAppStore()
const huajiangStore = useHuajiangStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof HuajiangScene> | null>(null)

function handleSelectPreset(id: string) {
  huajiangStore.setPreset(id)
  sceneRef.value?.flyToPreset(id)
}

function handleChangeDistance(dist: number) {
  huajiangStore.cameraDistance = dist
  huajiangStore.markCustomCamera()
  sceneRef.value?.setCameraDistance(dist)
}

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    huajiangStore.isPaused = !huajiangStore.isPaused
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === 'r' || e.key === 'R') {
    handleSelectPreset('panorama')
  } else if (['1', '2', '3', '4', '5'].includes(e.key)) {
    const preset = HUAJIANG_CAMERA_PRESETS[Number(e.key) - 1]
    if (preset) handleSelectPreset(preset.id)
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
  <div class="relative h-screen w-screen overflow-hidden bg-[#060b16] select-none">
    <TresCanvas :shadows="true" :antialias="true" window-size>
      <HuajiangScene ref="sceneRef" />
    </TresCanvas>

    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/75 backdrop-blur-md"
    >
      <div class="h-10 w-10 animate-spin rounded-full border-2 border-emerald-400 border-t-transparent" />
      <p class="mt-3 text-sm font-medium text-zinc-200">{{ localeStore.t.huajiang.loading }}</p>
    </div>

    <HuajiangHud
      @select-preset="handleSelectPreset"
      @change-distance="handleChangeDistance"
    />
  </div>
</template>
