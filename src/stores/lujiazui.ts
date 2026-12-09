import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { LUJIAZUI_CAMERA_PRESETS } from '@/data/lujiazuiPresets'

/**
 * 上海陆家嘴建筑群 3D 场景状态管理（Pinia）
 */
export const useLujiazuiStore = defineStore('lujiazui', () => {
  /** 一天中的时间（0 ~ 24 小时），默认蓝调黄昏 18.7，兼顾昼景建筑细节与夜色灯光秀 */
  const timeOfDay = ref(18.7)
  /** 浦江薄雾浓度（0 ~ 100） */
  const hazeDensity = ref(16)
  /** 陆家嘴夜景霓虹灯光秀开关 */
  const lightShowEnabled = ref(true)
  /** 当前机位预设 ID */
  const activePresetId = ref<string>('bund')
  /** 镜头距离（米） */
  const cameraDistance = ref(1360)
  /** 是否暂停江面游船动画 */
  const isPaused = ref(false)

  const currentPreset = computed(
    () => LUJIAZUI_CAMERA_PRESETS.find((p) => p.id === activePresetId.value) ?? null,
  )

  function setPreset(id: string) {
    activePresetId.value = id
  }

  function markCustomCamera() {
    activePresetId.value = 'custom'
  }

  return {
    timeOfDay,
    hazeDensity,
    lightShowEnabled,
    activePresetId,
    cameraDistance,
    isPaused,
    currentPreset,
    setPreset,
    markCustomCamera,
  }
})
