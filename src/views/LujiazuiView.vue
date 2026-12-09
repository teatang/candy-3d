<script setup lang="ts">
import { ref } from 'vue'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useLujiazuiStore } from '@/stores/lujiazui'
import { useLocaleStore } from '@/stores/locale'
import { LUJIAZUI_CAMERA_PRESETS } from '@/data/lujiazuiPresets'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import LujiazuiScene from '@/components/lujiazui/LujiazuiScene.vue'
import LujiazuiHud from '@/components/lujiazui/LujiazuiHud.vue'

/**
 * 上海陆家嘴建筑群 3D 实时探索主页面
 */
const appStore = useAppStore()
const lujiazuiStore = useLujiazuiStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof LujiazuiScene> | null>(null)

function handleSelectPreset(id: string) {
  lujiazuiStore.setPreset(id)
  sceneRef.value?.flyToPreset(id)
}

function handleChangeDistance(dist: number) {
  lujiazuiStore.cameraDistance = dist
  lujiazuiStore.markCustomCamera()
  sceneRef.value?.setCameraDistance(dist)
}

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    lujiazuiStore.isPaused = !lujiazuiStore.isPaused
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === 'r' || e.key === 'R') {
    handleSelectPreset('bund')
  } else if (['1', '2', '3', '4', '5'].includes(e.key)) {
    const preset = LUJIAZUI_CAMERA_PRESETS[Number(e.key) - 1]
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
  <div class="relative h-screen w-screen overflow-hidden bg-[#040715] select-none">
    <TresCanvas :shadows="true" :antialias="true" window-size>
      <LujiazuiScene ref="sceneRef" />
    </TresCanvas>

    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/75 backdrop-blur-md"
    >
      <div class="h-10 w-10 animate-spin rounded-full border-2 border-sky-400 border-t-transparent" />
      <p class="mt-3 text-sm font-medium text-zinc-200">{{ localeStore.t.lujiazui.loading }}</p>
    </div>

    <LujiazuiHud
      @select-preset="handleSelectPreset"
      @change-distance="handleChangeDistance"
    />
  </div>
</template>
