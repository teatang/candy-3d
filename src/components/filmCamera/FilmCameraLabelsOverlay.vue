<script setup lang="ts">
import { useAppStore } from '@/stores/app'
import { useFilmCameraStore } from '@/stores/filmCamera'
import { useLocaleStore } from '@/stores/locale'

/**
 * 3D 爆炸图零件投影编号与名称标注层
 * 支持直接点击标签胶囊选中并聚焦对应机械总成
 */
export interface FilmProjectedLabel {
  id: string
  step: string
  zhName: string
  enName: string
  x: number
  y: number
  visible: boolean
}

defineProps<{
  labels: FilmProjectedLabel[]
}>()

const emit = defineEmits<{
  selectPart: [id: string]
}>()

const appStore = useAppStore()
const filmStore = useFilmCameraStore()
const localeStore = useLocaleStore()
</script>

<template>
  <div
    v-if="appStore.hudVisible && filmStore.showLabels"
    class="pointer-events-none fixed inset-0 z-20 overflow-hidden"
  >
    <button
      v-for="item in labels"
      v-show="item.visible"
      :key="item.id"
      type="button"
      class="pointer-events-auto absolute -translate-x-1/2 -translate-y-1/2 flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap backdrop-blur-md transition-all duration-150 cursor-pointer shadow-lg"
      :class="
        filmStore.selectedPartId === item.id
          ? 'border-amber-400/90 bg-amber-500/30 text-amber-50 scale-105 shadow-amber-500/20'
          : 'border-white/15 bg-zinc-950/70 text-zinc-200 hover:border-amber-400/60 hover:bg-zinc-900/85'
      "
      :style="{ left: `${item.x}px`, top: `${item.y}px` }"
      @click="emit('selectPart', item.id)"
    >
      <span
        class="inline-flex h-4 min-w-[16px] items-center justify-center rounded-full px-1 font-mono text-[10px] font-bold"
        :class="
          filmStore.selectedPartId === item.id
            ? 'bg-amber-400 text-zinc-950'
            : 'bg-white/12 text-amber-300'
        "
      >
        {{ item.step }}
      </span>
      <span class="hidden sm:inline">
        {{ localeStore.isZh ? item.zhName : item.enName }}
      </span>
    </button>
  </div>
</template>
