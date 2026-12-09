<script setup lang="ts">
import type { ProjectedLabel } from '@/components/solar/SolarSystemScene.vue'
import { useSolarStore } from '@/stores/solar'
import { useLocaleStore } from '@/stores/locale'

/**
 * 3D 屏幕投影天体浮动标签层（支持中英文）
 * 支持直接点击标签锁定对应天体，位置每帧随 3D 相机投影平滑更新
 */
defineProps<{
  labels: ProjectedLabel[]
}>()

const solarStore = useSolarStore()
const localeStore = useLocaleStore()
</script>

<template>
  <div class="pointer-events-none fixed inset-0 z-20 overflow-hidden">
    <button
      v-for="item in labels"
      v-show="item.visible"
      :key="item.id"
      type="button"
      class="pointer-events-auto absolute -translate-x-1/2 -translate-y-full rounded-full border px-2 py-0.5 text-[11px] font-medium backdrop-blur-md transition-colors cursor-pointer whitespace-nowrap"
      :class="
        solarStore.selectedBodyId === item.id
          ? 'border-pink-400/80 bg-pink-500/35 text-white shadow-lg shadow-pink-500/20'
          : 'border-white/15 bg-zinc-950/65 text-zinc-200 hover:bg-white/15'
      "
      :style="{ left: `${item.x}px`, top: `${item.y}px` }"
      @click="solarStore.selectBody(item.id, true)"
    >
      <span class="inline-flex items-center gap-1">
        <span
          class="h-1.5 w-1.5 rounded-full"
          :style="{ backgroundColor: item.color }"
        />
        {{ localeStore.isZh ? item.name : item.enName }}
      </span>
    </button>
  </div>
</template>
