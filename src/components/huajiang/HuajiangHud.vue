<script setup lang="ts">
import { computed } from 'vue'
import {
  Camera,
  Car,
  CloudFog,
  Droplets,
  Lightbulb,
  Mountain,
  Pause,
  Play,
  RotateCcw,
  SunMedium,
  ZoomIn,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useHuajiangStore } from '@/stores/huajiang'
import { useLocaleStore } from '@/stores/locale'
import { HUAJIANG_CAMERA_PRESETS, HUAJIANG_TIME_PRESETS } from '@/data/huajiangPresets'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 贵州花江峡谷大桥实时环境与镜头控制台（支持中英文）
 * 提供机位预设、镜头距离、昼夜变化、峡谷云雾浓度、桥面车流密度及夜间亮灯开关
 */
const emit = defineEmits<{
  selectPreset: [id: string]
  changeDistance: [distance: number]
}>()

const appStore = useAppStore()
const huajiangStore = useHuajiangStore()
const localeStore = useLocaleStore()

const formattedTime = computed(() => {
  const h = Math.floor(huajiangStore.timeOfDay) % 24
  const m = Math.round((huajiangStore.timeOfDay - Math.floor(huajiangStore.timeOfDay)) * 60) % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
})

const currentPresetLabel = computed(() => {
  const preset = huajiangStore.currentPreset
  if (!preset) return localeStore.t.bridge.freeExploring
  return localeStore.isZh ? preset.label : preset.labelEn
})
</script>

<template>
  <!-- 左上角标题胶囊 -->
  <div class="pointer-events-none fixed left-5 top-24 z-30 hidden lg:block">
    <div
      class="inline-flex items-center gap-2.5 rounded-2xl border border-white/12 bg-zinc-950/65 px-4 py-2 backdrop-blur-xl shadow-xl"
    >
      <Mountain class="h-4 w-4 text-emerald-400" />
      <div>
        <h1 class="text-sm font-bold text-white leading-none">{{ localeStore.t.huajiang.title }}</h1>
        <p class="mt-1 text-[11px] text-zinc-400">{{ localeStore.t.huajiang.subtitle }}</p>
      </div>
    </div>
  </div>

  <transition
    enter-active-class="transition duration-250 ease-out"
    enter-from-class="opacity-0 translate-y-4 sm:translate-y-0 sm:translate-x-4"
    enter-to-class="opacity-100 translate-y-0 sm:translate-x-0"
    leave-active-class="transition duration-200 ease-in"
    leave-from-class="opacity-100 translate-y-0 sm:translate-x-0"
    leave-to-class="opacity-0 translate-y-4 sm:translate-y-0 sm:translate-x-4"
  >
    <Card
      v-if="appStore.hudVisible"
      class="fixed bottom-3 left-3 right-3 z-30 max-h-[42vh] overflow-y-auto p-3.5 sm:p-4 sm:bottom-5 sm:left-auto sm:right-5 sm:top-24 sm:max-h-[calc(100vh-7.5rem)] sm:w-[344px]"
    >
      <div class="space-y-3.5">
        <div class="flex items-center justify-between gap-2">
          <Badge variant="emerald">{{ localeStore.t.huajiang.panelBadge }}</Badge>
          <div class="flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              @click="huajiangStore.isPaused = !huajiangStore.isPaused"
            >
              <component :is="huajiangStore.isPaused ? Play : Pause" class="h-3.5 w-3.5" />
              {{ huajiangStore.isPaused ? localeStore.t.bridge.resume : localeStore.t.bridge.pause }}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              @click="emit('selectPreset', 'panorama')"
            >
              <RotateCcw class="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>

        <!-- 机位切换 -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Camera class="h-3.5 w-3.5 text-emerald-400" />
              {{ localeStore.t.bridge.presetsTitle }}
            </span>
            <span class="text-[11px] text-zinc-400">{{ currentPresetLabel }}</span>
          </div>
          <div class="grid grid-cols-3 gap-1.5 sm:grid-cols-2">
            <button
              v-for="preset in HUAJIANG_CAMERA_PRESETS"
              :key="preset.id"
              type="button"
              :title="localeStore.isZh ? preset.description : preset.descriptionEn"
              class="flex items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
              :class="
                huajiangStore.activePresetId === preset.id
                  ? 'border-emerald-400/60 bg-emerald-500/20 text-white shadow-sm'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
              "
              @click="emit('selectPreset', preset.id)"
            >
              <span class="truncate font-medium">
                {{ localeStore.isZh ? preset.label : preset.labelEn }}
              </span>
              <kbd class="hidden rounded bg-black/40 px-1 text-[10px] text-zinc-400 sm:inline">
                {{ preset.shortcut }}
              </kbd>
            </button>
          </div>
        </div>

        <Separator />

        <!-- 镜头距离 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <ZoomIn class="h-3.5 w-3.5 text-sky-400" />
              {{ localeStore.t.bridge.cameraDistance }}
            </span>
            <span class="font-mono text-sky-300">{{ huajiangStore.cameraDistance }} m</span>
          </div>
          <Slider
            :model-value="huajiangStore.cameraDistance"
            :min="65"
            :max="3600"
            :step="20"
            :aria-label="localeStore.t.bridge.cameraDistance"
            @update:model-value="(v) => emit('changeDistance', v)"
          />
        </div>

        <!-- 昼夜控制 -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <SunMedium class="h-3.5 w-3.5 text-amber-400" />
              {{ localeStore.t.bridge.timeOfDay }}
            </span>
            <span class="font-mono text-amber-300">{{ formattedTime }}</span>
          </div>
          <Slider
            v-model="huajiangStore.timeOfDay"
            :min="0"
            :max="24"
            :step="0.1"
            :aria-label="localeStore.t.bridge.timeOfDay"
          />
          <div class="grid grid-cols-4 gap-1.5">
            <button
              v-for="tp in HUAJIANG_TIME_PRESETS"
              :key="tp.id"
              type="button"
              class="rounded-lg border border-white/10 bg-white/5 py-1 text-[11px] text-zinc-300 transition hover:bg-white/12 cursor-pointer"
              :class="
                Math.abs(huajiangStore.timeOfDay - tp.hour) < 0.8
                  ? 'border-amber-400/50 bg-amber-500/20 text-amber-100'
                  : ''
              "
              @click="huajiangStore.timeOfDay = tp.hour"
            >
              {{ localeStore.isZh ? tp.label : tp.labelEn }}
            </button>
          </div>
        </div>

        <!-- 峡谷云海/雾气浓度 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <CloudFog class="h-3.5 w-3.5 text-slate-300" />
              {{ localeStore.t.huajiang.fogLabel }}
            </span>
            <span class="font-mono text-zinc-300">{{ huajiangStore.fogDensity }}%</span>
          </div>
          <Slider
            v-model="huajiangStore.fogDensity"
            :min="0"
            :max="100"
            :step="2"
            :aria-label="localeStore.t.huajiang.fogLabel"
          />
        </div>

        <!-- 高速车流密度 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Car class="h-3.5 w-3.5 text-emerald-300" />
              {{ localeStore.t.huajiang.trafficLabel }}
            </span>
            <span class="font-mono text-zinc-300">{{ huajiangStore.trafficDensity }}%</span>
          </div>
          <Slider
            v-model="huajiangStore.trafficDensity"
            :min="0"
            :max="100"
            :step="5"
            :aria-label="localeStore.t.huajiang.trafficLabel"
          />
        </div>

        <!-- 夜间桥塔泛光与电梯亮灯开关 + 高空人造水幕瀑布开关 -->
        <div class="rounded-xl border border-white/10 bg-white/[0.04] p-2.5 text-xs space-y-2.5">
          <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
            <span class="flex items-center gap-1.5 text-zinc-200">
              <Lightbulb class="h-3.5 w-3.5 text-amber-300" />
              {{ localeStore.t.huajiang.lightsLabel }}
            </span>
            <Switch
              v-model="huajiangStore.lightsEnabled"
              :aria-label="localeStore.t.huajiang.lightsLabel"
            />
          </label>
          <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
            <span class="flex items-center gap-1.5 text-zinc-200">
              <Droplets class="h-3.5 w-3.5 text-cyan-300" />
              {{ localeStore.t.huajiang.waterfallLabel }}
            </span>
            <Switch
              v-model="huajiangStore.waterfallEnabled"
              :aria-label="localeStore.t.huajiang.waterfallLabel"
            />
          </label>
        </div>

        <!-- 工程参数速览 -->
        <div class="rounded-xl bg-white/5 p-2.5 text-[11px] text-zinc-300 space-y-1">
          <div class="font-semibold text-white">{{ localeStore.t.huajiang.specsTitle }}</div>
          <div class="grid grid-cols-2 gap-x-2 gap-y-0.5 text-zinc-400">
            <span>{{ localeStore.t.huajiang.deckHeight }}</span>
            <span class="text-right font-mono text-emerald-300">625 m</span>
            <span>{{ localeStore.t.huajiang.mainSpan }}</span>
            <span class="text-right font-mono text-emerald-300">1,420 m</span>
            <span>{{ localeStore.t.huajiang.totalLength }}</span>
            <span class="text-right font-mono text-sky-300">2,890 m</span>
            <span>{{ localeStore.t.huajiang.elevatorHeight }}</span>
            <span class="text-right font-mono text-amber-300">207 m</span>
          </div>
        </div>

        <div class="rounded-xl bg-white/5 px-3 py-2 text-[11px] leading-relaxed text-zinc-400">
          {{ localeStore.t.bridge.controlsHint }}
        </div>
      </div>
    </Card>
  </transition>
</template>
