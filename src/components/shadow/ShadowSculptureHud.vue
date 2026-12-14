<script setup lang="ts">
import { computed } from 'vue'
import {
  Camera,
  Compass,
  LampCeiling,
  Play,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Square,
  Sun,
  ZoomIn,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useLocaleStore } from '@/stores/locale'
import { useShadowSculptureStore } from '@/stores/shadowSculpture'
import { SHADOW_ANGLE_PRESETS } from '@/data/shadowSculptureData'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 影子雕塑美术馆实时控制台（支持中英文）
 * - 控制废金属转台水平角度 (Yaw 0°-360°) 与俯仰摇篮倾角 (Pitch 0°-90°)
 * - 独立调控两盏美术馆聚光灯（暖金主灯 A & 冷月白侧灯 B）开关、亮度、色温与光束微尘
 * - 提供 5 大经典观影机位、一键巡礼演示（4 幕自动切换）与实时剪影识别指示条
 */
const emit = defineEmits<{
  selectPreset: [id: string]
  changeDistance: [distance: number]
}>()

const appStore = useAppStore()
const shadowStore = useShadowSculptureStore()
const localeStore = useLocaleStore()

const currentPresetLabel = computed(() => {
  const preset = shadowStore.currentPreset
  if (!preset) return localeStore.t.bridge.freeExploring
  return localeStore.isZh ? preset.label : preset.labelEn
})
</script>

<template>
  <!-- 左上角标题胶囊 -->
  <div class="pointer-events-none fixed left-5 top-24 z-30 hidden lg:block">
    <div
      class="inline-flex items-center gap-2.5 rounded-2xl border border-white/12 bg-zinc-950/70 px-4 py-2 backdrop-blur-xl shadow-xl"
    >
      <Sparkles class="h-4 w-4 text-amber-400" />
      <div>
        <h1 class="text-sm font-bold text-white leading-none">
          {{ localeStore.t.shadowSculpture.title }}
        </h1>
        <p class="mt-1 text-[11px] text-zinc-400">{{ localeStore.t.shadowSculpture.subtitle }}</p>
      </div>
    </div>
  </div>

  <!-- 停靠于左上标题胶囊正下方的一键演示实时解说条 -->
  <transition
    enter-active-class="transition duration-250 ease-out"
    enter-from-class="opacity-0 -translate-y-2"
    enter-to-class="opacity-100 translate-y-0"
    leave-active-class="transition duration-200 ease-in"
    leave-from-class="opacity-100 translate-y-0"
    leave-to-class="opacity-0 -translate-y-2"
  >
    <div
      v-if="shadowStore.isDemoPlaying"
      class="fixed left-3 right-3 top-20 sm:right-auto sm:left-5 sm:top-[162px] sm:w-[356px] z-30 pointer-events-auto"
    >
      <div
        class="rounded-2xl border border-amber-400/45 bg-zinc-950/85 px-3.5 py-2.5 backdrop-blur-xl shadow-2xl"
      >
        <div class="flex items-start justify-between gap-2.5">
          <div class="space-y-0.5 min-w-0">
            <div class="flex items-center gap-1.5">
              <span class="h-2 w-2 shrink-0 rounded-full bg-amber-400 animate-pulse" />
              <span class="text-[11px] font-mono font-semibold text-amber-300">
                {{ localeStore.t.shadowSculpture.demoPrefix }} {{ shadowStore.demoStep }}/4
              </span>
            </div>
            <p class="text-xs leading-snug font-medium text-white">
              {{ localeStore.isZh ? shadowStore.demoCaptionZh : shadowStore.demoCaptionEn }}
            </p>
          </div>
          <button
            type="button"
            class="inline-flex shrink-0 items-center gap-1 rounded-lg border border-rose-400/40 bg-rose-500/20 px-2 py-1 text-[11px] font-medium text-rose-100 hover:bg-rose-500/35 cursor-pointer"
            @click="shadowStore.stopDemo()"
          >
            <Square class="h-2.5 w-2.5 fill-current" />
            {{ localeStore.t.shadowSculpture.demoStop }}
          </button>
        </div>
        <div class="mt-2 h-1 w-full overflow-hidden rounded-full bg-white/10">
          <div
            class="h-full rounded-full bg-gradient-to-r from-amber-400 via-orange-400 to-sky-400 transition-[width] duration-150"
            :style="{ width: `${shadowStore.demoProgress}%` }"
          />
        </div>
      </div>
    </div>
  </transition>

  <!-- 左下角实时光影识别状态卡 -->
  <div
    v-if="appStore.hudVisible"
    class="pointer-events-none fixed bottom-5 left-5 z-30 hidden lg:block"
  >
    <div
      class="rounded-2xl border px-4 py-2.5 backdrop-blur-xl shadow-xl transition-colors duration-300"
      :class="
        shadowStore.activeSilhouetteHint.matched
          ? 'border-amber-400/50 bg-amber-500/15 text-amber-100'
          : 'border-white/12 bg-zinc-950/75 text-zinc-300'
      "
    >
      <div class="text-[10px] uppercase tracking-wider opacity-75">
        {{ localeStore.t.shadowSculpture.detectorLabel }}
      </div>
      <div class="mt-0.5 text-xs font-semibold">
        {{
          localeStore.isZh
            ? shadowStore.activeSilhouetteHint.zh
            : shadowStore.activeSilhouetteHint.en
        }}
      </div>
    </div>
  </div>

  <!-- 右侧控制面板 -->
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
      class="fixed bottom-3 left-3 right-3 z-30 max-h-[43vh] overflow-y-auto p-3.5 sm:p-4 sm:bottom-5 sm:left-auto sm:right-5 sm:top-24 sm:max-h-[calc(100vh-7.5rem)] sm:w-[362px]"
    >
      <div class="space-y-3.5">
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <Badge variant="amber">{{ localeStore.t.shadowSculpture.panelBadge }}</Badge>
            <Button
              variant="ghost"
              size="sm"
              class="h-7 px-2 text-xs"
              :title="localeStore.t.bridge.resetTip"
              @click="emit('selectPreset', 'dual-magic')"
            >
              <RotateCcw class="h-3.5 w-3.5" />
            </Button>
          </div>

          <Button
            :variant="shadowStore.isDemoPlaying ? 'secondary' : 'candy'"
            size="sm"
            class="w-full h-8 text-xs font-semibold shadow-lg"
            :class="
              shadowStore.isDemoPlaying
                ? 'bg-rose-500/25 text-rose-100 border border-rose-400/50 hover:bg-rose-500/35'
                : 'bg-gradient-to-r from-amber-500 via-orange-500 to-sky-500 text-white border-0 hover:brightness-110'
            "
            @click="shadowStore.toggleDemo()"
          >
            <component
              :is="shadowStore.isDemoPlaying ? Square : Play"
              class="h-3.5 w-3.5 fill-current"
            />
            {{
              shadowStore.isDemoPlaying
                ? localeStore.t.shadowSculpture.demoStop
                : localeStore.t.shadowSculpture.demoStart
            }}
          </Button>
        </div>

        <!-- 废金属雕塑双轴角度调控 -->
        <div class="space-y-2">
          <div class="space-y-1">
            <div class="flex items-center justify-between text-xs">
              <span class="flex items-center gap-1.5 font-medium text-zinc-200">
                <Compass class="h-3.5 w-3.5 text-amber-400" />
                {{ localeStore.t.shadowSculpture.yawLabel }}
              </span>
              <span class="font-mono text-amber-300">{{ Math.round(shadowStore.yawDeg) }}°</span>
            </div>
            <Slider
              :model-value="shadowStore.yawDeg"
              :min="0"
              :max="360"
              :step="1"
              :aria-label="localeStore.t.shadowSculpture.yawLabel"
              @update:model-value="
                (v) => {
                  shadowStore.stopDemo()
                  shadowStore.yawDeg = v
                }
              "
            />
          </div>

          <div class="space-y-1">
            <div class="flex items-center justify-between text-xs">
              <span class="flex items-center gap-1.5 font-medium text-zinc-200">
                <Compass class="h-3.5 w-3.5 text-sky-400" />
                {{ localeStore.t.shadowSculpture.pitchLabel }}
              </span>
              <span class="font-mono text-sky-300">{{ Math.round(shadowStore.pitchDeg) }}°</span>
            </div>
            <Slider
              :model-value="shadowStore.pitchDeg"
              :min="0"
              :max="90"
              :step="1"
              :aria-label="localeStore.t.shadowSculpture.pitchLabel"
              @update:model-value="
                (v) => {
                  shadowStore.stopDemo()
                  shadowStore.pitchDeg = v
                }
              "
            />
          </div>
        </div>

        <Separator />

        <!-- 5 大预设一键揭秘 -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Camera class="h-3.5 w-3.5 text-emerald-400" />
              {{ localeStore.t.shadowSculpture.presetsTitle }}
            </span>
            <span class="text-[11px] text-zinc-400 truncate max-w-[140px]">{{
              currentPresetLabel
            }}</span>
          </div>
          <div class="grid grid-cols-2 gap-1.5">
            <button
              v-for="preset in SHADOW_ANGLE_PRESETS"
              :key="preset.id"
              type="button"
              :title="localeStore.isZh ? preset.description : preset.descriptionEn"
              class="flex items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
              :class="
                shadowStore.activePresetId === preset.id
                  ? 'border-amber-400/60 bg-amber-500/20 text-white shadow-sm'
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

        <!-- 两盏独立物理聚光灯控制台 -->
        <div class="space-y-2.5 text-xs">
          <!-- 主灯 Lamp A -->
          <div class="rounded-xl border border-amber-400/20 bg-amber-500/[0.05] p-2.5 space-y-2">
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 font-medium text-amber-200">
                <Sun class="h-3.5 w-3.5 text-amber-400" />
                {{ localeStore.t.shadowSculpture.lampALabel }}
              </span>
              <Switch
                v-model="shadowStore.lampAEnabled"
                :aria-label="localeStore.t.shadowSculpture.lampALabel"
              />
            </label>
            <div v-if="shadowStore.lampAEnabled" class="space-y-1.5 pt-0.5">
              <div class="flex items-center justify-between text-[11px] text-zinc-400">
                <span>{{ localeStore.t.shadowSculpture.intensityLabel }}</span>
                <span class="font-mono text-amber-300">{{ shadowStore.lampAIntensity }}%</span>
              </div>
              <Slider
                v-model="shadowStore.lampAIntensity"
                :min="0"
                :max="120"
                :step="2"
                :aria-label="localeStore.t.shadowSculpture.lampALabel"
              />
              <div class="flex items-center justify-between text-[11px] text-zinc-400">
                <span>{{ localeStore.t.shadowSculpture.warmthLabel }}</span>
                <span class="font-mono text-amber-300">{{ shadowStore.lampAWarmth }}%</span>
              </div>
              <Slider
                v-model="shadowStore.lampAWarmth"
                :min="0"
                :max="100"
                :step="2"
                :aria-label="localeStore.t.shadowSculpture.warmthLabel"
              />
            </div>
          </div>

          <!-- 侧灯 Lamp B -->
          <div class="rounded-xl border border-sky-400/20 bg-sky-500/[0.05] p-2.5 space-y-2">
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 font-medium text-sky-200">
                <LampCeiling class="h-3.5 w-3.5 text-sky-400" />
                {{ localeStore.t.shadowSculpture.lampBLabel }}
              </span>
              <Switch
                v-model="shadowStore.lampBEnabled"
                :aria-label="localeStore.t.shadowSculpture.lampBLabel"
              />
            </label>
            <div v-if="shadowStore.lampBEnabled" class="space-y-1.5 pt-0.5">
              <div class="flex items-center justify-between text-[11px] text-zinc-400">
                <span>{{ localeStore.t.shadowSculpture.intensityLabel }}</span>
                <span class="font-mono text-sky-300">{{ shadowStore.lampBIntensity }}%</span>
              </div>
              <Slider
                v-model="shadowStore.lampBIntensity"
                :min="0"
                :max="120"
                :step="2"
                :aria-label="localeStore.t.shadowSculpture.lampBLabel"
              />
              <div class="flex items-center justify-between text-[11px] text-zinc-400">
                <span>{{ localeStore.t.shadowSculpture.warmthLabel }}</span>
                <span class="font-mono text-sky-300">{{ shadowStore.lampBWarmth }}%</span>
              </div>
              <Slider
                v-model="shadowStore.lampBWarmth"
                :min="0"
                :max="100"
                :step="2"
                :aria-label="localeStore.t.shadowSculpture.warmthLabel"
              />
            </div>
          </div>

          <!-- 镜头距离 & 辅助开关 -->
          <div class="space-y-1 pt-1">
            <div class="flex items-center justify-between text-xs">
              <span class="flex items-center gap-1.5 font-medium text-zinc-200">
                <ZoomIn class="h-3.5 w-3.5 text-sky-400" />
                {{ localeStore.t.bridge.cameraDistance }}
              </span>
              <span class="font-mono text-sky-300">{{ shadowStore.cameraDistance }} m</span>
            </div>
            <Slider
              :model-value="shadowStore.cameraDistance"
              :min="2.6"
              :max="22"
              :step="0.2"
              :aria-label="localeStore.t.bridge.cameraDistance"
              @update:model-value="(v) => emit('changeDistance', v)"
            />
          </div>

          <div class="rounded-xl border border-white/10 bg-white/[0.04] p-2.5 space-y-2">
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 text-zinc-200">
                <Sparkles class="h-3.5 w-3.5 text-amber-300" />
                {{ localeStore.t.shadowSculpture.beamsLabel }}
              </span>
              <Switch
                v-model="shadowStore.beamsVisible"
                :aria-label="localeStore.t.shadowSculpture.beamsLabel"
              />
            </label>
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 text-zinc-200">
                <RefreshCw class="h-3.5 w-3.5 text-emerald-300" />
                {{ localeStore.t.shadowSculpture.autoSpinLabel }}
              </span>
              <Switch
                v-model="shadowStore.autoSpin"
                :aria-label="localeStore.t.shadowSculpture.autoSpinLabel"
              />
            </label>
          </div>
        </div>

        <p class="text-[11px] leading-relaxed text-zinc-400">
          {{ localeStore.t.shadowSculpture.controlsHint }}
        </p>
      </div>
    </Card>
  </transition>
</template>
