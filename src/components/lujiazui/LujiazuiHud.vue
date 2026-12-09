<script setup lang="ts">
import { computed } from 'vue'
import {
  Building2,
  Camera,
  CloudFog,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  SunMedium,
  ZoomIn,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useLujiazuiStore } from '@/stores/lujiazui'
import { useLocaleStore } from '@/stores/locale'
import { LUJIAZUI_CAMERA_PRESETS, LUJIAZUI_TIME_PRESETS } from '@/data/lujiazuiPresets'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 上海陆家嘴建筑群控制面板（支持中英文）
 * 提供机位预设、镜头距离、昼夜时间、浦江薄雾与夜景霓虹灯光秀控制
 */
const emit = defineEmits<{
  selectPreset: [id: string]
  changeDistance: [distance: number]
}>()

const appStore = useAppStore()
const lujiazuiStore = useLujiazuiStore()
const localeStore = useLocaleStore()

const formattedTime = computed(() => {
  const h = Math.floor(lujiazuiStore.timeOfDay) % 24
  const m = Math.round((lujiazuiStore.timeOfDay - Math.floor(lujiazuiStore.timeOfDay)) * 60) % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
})

const currentPresetLabel = computed(() => {
  const preset = lujiazuiStore.currentPreset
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
      <Building2 class="h-4 w-4 text-sky-400" />
      <div>
        <h1 class="text-sm font-bold text-white leading-none">{{ localeStore.t.lujiazui.title }}</h1>
        <p class="mt-1 text-[11px] text-zinc-400">{{ localeStore.t.lujiazui.subtitle }}</p>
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
      class="fixed bottom-3 left-3 right-3 z-30 max-h-[40vh] overflow-y-auto p-3.5 sm:p-4 sm:bottom-5 sm:left-auto sm:right-5 sm:top-24 sm:max-h-[calc(100vh-7.5rem)] sm:w-[340px]"
    >
      <div class="space-y-3.5">
        <div class="flex items-center justify-between gap-2">
          <Badge variant="sky">{{ localeStore.t.lujiazui.panelBadge }}</Badge>
          <div class="flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              @click="lujiazuiStore.isPaused = !lujiazuiStore.isPaused"
            >
              <component :is="lujiazuiStore.isPaused ? Play : Pause" class="h-3.5 w-3.5" />
              {{ lujiazuiStore.isPaused ? localeStore.t.bridge.resume : localeStore.t.bridge.pause }}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              @click="emit('selectPreset', 'bund')"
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
            <span class="text-[11px] text-zinc-400">{{ currentPresetLabel }}</span>
          </div>
          <div class="grid grid-cols-3 gap-1.5 sm:grid-cols-2">
            <button
              v-for="preset in LUJIAZUI_CAMERA_PRESETS"
              :key="preset.id"
              type="button"
              :title="localeStore.isZh ? preset.description : preset.descriptionEn"
              class="flex items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
              :class="
                lujiazuiStore.activePresetId === preset.id
                  ? 'border-sky-400/60 bg-sky-500/20 text-white shadow-sm'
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
            <span class="font-mono text-sky-300">{{ lujiazuiStore.cameraDistance }} m</span>
          </div>
          <Slider
            :model-value="lujiazuiStore.cameraDistance"
            :min="65"
            :max="3200"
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
            v-model="lujiazuiStore.timeOfDay"
            :min="0"
            :max="24"
            :step="0.1"
            :aria-label="localeStore.t.bridge.timeOfDay"
          />
          <div class="grid grid-cols-4 gap-1.5">
            <button
              v-for="tp in LUJIAZUI_TIME_PRESETS"
              :key="tp.id"
              type="button"
              class="rounded-lg border border-white/10 bg-white/5 py-1 text-[11px] text-zinc-300 transition hover:bg-white/12 cursor-pointer"
              :class="
                Math.abs(lujiazuiStore.timeOfDay - tp.hour) < 0.8
                  ? 'border-amber-400/50 bg-amber-500/20 text-amber-100'
                  : ''
              "
              @click="lujiazuiStore.timeOfDay = tp.hour"
            >
              {{ localeStore.isZh ? tp.label : tp.labelEn }}
            </button>
          </div>
        </div>

        <!-- 浦江薄雾与灯光秀开关 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <CloudFog class="h-3.5 w-3.5 text-slate-300" />
              {{ localeStore.t.lujiazui.hazeLabel }}
            </span>
            <span class="font-mono text-zinc-300">{{ lujiazuiStore.hazeDensity }}%</span>
          </div>
          <Slider
            v-model="lujiazuiStore.hazeDensity"
            :min="0"
            :max="100"
            :step="2"
            :aria-label="localeStore.t.lujiazui.hazeLabel"
          />
        </div>

        <div class="rounded-xl border border-white/10 bg-white/[0.04] p-2.5 text-xs">
          <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
            <span class="flex items-center gap-1.5 text-zinc-200">
              <Sparkles class="h-3.5 w-3.5 text-pink-300" />
              {{ localeStore.t.lujiazui.lightShowLabel }}
            </span>
            <Switch
              v-model="lujiazuiStore.lightShowEnabled"
              :aria-label="localeStore.t.lujiazui.lightShowLabel"
            />
          </label>
        </div>

        <!-- 四大核心地标高度速览 -->
        <div class="rounded-xl bg-white/5 p-2.5 text-[11px] text-zinc-300 space-y-1">
          <div class="font-semibold text-white">{{ localeStore.t.lujiazui.landmarksTitle }}</div>
          <div class="grid grid-cols-2 gap-x-2 gap-y-0.5 text-zinc-400">
            <span>{{ localeStore.t.lujiazui.shTower }}</span>
            <span class="text-right font-mono text-sky-300">632 m</span>
            <span>{{ localeStore.t.lujiazui.swfc }}</span>
            <span class="text-right font-mono text-sky-300">492 m</span>
            <span>{{ localeStore.t.lujiazui.pearl }}</span>
            <span class="text-right font-mono text-pink-300">468 m</span>
            <span>{{ localeStore.t.lujiazui.jinmao }}</span>
            <span class="text-right font-mono text-amber-300">420.5 m</span>
          </div>
        </div>

        <div class="rounded-xl bg-white/5 px-3 py-2 text-[11px] leading-relaxed text-zinc-400">
          {{ localeStore.t.bridge.controlsHint }}
        </div>
      </div>
    </Card>
  </transition>
</template>
