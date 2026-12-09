<script setup lang="ts">
import { computed } from 'vue'
import { BookOpen, Compass, ExternalLink, Info, Sparkles } from 'lucide-vue-next'
import { useSolarStore } from '@/stores/solar'
import { useLocaleStore } from '@/stores/locale'
import Badge from '@/components/ui/Badge.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'

/**
 * 太阳系天体百科信息面板（支持中英文）
 * 展示天体介绍、物理参数、观察重点、权威资料来源，
 * 并显式注明尺寸与轨道距离为便于实时交互进行的展示性比例调整。
 */
const solarStore = useSolarStore()
const localeStore = useLocaleStore()

const body = computed(() => solarStore.selectedBody)

const activeStats = computed(() => (localeStore.isZh ? body.value.stats : body.value.statsEn))
const activeFocus = computed(() =>
  localeStore.isZh ? body.value.observationFocus : body.value.observationFocusEn,
)

const categoryLabel = computed(() => localeStore.t.solar.categories[body.value.category])
</script>

<template>
  <Card class="flex max-h-[52vh] sm:max-h-[calc(100vh-11rem)] flex-col overflow-y-auto p-4 space-y-3.5">
    <!-- 天体标题区 -->
    <div class="flex items-start justify-between gap-2">
      <div>
        <div class="flex items-center gap-2">
          <span
            class="h-3.5 w-3.5 rounded-full ring-2 ring-white/20"
            :style="{ backgroundColor: body.color }"
          />
          <h2 class="text-lg font-bold text-white leading-tight">
            {{ localeStore.isZh ? body.name : body.enName }}
          </h2>
          <span class="text-xs font-medium text-zinc-400">
            {{ localeStore.isZh ? body.enName : body.name }}
          </span>
        </div>
        <div class="mt-1.5">
          <Badge variant="sky">{{ categoryLabel }}</Badge>
        </div>
      </div>
    </div>

    <!-- 天体简介 -->
    <p class="text-xs leading-relaxed text-zinc-300">
      {{ localeStore.isZh ? body.description : body.descriptionEn }}
    </p>

    <!-- 核心物理数据 -->
    <div class="rounded-xl border border-white/10 bg-white/4 p-3 space-y-2">
      <div class="flex items-center gap-1.5 text-xs font-semibold text-white">
        <Compass class="h-3.5 w-3.5 text-sky-400" />
        {{ localeStore.t.solar.statsTitle }}
      </div>
      <div class="grid grid-cols-1 gap-1.5 text-[11px]">
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.diameter }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.diameter }}</span>
        </div>
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.distance }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.distance }}</span>
        </div>
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.orbitalPeriod }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.orbitalPeriod }}</span>
        </div>
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.rotationPeriod }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.rotationPeriod }}</span>
        </div>
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.axialTilt }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.axialTilt }}</span>
        </div>
        <div class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.temperature }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.temperature }}</span>
        </div>
        <div v-if="activeStats.moonsCount" class="flex justify-between gap-2">
          <span class="text-zinc-400 shrink-0">{{ localeStore.t.solar.statLabels.moonsCount }}</span>
          <span class="text-right text-zinc-100 font-medium">{{ activeStats.moonsCount }}</span>
        </div>
      </div>
    </div>

    <!-- 观察重点 -->
    <div class="space-y-1.5">
      <div class="flex items-center gap-1.5 text-xs font-semibold text-pink-200">
        <Sparkles class="h-3.5 w-3.5 text-pink-400" />
        {{ localeStore.t.solar.focusTitle }}
      </div>
      <ul class="space-y-1.5 text-[11px] leading-relaxed text-zinc-300">
        <li v-for="item in activeFocus" :key="item" class="flex items-start gap-2">
          <span class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-pink-400" />
          <span>{{ item }}</span>
        </li>
      </ul>
    </div>

    <Separator />

    <!-- 资料来源 -->
    <div class="space-y-1">
      <div class="flex items-center gap-1.5 text-[11px] font-semibold text-zinc-300">
        <BookOpen class="h-3.5 w-3.5 text-purple-300" />
        {{ localeStore.t.solar.sourcesTitle }}
      </div>
      <ul class="space-y-0.5 text-[11px] text-zinc-400">
        <li v-for="src in body.sources" :key="src" class="flex items-center gap-1.5">
          <ExternalLink class="h-2.5 w-2.5 shrink-0 opacity-60" />
          <span>{{ src }}</span>
        </li>
      </ul>
    </div>

    <!-- 展示性尺寸与距离调整声明 -->
    <div
      class="rounded-xl border border-amber-400/25 bg-amber-500/10 p-2.5 text-[11px] leading-relaxed text-amber-100/90"
    >
      <div class="flex items-center gap-1.5 font-semibold text-amber-200">
        <Info class="h-3.5 w-3.5 shrink-0" />
        {{ localeStore.t.solar.scaleNoticeTitle }}
      </div>
      <p class="mt-1 text-amber-100/80">
        {{ localeStore.t.solar.scaleNoticeBody }}
      </p>
    </div>
  </Card>
</template>
