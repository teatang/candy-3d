<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { Info, ListTree } from 'lucide-vue-next'
import { TresCanvas } from '@tresjs/core'
import { useAppStore } from '@/stores/app'
import { useSolarStore } from '@/stores/solar'
import { useLocaleStore } from '@/stores/locale'
import { SOLAR_VIEW_MODES } from '@/data/solarSystemData'
import { useKeyboardShortcuts } from '@/composables/useKeyboardShortcuts'
import SolarSystemScene, { type ProjectedLabel } from '@/components/solar/SolarSystemScene.vue'
import SolarCatalogPanel from '@/components/solar/SolarCatalogPanel.vue'
import SolarInfoPanel from '@/components/solar/SolarInfoPanel.vue'
import SolarControlsBar from '@/components/solar/SolarControlsBar.vue'
import PlanetLabelsOverlay from '@/components/solar/PlanetLabelsOverlay.vue'
import Button from '@/components/ui/Button.vue'

/**
 * 交互太阳系 3D 探索主页面
 * 整合全屏 TresCanvas、可点击投影标签、天体目录面板、天体科普信息面板及总控栏
 */
const appStore = useAppStore()
const solarStore = useSolarStore()
const localeStore = useLocaleStore()
const sceneRef = ref<InstanceType<typeof SolarSystemScene> | null>(null)
const projectedLabels = ref<ProjectedLabel[]>([])

function syncResponsiveDrawers() {
  if (typeof window === 'undefined') return
  if (window.innerWidth < 768) {
    solarStore.catalogOpen = false
    solarStore.infoOpen = false
  }
}

onMounted(() => {
  syncResponsiveDrawers()
  window.addEventListener('resize', syncResponsiveDrawers)
})

onUnmounted(() => {
  window.removeEventListener('resize', syncResponsiveDrawers)
})

useKeyboardShortcuts((e) => {
  if (e.code === 'Space') {
    e.preventDefault()
    solarStore.isPaused = !solarStore.isPaused
  } else if (e.key === 'h' || e.key === 'H') {
    appStore.toggleHud()
  } else if (e.key === '[' || e.key === 'ArrowLeft') {
    solarStore.prevBody()
  } else if (e.key === ']' || e.key === 'ArrowRight') {
    solarStore.nextBody()
  } else if (['1', '2', '3', '4', '5'].includes(e.key)) {
    const mode = SOLAR_VIEW_MODES[Number(e.key) - 1]
    if (mode) solarStore.setViewMode(mode.id)
  } else if (e.key === 'r' || e.key === 'R') {
    solarStore.setViewMode(solarStore.activeViewMode ?? 'terminator')
  } else if (e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') {
    sceneRef.value?.zoomCamera(0.85)
  } else if (e.key === 'ArrowDown' || e.key === 's' || e.key === 'S') {
    sceneRef.value?.zoomCamera(1.18)
  }
})
</script>

<template>
  <div class="relative h-screen w-screen overflow-hidden bg-[#03040c] select-none">
    <TresCanvas :antialias="true" window-size>
      <SolarSystemScene
        ref="sceneRef"
        @labels-update="(labels) => (projectedLabels = labels)"
      />
    </TresCanvas>

    <!-- 3D 屏幕投影标签层 -->
    <PlanetLabelsOverlay :labels="projectedLabels" />

    <!-- 加载中遮罩 -->
    <div
      v-if="sceneRef?.isLoading"
      class="pointer-events-none fixed inset-0 z-40 flex flex-col items-center justify-center bg-zinc-950/80 backdrop-blur-md"
    >
      <div
        class="h-10 w-10 animate-spin rounded-full border-2 border-sky-400 border-t-transparent"
      />
      <p class="mt-3 text-sm font-medium text-zinc-200">{{ localeStore.t.solar.loading }}</p>
    </div>

    <!-- HUD 面板层 -->
    <template v-if="appStore.hudVisible">
      <!-- 移动端快捷抽屉切换按钮 -->
      <div class="fixed left-3 top-20 z-30 flex gap-2 md:hidden">
        <Button
          variant="secondary"
          size="sm"
          class="text-xs backdrop-blur-xl"
          @click="
            () => {
              solarStore.catalogOpen = !solarStore.catalogOpen
              if (solarStore.catalogOpen) solarStore.infoOpen = false
            }
          "
        >
          <ListTree class="h-3.5 w-3.5 text-sky-400" />
          {{ localeStore.t.solar.mobileCatalogBtn }}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          class="text-xs backdrop-blur-xl"
          @click="
            () => {
              solarStore.infoOpen = !solarStore.infoOpen
              if (solarStore.infoOpen) solarStore.catalogOpen = false
            }
          "
        >
          <Info class="h-3.5 w-3.5 text-pink-400" />
          {{ localeStore.t.solar.mobileInfoBtn }}
        </Button>
      </div>

      <!-- 左侧天体目录面板 -->
      <div
        v-if="solarStore.catalogOpen"
        class="fixed left-3 top-32 z-30 w-[calc(100vw-1.5rem)] max-w-[270px] sm:left-5 sm:top-24"
      >
        <SolarCatalogPanel />
      </div>

      <!-- 右侧天体详情百科面板 -->
      <div
        v-if="solarStore.infoOpen"
        class="fixed right-3 top-32 z-30 w-[calc(100vw-1.5rem)] max-w-[330px] sm:right-5 sm:top-24"
      >
        <SolarInfoPanel />
      </div>

      <!-- 桌面端显隐侧栏微调按钮（避免遮挡） -->
      <div class="fixed left-5 top-[calc(24px+4rem)] z-30 hidden md:flex gap-2">
        <Button
          v-if="!solarStore.catalogOpen"
          variant="secondary"
          size="sm"
          @click="solarStore.catalogOpen = true"
        >
          <ListTree class="h-3.5 w-3.5" />
          {{ localeStore.t.solar.expandCatalog }}
        </Button>
      </div>

      <!-- 底部总控栏 -->
      <div class="fixed bottom-3 left-3 right-3 z-30 mx-auto max-w-6xl sm:bottom-5">
        <SolarControlsBar />
      </div>
    </template>
  </div>
</template>
