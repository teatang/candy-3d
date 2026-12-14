<script setup lang="ts">
import { computed } from 'vue'
import {
  Aperture,
  Camera,
  Eye,
  Layers,
  Palette,
  Play,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Square,
  Tag,
  X,
  ZoomIn,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useFilmCameraStore } from '@/stores/filmCamera'
import { useLocaleStore } from '@/stores/locale'
import {
  CAMERA_ASSEMBLIES,
  FILM_CAMERA_PRESETS,
  STUDIO_THEMES,
  type FilmStudioTheme,
} from '@/data/filmCameraData'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import Separator from '@/components/ui/Separator.vue'
import Slider from '@/components/ui/Slider.vue'
import Switch from '@/components/ui/Switch.vue'

/**
 * 复古机械胶片相机爆炸图控制面板（支持中英文）
 * 提供爆炸拆解度、快捷拆合状态、快门释放与过片动作、光圈 f/1.4-f/16 调节、
 * 机身涂装（经典银黑/全黑露铜）、影棚布光、零件点选拆解详情与镜头控制
 */
const emit = defineEmits<{
  selectPreset: [id: string]
  changeDistance: [distance: number]
  selectPart: [id: string | null]
}>()

const appStore = useAppStore()
const filmStore = useFilmCameraStore()
const localeStore = useLocaleStore()

const currentPresetLabel = computed(() => {
  const preset = filmStore.currentPreset
  if (!preset) return localeStore.t.bridge.freeExploring
  return localeStore.isZh ? preset.label : preset.labelEn
})

const studioOptions: FilmStudioTheme[] = ['gallery', 'daylight', 'darkroom']
</script>

<template>
  <!-- 左上角标题胶囊 -->
  <div class="pointer-events-none fixed left-5 top-24 z-30 hidden lg:block">
    <div
      class="inline-flex items-center gap-2.5 rounded-2xl border border-white/12 bg-zinc-950/70 px-4 py-2 backdrop-blur-xl shadow-xl"
    >
      <Camera class="h-4 w-4 text-amber-400" />
      <div>
        <h1 class="text-sm font-bold text-white leading-none">{{ localeStore.t.filmCamera.title }}</h1>
        <p class="mt-1 text-[11px] text-zinc-400">{{ localeStore.t.filmCamera.subtitle }}</p>
      </div>
    </div>
  </div>

  <!-- 右上角/顶部中央自动演示字幕与进度胶囊（仅一键演示期间显现） -->
  <transition
    enter-active-class="transition duration-250 ease-out"
    enter-from-class="opacity-0 -translate-y-2"
    enter-to-class="opacity-100 translate-y-0"
    leave-active-class="transition duration-200 ease-in"
    leave-from-class="opacity-100 translate-y-0"
    leave-to-class="opacity-0 -translate-y-2"
  >
    <div
      v-if="filmStore.isDemoPlaying"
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
                {{ localeStore.t.filmCamera.demoStagePrefix }} {{ filmStore.demoStepIndex }}/{{ filmStore.demoTotalSteps }}
              </span>
            </div>
            <p class="text-xs leading-snug font-medium text-white">
              {{ localeStore.isZh ? filmStore.demoCaptionZh : filmStore.demoCaptionEn }}
            </p>
          </div>
          <button
            type="button"
            class="inline-flex shrink-0 items-center gap-1 rounded-lg border border-rose-400/40 bg-rose-500/20 px-2 py-1 text-[11px] font-medium text-rose-100 hover:bg-rose-500/35 cursor-pointer"
            @click="filmStore.stopDemo()"
          >
            <Square class="h-2.5 w-2.5 fill-current" />
            {{ localeStore.t.filmCamera.demoStopBtn }}
          </button>
        </div>
        <div class="mt-2 h-1 w-full overflow-hidden rounded-full bg-white/10">
          <div
            class="h-full rounded-full bg-gradient-to-r from-amber-400 via-orange-400 to-rose-400 transition-[width] duration-150"
            :style="{ width: `${filmStore.demoProgress}%` }"
          />
        </div>
      </div>
    </div>
  </transition>

  <!-- 左下角选中零件工程拆解信息浮卡（选中有 3D 零件时呈现） -->
  <transition
    enter-active-class="transition duration-200 ease-out"
    enter-from-class="opacity-0 translate-y-3"
    enter-to-class="opacity-100 translate-y-0"
    leave-active-class="transition duration-150 ease-in"
    leave-from-class="opacity-100 translate-y-0"
    leave-to-class="opacity-0 translate-y-3"
  >
    <Card
      v-if="appStore.hudVisible && filmStore.selectedAssembly"
      class="fixed left-3 right-3 bottom-[45vh] sm:right-auto sm:bottom-5 sm:left-5 sm:w-[340px] z-30 p-3.5 shadow-2xl border-amber-400/35 bg-zinc-950/85"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2">
          <span
            class="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-amber-400 text-xs font-bold text-zinc-950 font-mono"
          >
            {{ filmStore.selectedAssembly.step }}
          </span>
          <div>
            <div class="text-xs font-bold text-white leading-tight">
              {{
                localeStore.isZh
                  ? filmStore.selectedAssembly.zh.name
                  : filmStore.selectedAssembly.en.name
              }}
            </div>
            <div class="text-[11px] text-amber-300/90">
              {{
                localeStore.isZh
                  ? filmStore.selectedAssembly.zh.subsystem
                  : filmStore.selectedAssembly.en.subsystem
              }}
            </div>
          </div>
        </div>
        <button
          type="button"
          class="rounded-lg p-1 text-zinc-400 hover:bg-white/10 hover:text-white cursor-pointer"
          :aria-label="localeStore.t.filmCamera.clearSelection"
          @click="emit('selectPart', null)"
        >
          <X class="h-3.5 w-3.5" />
        </button>
      </div>

      <div class="mt-2.5 rounded-xl border border-white/10 bg-white/[0.04] px-2.5 py-1.5 text-[11px]">
        <span class="text-zinc-400">{{ localeStore.t.filmCamera.materialLabel }}{{ localeStore.isZh ? '：' : ': ' }}</span>
        <span class="text-zinc-200 font-medium">
          {{
            localeStore.isZh
              ? filmStore.selectedAssembly.zh.material
              : filmStore.selectedAssembly.en.material
          }}
        </span>
      </div>

      <p class="mt-2 text-xs leading-relaxed text-zinc-300">
        {{
          localeStore.isZh
            ? filmStore.selectedAssembly.zh.summary
            : filmStore.selectedAssembly.en.summary
        }}
      </p>
    </Card>
  </transition>

  <!-- 右侧可折叠/自适应总控抽屉 -->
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
      class="fixed bottom-3 left-3 right-3 z-30 max-h-[42vh] overflow-y-auto p-3.5 sm:p-4 sm:bottom-5 sm:left-auto sm:right-5 sm:top-24 sm:max-h-[calc(100vh-7.5rem)] sm:w-[364px]"
    >
      <div class="space-y-3.5">
        <!-- 顶部徽章与快捷重置/一键演示/快门触发 -->
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <Badge variant="amber">{{ localeStore.t.filmCamera.panelBadge }}</Badge>
            <div class="flex items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                class="h-7 px-2 text-xs"
                :title="localeStore.t.bridge.resetTip"
                @click="emit('selectPreset', 'exploded')"
              >
                <RotateCcw class="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-1.5">
            <Button
              :variant="filmStore.isDemoPlaying ? 'secondary' : 'candy'"
              size="sm"
              class="h-8 text-xs font-semibold shadow-lg"
              :class="
                filmStore.isDemoPlaying
                  ? 'bg-rose-500/25 text-rose-100 border border-rose-400/50 hover:bg-rose-500/35'
                  : 'bg-gradient-to-r from-amber-500 via-orange-500 to-rose-500 text-white border-0 hover:brightness-110'
              "
              :title="localeStore.t.filmCamera.demoTip"
              @click="filmStore.toggleDemo()"
            >
              <component :is="filmStore.isDemoPlaying ? Square : Play" class="h-3.5 w-3.5 fill-current" />
              {{
                filmStore.isDemoPlaying
                  ? localeStore.t.filmCamera.demoStopBtn
                  : localeStore.t.filmCamera.demoBtn
              }}
            </Button>

            <Button
              variant="secondary"
              size="sm"
              class="h-8 text-xs bg-white/10 text-amber-200 border border-amber-400/35 hover:bg-amber-500/25"
              :title="localeStore.t.filmCamera.fireShutterTip"
              @click="filmStore.fireShutter()"
            >
              <Sparkles class="h-3.5 w-3.5 text-amber-300" />
              {{ localeStore.t.filmCamera.fireShutterBtn }}
            </Button>
          </div>
        </div>

        <!-- 爆炸拆解度控制 -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Layers class="h-3.5 w-3.5 text-amber-400" />
              {{ localeStore.t.filmCamera.explodeLabel }}
            </span>
            <span class="font-mono text-amber-300">{{ filmStore.explodeProgress }}%</span>
          </div>
          <Slider
            v-model="filmStore.explodeProgress"
            :min="0"
            :max="100"
            :step="1"
            :aria-label="localeStore.t.filmCamera.explodeLabel"
          />
          <div class="grid grid-cols-3 gap-1.5 pt-0.5">
            <button
              type="button"
              class="rounded-lg border py-1 text-[11px] transition cursor-pointer"
              :class="
                filmStore.explodeProgress <= 5
                  ? 'border-amber-400/60 bg-amber-500/20 text-amber-100'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
              "
              @click="() => { filmStore.stopDemo(); filmStore.explodeProgress = 0 }"
            >
              {{ localeStore.t.filmCamera.stateAssembled }}
            </button>
            <button
              type="button"
              class="rounded-lg border py-1 text-[11px] transition cursor-pointer"
              :class="
                filmStore.explodeProgress > 35 && filmStore.explodeProgress < 65
                  ? 'border-amber-400/60 bg-amber-500/20 text-amber-100'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
              "
              @click="() => { filmStore.stopDemo(); filmStore.explodeProgress = 48 }"
            >
              {{ localeStore.t.filmCamera.stateHalf }}
            </button>
            <button
              type="button"
              class="rounded-lg border py-1 text-[11px] transition cursor-pointer"
              :class="
                filmStore.explodeProgress >= 88
                  ? 'border-amber-400/60 bg-amber-500/20 text-amber-100'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
              "
              @click="() => { filmStore.stopDemo(); filmStore.explodeProgress = 100 }"
            >
              {{ localeStore.t.filmCamera.stateFull }}
            </button>
          </div>
        </div>

        <!-- 十片光圈叶片实时开合 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Aperture class="h-3.5 w-3.5 text-sky-400" />
              {{ localeStore.t.filmCamera.apertureLabel }}
            </span>
            <span class="font-mono text-sky-300">{{ filmStore.formattedFStop }}</span>
          </div>
          <Slider
            v-model="filmStore.apertureClosure"
            :min="0"
            :max="100"
            :step="2"
            :aria-label="localeStore.t.filmCamera.apertureLabel"
          />
        </div>

        <Separator />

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
              v-for="preset in FILM_CAMERA_PRESETS"
              :key="preset.id"
              type="button"
              :title="localeStore.isZh ? preset.description : preset.descriptionEn"
              class="flex items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs transition-all cursor-pointer"
              :class="
                filmStore.activePresetId === preset.id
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

        <!-- 镜头距离 -->
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <ZoomIn class="h-3.5 w-3.5 text-sky-400" />
              {{ localeStore.t.bridge.cameraDistance }}
            </span>
            <span class="font-mono text-sky-300">{{ filmStore.cameraDistance }} cm</span>
          </div>
          <Slider
            :model-value="filmStore.cameraDistance"
            :min="12"
            :max="120"
            :step="1"
            :aria-label="localeStore.t.bridge.cameraDistance"
            @update:model-value="(v) => emit('changeDistance', v)"
          />
        </div>

        <Separator />

        <!-- 机身涂装 & 影棚布光 -->
        <div class="space-y-2.5 text-xs">
          <div class="flex items-center justify-between gap-2">
            <span class="flex items-center gap-1.5 font-medium text-zinc-200">
              <Palette class="h-3.5 w-3.5 text-pink-400" />
              {{ localeStore.t.filmCamera.finishLabel }}
            </span>
            <div class="grid grid-cols-2 gap-1 rounded-lg bg-white/5 p-0.5 border border-white/10">
              <button
                type="button"
                class="rounded-md px-2 py-0.5 text-[11px] transition cursor-pointer"
                :class="
                  filmStore.bodyFinish === 'silver'
                    ? 'bg-zinc-200 text-zinc-950 font-semibold'
                    : 'text-zinc-300 hover:text-white'
                "
                @click="() => { filmStore.stopDemo(); filmStore.bodyFinish = 'silver' }"
              >
                {{ localeStore.t.filmCamera.finishSilver }}
              </button>
              <button
                type="button"
                class="rounded-md px-2 py-0.5 text-[11px] transition cursor-pointer"
                :class="
                  filmStore.bodyFinish === 'black'
                    ? 'bg-amber-500/80 text-zinc-950 font-semibold'
                    : 'text-zinc-300 hover:text-white'
                "
                @click="() => { filmStore.stopDemo(); filmStore.bodyFinish = 'black' }"
              >
                {{ localeStore.t.filmCamera.finishBlack }}
              </button>
            </div>
          </div>

          <div class="space-y-1.5">
            <span class="text-zinc-300 font-medium">{{ localeStore.t.filmCamera.studioLabel }}</span>
            <div class="grid grid-cols-3 gap-1.5">
              <button
                v-for="themeKey in studioOptions"
                :key="themeKey"
                type="button"
                class="rounded-lg border py-1 text-[11px] transition cursor-pointer"
                :class="
                  filmStore.studioTheme === themeKey
                    ? 'border-sky-400/60 bg-sky-500/20 text-sky-100'
                    : 'border-white/10 bg-white/5 text-zinc-300 hover:bg-white/10'
                "
                @click="filmStore.studioTheme = themeKey"
              >
                {{
                  localeStore.isZh
                    ? STUDIO_THEMES[themeKey].labelZh
                    : STUDIO_THEMES[themeKey].labelEn
                }}
              </button>
            </div>
          </div>

          <!-- 辅助功能开关 -->
          <div class="rounded-xl border border-white/10 bg-white/[0.04] p-2.5 space-y-2">
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 text-zinc-200">
                <Eye class="h-3.5 w-3.5 text-amber-300" />
                {{ localeStore.t.filmCamera.guidesLabel }}
              </span>
              <Switch
                v-model="filmStore.showGuideLines"
                :aria-label="localeStore.t.filmCamera.guidesLabel"
              />
            </label>
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 text-zinc-200">
                <Tag class="h-3.5 w-3.5 text-sky-300" />
                {{ localeStore.t.filmCamera.labelsLabel }}
              </span>
              <Switch
                v-model="filmStore.showLabels"
                :aria-label="localeStore.t.filmCamera.labelsLabel"
              />
            </label>
            <label class="flex items-center justify-between gap-2 cursor-pointer select-none">
              <span class="flex items-center gap-1.5 text-zinc-200">
                <RefreshCw class="h-3.5 w-3.5 text-emerald-300" />
                {{ localeStore.t.filmCamera.autoRotateLabel }}
              </span>
              <Switch
                v-model="filmStore.autoRotate"
                :aria-label="localeStore.t.filmCamera.autoRotateLabel"
              />
            </label>
          </div>
        </div>

        <Separator />

        <!-- 14 大机械总成交互点选目录 -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-zinc-200">
              {{ localeStore.t.filmCamera.partsIndexTitle }}
            </span>
            <button
              v-if="filmStore.selectedPartId"
              type="button"
              class="text-[11px] text-amber-300 hover:underline cursor-pointer"
              @click="emit('selectPart', null)"
            >
              {{ localeStore.t.filmCamera.clearSelection }}
            </button>
          </div>
          <div class="grid grid-cols-2 gap-1 max-h-36 overflow-y-auto pr-0.5">
            <button
              v-for="part in CAMERA_ASSEMBLIES"
              :key="part.id"
              type="button"
              class="flex items-center gap-1.5 rounded-lg border px-2 py-1 text-left text-[11px] transition cursor-pointer"
              :class="
                filmStore.selectedPartId === part.id
                  ? 'border-amber-400/70 bg-amber-500/25 text-white'
                  : 'border-white/8 bg-white/[0.03] text-zinc-300 hover:bg-white/10'
              "
              @click="emit('selectPart', part.id === filmStore.selectedPartId ? null : part.id)"
            >
              <span class="font-mono text-[10px] text-amber-400/90">{{ part.step }}</span>
              <span class="truncate">{{ localeStore.isZh ? part.zh.name : part.en.name }}</span>
            </button>
          </div>
        </div>

        <p class="text-[11px] leading-relaxed text-zinc-400">
          {{ localeStore.t.filmCamera.controlsHint }}
        </p>
      </div>
    </Card>
  </transition>
</template>
