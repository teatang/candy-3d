<script setup lang="ts">
import {
  Camera,
  Eye,
  Gauge,
  Orbit,
  Pause,
  Play,
  RefreshCw,
  Sparkles,
  Tag,
} from 'lucide-vue-next'
import { SOLAR_VIEW_MODES } from '@/data/solarSystemData'
import { useSolarStore } from '@/stores/solar'
import { useLocaleStore } from '@/stores/locale'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 太阳系底部总控栏（支持中英文）
 * 集成 5 种观测机位（受光面/晨昏线/极区/夜侧/细节）、暂停、时间速度、自转/公转/轨道/标签开关
 */
const solarStore = useSolarStore()
const localeStore = useLocaleStore()
</script>

<template>
  <Card class="p-3 sm:px-4 sm:py-3">
    <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
      <!-- 观测机位按钮组 -->
      <div class="flex flex-wrap items-center gap-1.5">
        <span class="mr-1 hidden items-center gap-1 text-xs font-medium text-zinc-300 sm:inline-flex">
          <Camera class="h-3.5 w-3.5 text-pink-400" />
          {{ localeStore.t.solar.viewModeLabel }}
        </span>
        <button
          v-for="mode in SOLAR_VIEW_MODES"
          :key="mode.id"
          type="button"
          :title="localeStore.isZh ? mode.hint : mode.hintEn"
          class="rounded-xl border px-2.5 py-1.5 text-xs font-medium transition-all cursor-pointer"
          :class="
            solarStore.activeViewMode === mode.id
              ? 'border-pink-400/60 bg-gradient-to-r from-pink-500/25 to-sky-500/25 text-white shadow-sm'
              : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
          "
          @click="solarStore.setViewMode(mode.id)"
        >
          {{ localeStore.isZh ? mode.label : mode.labelEn }}
        </button>
        <span
          v-if="solarStore.activeViewMode === null"
          class="ml-1 rounded-lg bg-emerald-500/15 px-2 py-1 text-[11px] text-emerald-200 border border-emerald-400/25"
        >
          {{ localeStore.t.solar.freeFollow }}
        </span>
      </div>

      <!-- 播放暂停 + 速度滑块 -->
      <div class="flex flex-wrap items-center gap-3">
        <Button
          variant="candy"
          size="sm"
          class="h-8 px-3 text-xs"
          @click="solarStore.isPaused = !solarStore.isPaused"
        >
          <component :is="solarStore.isPaused ? Play : Pause" class="h-3.5 w-3.5" />
          {{ solarStore.isPaused ? localeStore.t.solar.resume : localeStore.t.solar.pause }}
        </Button>

        <div class="flex items-center gap-2 min-w-[140px]">
          <Gauge class="h-3.5 w-3.5 text-sky-400 shrink-0" />
          <Slider
            v-model="solarStore.timeScale"
            :min="0.1"
            :max="6"
            :step="0.1"
            aria-label="Simulation speed"
            class="w-24 sm:w-28"
          />
          <span class="w-9 text-right font-mono text-xs text-sky-300">
            {{ solarStore.timeScale.toFixed(1) }}x
          </span>
        </div>
      </div>

      <!-- 开关群：自转 / 公转 / 轨道线 / 标签 -->
      <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-zinc-300">
        <label class="flex items-center gap-1.5 cursor-pointer select-none">
          <RefreshCw class="h-3.5 w-3.5 text-amber-300" />
          <span>{{ localeStore.t.solar.rotationToggle }}</span>
          <Switch v-model="solarStore.showRotation" :aria-label="localeStore.t.solar.rotationToggle" />
        </label>
        <label class="flex items-center gap-1.5 cursor-pointer select-none">
          <Orbit class="h-3.5 w-3.5 text-sky-300" />
          <span>{{ localeStore.t.solar.revolutionToggle }}</span>
          <Switch v-model="solarStore.showRevolution" :aria-label="localeStore.t.solar.revolutionToggle" />
        </label>
        <label class="flex items-center gap-1.5 cursor-pointer select-none">
          <Eye class="h-3.5 w-3.5 text-purple-300" />
          <span>{{ localeStore.t.solar.orbitsToggle }}</span>
          <Switch v-model="solarStore.showOrbits" :aria-label="localeStore.t.solar.orbitsToggle" />
        </label>
        <label class="flex items-center gap-1.5 cursor-pointer select-none">
          <Tag class="h-3.5 w-3.5 text-pink-300" />
          <span>{{ localeStore.t.solar.labelsToggle }}</span>
          <Switch v-model="solarStore.showLabels" :aria-label="localeStore.t.solar.labelsToggle" />
        </label>
        <label class="flex items-center gap-1.5 cursor-pointer select-none">
          <Sparkles class="h-3.5 w-3.5 text-stone-300" />
          <span>{{ localeStore.t.solar.asteroidBeltToggle }}</span>
          <Switch v-model="solarStore.showAsteroidBelt" :aria-label="localeStore.t.solar.asteroidBeltToggle" />
        </label>
      </div>
    </div>
  </Card>
</template>
