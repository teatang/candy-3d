<script setup lang="ts">
import { ref } from 'vue'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useBridgeStore } from '@/stores/bridge'
import { useLocaleStore } from '@/stores/locale'
import { BRIDGE_CAMERA_PRESETS } from '@/data/bridgePresets'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import GoldenGateScene from '@/components/bridge/GoldenGateScene.vue'
import BridgeHud from '@/components/bridge/BridgeHud.vue'

/**
 * 金门大桥 3D 实时探索主页面
 * 整合全屏 TresCanvas、环境与机位 HUD 面板以及桌面键盘热键
 */
const appStore = useAppStore()
const bridgeStore = useBridgeStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof GoldenGateScene> | null>(null)

function handleSelectPreset(id: string) {
  bridgeStore.setPreset(id)
  sceneRef.value?.flyToPreset(id)
}

function handleChangeDistance(dist: number) {
  bridgeStore.cameraDistance = dist
  bridgeStore.markCustomCamera()
  sceneRef.value?.setCameraDistance(dist)
}

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    bridgeStore.isPaused = !bridgeStore.isPaused
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === 'r' || e.key === 'R') {
    handleSelectPreset('panorama')
  } else if (['1', '2', '3', '4', '5'].includes(e.key)) {
    const idx = Number(e.key) - 1
    const preset = BRIDGE_CAMERA_PRESETS[idx]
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
      <GoldenGateScene ref="sceneRef" />
    </TresCanvas>

    <!-- 加载中遮罩 -->
    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/75 backdrop-blur-md"
    >
      <div
        class="h-10 w-10 animate-spin rounded-full border-2 border-orange-400 border-t-transparent"
      />
      <p class="mt-3 text-sm font-medium text-zinc-200">{{ localeStore.t.bridge.loading }}</p>
    </div>

    <BridgeHud
      @select-preset="handleSelectPreset"
      @change-distance="handleChangeDistance"
    />
  </div>
</template>
