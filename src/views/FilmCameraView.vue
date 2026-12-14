<script setup lang="ts">
import { ref } from 'vue'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useFilmCameraStore } from '@/stores/filmCamera'
import { useLocaleStore } from '@/stores/locale'
import { FILM_CAMERA_PRESETS } from '@/data/filmCameraData'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import FilmCameraScene from '@/components/filmCamera/FilmCameraScene.vue'
import FilmCameraHud from '@/components/filmCamera/FilmCameraHud.vue'
import FilmCameraLabelsOverlay, {
  type FilmProjectedLabel,
} from '@/components/filmCamera/FilmCameraLabelsOverlay.vue'

/**
 * 复古机械胶片相机爆炸图 3D 探索主页面
 * 整合全屏 TresCanvas、3D 机械拆解交互、可点击编号标注层与快捷控制台
 */
const appStore = useAppStore()
const filmStore = useFilmCameraStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof FilmCameraScene> | null>(null)
const projectedLabels = ref<FilmProjectedLabel[]>([])

function handleSelectPreset(id: string) {
  if (filmStore.isDemoPlaying) filmStore.stopDemo()
  filmStore.setPreset(id)
  sceneRef.value?.flyToPreset(id)
}

function handleChangeDistance(dist: number) {
  if (filmStore.isDemoPlaying) filmStore.stopDemo()
  filmStore.cameraDistance = dist
  filmStore.markCustomCamera()
  sceneRef.value?.setCameraDistance(dist)
}

function handleSelectPart(id: string | null) {
  if (filmStore.isDemoPlaying) filmStore.stopDemo()
  filmStore.selectPart(id)
}

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    filmStore.fireShutter()
  } else if (e.key === 'p' || e.key === 'P') {
    filmStore.toggleDemo()
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === 'r' || e.key === 'R') {
    handleSelectPreset('exploded')
  } else if (e.key === 'e' || e.key === 'E') {
    if (filmStore.isDemoPlaying) filmStore.stopDemo()
    filmStore.explodeProgress = filmStore.explodeProgress > 50 ? 0 : 100
  } else if (['1', '2', '3', '4', '5'].includes(e.key)) {
    const preset = FILM_CAMERA_PRESETS[Number(e.key) - 1]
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
  <div class="relative h-screen w-screen overflow-hidden bg-[#070609] select-none">
    <TresCanvas :shadows="true" :antialias="true" window-size>
      <FilmCameraScene
        ref="sceneRef"
        @labels-update="(labels) => (projectedLabels = labels)"
      />
    </TresCanvas>

    <!-- 3D 零件编号标注层 -->
    <FilmCameraLabelsOverlay :labels="projectedLabels" @select-part="handleSelectPart" />

    <!-- 加载中遮罩 -->
    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/80 backdrop-blur-md"
    >
      <div
        class="h-10 w-10 animate-spin rounded-full border-2 border-amber-400 border-t-transparent"
      />
      <p class="mt-3 text-sm font-medium text-zinc-200">{{ localeStore.t.filmCamera.loading }}</p>
    </div>

    <FilmCameraHud
      @select-preset="handleSelectPreset"
      @change-distance="handleChangeDistance"
      @select-part="handleSelectPart"
    />
  </div>
</template>
