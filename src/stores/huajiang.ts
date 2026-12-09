import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { HUAJIANG_CAMERA_PRESETS } from '@/data/huajiangPresets'

/**
 * 花江峡谷大桥 3D 场景状态管理（Pinia）
 */
export const useHuajiangStore = defineStore('huajiang', () => {
  /** 一天中的时间（0 ~ 24 小时），默认清晨 7.4 点，展现喀斯特晨光与谷底云海 */
  const timeOfDay = ref(7.4)
  /** 峡谷云海与雾气浓度（0 ~ 100） */
  const fogDensity = ref(34)
  /** 桥面双向车流密度（0 ~ 100） */
  const trafficDensity = ref(65)
  /** 夜间桥塔泛光、航标与车灯开关 */
  const lightsEnabled = ref(true)
  /** 桥底 300m 高空人造水幕瀑布开关 */
  const waterfallEnabled = ref(true)
  /** 当前激活的机位预设 ID */
  const activePresetId = ref<string>('panorama')
  /** 当前镜头到目标点的距离（米） */
  const cameraDistance = ref(1640)
  /** 是否暂停车辆与云海漂浮动画 */
  const isPaused = ref(false)

  const currentPreset = computed(
    () => HUAJIANG_CAMERA_PRESETS.find((p) => p.id === activePresetId.value) ?? null,
  )

  function setPreset(id: string) {
    activePresetId.value = id
  }

  function markCustomCamera() {
    activePresetId.value = 'custom'
  }

  return {
    timeOfDay,
    fogDensity,
    trafficDensity,
    lightsEnabled,
    waterfallEnabled,
    activePresetId,
    cameraDistance,
    isPaused,
    currentPreset,
    setPreset,
    markCustomCamera,
  }
})
