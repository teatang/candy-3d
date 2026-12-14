import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  CAMERA_ASSEMBLIES,
  FILM_CAMERA_PRESETS,
  type FilmBodyFinish,
  type FilmStudioTheme,
} from '@/data/filmCameraData'

/**
 * 复古机械胶片相机爆炸图交互状态管理
 * - 支持爆炸拆解度（0% - 100%）、光圈 f/1.4 - f/16 实时开合、快门按动触发计数
 * - 支持一键编排演示模式（6 幕运镜、自动爆炸拆合、光圈开合、快门激发与涂装切换）
 * - 支持银黑/全黑露铜机身涂装、三大影棚布光主题、装配轴线与 3D 标注开关
 */
export const useFilmCameraStore = defineStore('filmCamera', () => {
  const explodeProgress = ref(78)
  const activePresetId = ref<string>('exploded')
  const cameraDistance = ref(72)
  const selectedPartId = ref<string | null>(null)
  const apertureClosure = ref(28)
  const bodyFinish = ref<FilmBodyFinish>('silver')
  const studioTheme = ref<FilmStudioTheme>('gallery')
  const showGuideLines = ref(true)
  const showLabels = ref(true)
  const autoRotate = ref(false)
  const shutterFireCount = ref(0)

  /** 一键演示模式状态 */
  const isDemoPlaying = ref(false)
  const demoStepIndex = ref(1)
  const demoTotalSteps = 6
  const demoProgress = ref(0)
  const demoCaptionZh = ref('')
  const demoCaptionEn = ref('')

  const currentPreset = computed(() =>
    FILM_CAMERA_PRESETS.find((p) => p.id === activePresetId.value) ?? null,
  )

  const selectedAssembly = computed(() =>
    CAMERA_ASSEMBLIES.find((a) => a.id === selectedPartId.value) ?? null,
  )

  const formattedFStop = computed(() => {
    const t = apertureClosure.value / 100
    const fVal = 1.4 * Math.pow(16 / 1.4, t)
    if (fVal < 10) return `f/${fVal.toFixed(1)}`
    return `f/${Math.round(fVal)}`
  })

  function setPreset(id: string) {
    activePresetId.value = id
  }

  function markCustomCamera() {
    activePresetId.value = 'custom'
  }

  function selectPart(id: string | null) {
    selectedPartId.value = id
  }

  function fireShutter() {
    shutterFireCount.value += 1
  }

  function startDemo() {
    isDemoPlaying.value = true
  }

  function stopDemo() {
    isDemoPlaying.value = false
    demoProgress.value = 0
  }

  function toggleDemo() {
    if (isDemoPlaying.value) {
      stopDemo()
    } else {
      startDemo()
    }
  }

  return {
    explodeProgress,
    activePresetId,
    cameraDistance,
    selectedPartId,
    apertureClosure,
    bodyFinish,
    studioTheme,
    showGuideLines,
    showLabels,
    autoRotate,
    shutterFireCount,
    isDemoPlaying,
    demoStepIndex,
    demoTotalSteps,
    demoProgress,
    demoCaptionZh,
    demoCaptionEn,
    currentPreset,
    selectedAssembly,
    formattedFStop,
    setPreset,
    markCustomCamera,
    selectPart,
    fireShutter,
    startDemo,
    stopDemo,
    toggleDemo,
  }
})
