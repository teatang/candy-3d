<script setup lang="ts">
import { computed } from 'vue'
import {
  Bird,
  Camera,
  Car,
  CloudFog,
  Compass,
  Lightbulb,
  Pause,
  Play,
  RotateCcw,
  Ship,
  SunMedium,
  Waves,
  ZoomIn,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useBridgeStore } from '@/stores/bridge'
import { useLocaleStore } from '@/stores/locale'
import { BRIDGE_CAMERA_PRESETS, BRIDGE_TIME_PRESETS } from '@/data/bridgePresets'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 金门大桥实时环境控制台 HUD 面板（支持中英文）
 * 集成：
 * - 5 大机位预设与镜头距离无级调节
 * - 昼夜时间滑块与快速时段预设
 * - 海雾浓度、海湾风浪强度
 * - 桥面车流密度、航船巡航速度
 * - 桥塔亮灯与灯塔开关、海湾海鸥开关
 */
const emit = defineEmits<{
  selectPreset: [id: string]
  changeDistance: [distance: number]
}>()

const appStore = useAppStore()
const bridgeStore = useBridgeStore()
const localeStore = useLocaleStore()

const formattedTime = computed(() => {
  const h = Math.floor(bridgeStore.timeOfDay) % 24
  const m = Math.round((bridgeStore.timeOfDay - Math.floor(bridgeStore.timeOfDay)) * 60) % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
})

const currentPresetLabel = computed(() => {
  const preset = bridgeStore.currentPreset
  if (!preset) return localeStore.t.bridge.freeExploring
  return localeStore.isZh ? preset.label : preset.labelEn
})
</script>

<template>
  <!-- 顶部左下角简洁标题胶囊（仅大屏展示，避免平板窄屏与右侧控制台重叠） -->
  <div class="pointer-events-none fixed left-5 top-24 z-30 hidden lg:block">
    <div
      class="inline-flex items-center gap-2.5 rounded-2xl border border-white/12 bg-zinc-950/65 px-4 py-2 backdrop-blur-xl shadow-xl"
    >
      <Compass class="h-4 w-4 text-orange-400" />
      <div>
        <h1 class="text-sm font-bold text-white leading-none">{{ localeStore.t.bridge.title }}</h1>
        <p class="mt-1 text-[11px] text-zinc-400">
          {{ localeStore.t.bridge.subtitle }}
        </p>
      </div>
    </div>
  </div>

  <!-- 可折叠实时环境控制台 -->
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
      class="fixed bottom-3 left-3 right-3 z-30 max-h-[40vh] overflow-y-auto p-3.5 sm:p-4 sm:bottom-5 sm:left-auto sm:right-5 sm:top-24 sm:max-h-[calc(100vh-7.5rem)] sm:w-[345px]"
    >
      <div class="space-y-3.5">
        <!-- 面板头部 -->
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <Badge variant="amber">{{ localeStore.t.bridge.panelBadge }}</Badge>
          </div>
          <div class="flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              :title="localeStore.t.bridge.pauseTip"
              @click="bridgeStore.isPaused = !bridgeStore.isPaused"
            >
              <component :is="bridgeStore.isPaused ? Play : Pause" class="h-3.5 w-3.5" />
              {{ bridgeStore.isPaused ? localeStore.t.bridge.resume : localeStore.t.bridge.pause }}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              :title="localeStore.t.bridge.resetTip"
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
              <Camera class="h-3.5 w-3.5 text-pink-400" />
              {{ localeStore.t.bridge.presetsTitle }}
            </span>
            <span class="text-[11px] text-zinc-400">
              {{ currentPresetLabel }}
            </span>
          </div>
          <div class="grid grid-cols-3 gap-1.5 sm:grid-cols-2">
            <button
              v-for="preset in BRIDGE_CAMERA_PRESETS"
              :key="preset.id"
              type="button"
              :title="localeStore.isZh ? preset.description : preset.descriptionEn"
              class="flex items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
              :class="
                bridgeStore.activePresetId === preset.id
                  ? 'border-orange-400/60 bg-orange-500/20 text-white shadow-sm'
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

        <!-- 镜头距离滑块 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <ZoomIn class="h-3.5 w-3.5 text-sky-400" />
              {{ localeStore.t.bridge.cameraDistance }}
            </span>
            <span class="font-mono text-sky-300">{{ bridgeStore.cameraDistance }} m</span>
          </div>
          <Slider
            :model-value="bridgeStore.cameraDistance"
            :min="50"
            :max="3400"
            :step="20"
            :aria-label="localeStore.t.bridge.cameraDistance"
            @update:model-value="(v) => emit('changeDistance', v)"
          />
        </div>

        <!-- 昼夜时间控制 -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <SunMedium class="h-3.5 w-3.5 text-amber-400" />
              {{ localeStore.t.bridge.timeOfDay }}
            </span>
            <span class="font-mono text-amber-300">{{ formattedTime }}</span>
          </div>
          <Slider
            v-model="bridgeStore.timeOfDay"
            :min="0"
            :max="24"
            :step="0.1"
            :aria-label="localeStore.t.bridge.timeOfDay"
          />
          <div class="grid grid-cols-4 gap-1.5">
            <button
              v-for="tp in BRIDGE_TIME_PRESETS"
              :key="tp.id"
              type="button"
              class="rounded-lg border border-white/10 bg-white/5 py-1 text-[11px] text-zinc-300 transition hover:bg-white/12 cursor-pointer"
              :class="
                Math.abs(bridgeStore.timeOfDay - tp.hour) < 0.8
                  ? 'border-amber-400/50 bg-amber-500/20 text-amber-100'
                  : ''
              "
              @click="bridgeStore.timeOfDay = tp.hour"
            >
              {{ localeStore.isZh ? tp.label : tp.labelEn }}
            </button>
          </div>
        </div>

        <!-- 海雾与风浪 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <CloudFog class="h-3.5 w-3.5 text-slate-300" />
              {{ localeStore.t.bridge.fogLabel }}
            </span>
            <span class="font-mono text-zinc-300">{{ bridgeStore.fogDensity }}%</span>
          </div>
          <Slider
            v-model="bridgeStore.fogDensity"
            :min="0"
            :max="100"
            :step="1"
            :aria-label="localeStore.t.bridge.fogLabel"
          />
        </div>

        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Waves class="h-3.5 w-3.5 text-cyan-400" />
              {{ localeStore.t.bridge.waveLabel }}
            </span>
            <span class="font-mono text-cyan-300">{{ bridgeStore.waveIntensity }}%</span>
          </div>
          <Slider
            v-model="bridgeStore.waveIntensity"
            :min="0"
            :max="100"
            :step="2"
            :aria-label="localeStore.t.bridge.waveLabel"
          />
        </div>

        <Separator />

        <!-- 桥面车流与航船速度 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Car class="h-3.5 w-3.5 text-emerald-400" />
              {{ localeStore.t.bridge.trafficLabel }}
            </span>
            <span class="font-mono text-emerald-300">{{ bridgeStore.trafficDensity }}%</span>
          </div>
          <Slider
            v-model="bridgeStore.trafficDensity"
            :min="0"
            :max="100"
            :step="2"
            :aria-label="localeStore.t.bridge.trafficLabel"
          />
        </div>

        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Ship class="h-3.5 w-3.5 text-indigo-400" />
              {{ localeStore.t.bridge.vesselSpeedLabel }}
            </span>
            <span class="font-mono text-indigo-300">{{ bridgeStore.vesselSpeed }}%</span>
          </div>
          <Slider
            v-model="bridgeStore.vesselSpeed"
            :min="0"
            :max="200"
            :step="5"
            :aria-label="localeStore.t.bridge.vesselSpeedLabel"
          />
        </div>

        <!-- 快捷环境开关：桥塔亮灯与灯塔 / 海鸥盘旋 -->
        <div class="grid grid-cols-1 gap-2 rounded-xl border border-white/10 bg-white/[0.04] p-2.5 text-xs">
          <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
            <span class="flex items-center gap-1.5 text-zinc-200">
              <Lightbulb class="h-3.5 w-3.5 text-amber-300" />
              {{ localeStore.t.bridge.floodlightsLabel }}
            </span>
            <Switch
              v-model="bridgeStore.floodlightsEnabled"
              :aria-label="localeStore.t.bridge.floodlightsLabel"
            />
          </label>
          <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
            <span class="flex items-center gap-1.5 text-zinc-200">
              <Bird class="h-3.5 w-3.5 text-sky-300" />
              {{ localeStore.t.bridge.seagullsLabel }}
            </span>
            <Switch
              v-model="bridgeStore.seagullsEnabled"
              :aria-label="localeStore.t.bridge.seagullsLabel"
            />
          </label>
        </div>

        <div class="rounded-xl bg-white/5 px-3 py-2 text-[11px] leading-relaxed text-zinc-400">
          {{ localeStore.t.bridge.controlsHint }}
        </div>
      </div>
    </Card>
  </transition>
</template>
