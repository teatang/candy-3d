import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { BRIDGE_CAMERA_PRESETS } from '@/data/bridgePresets'

/**
 * 金门大桥 3D 场景状态管理（Pinia）
 * 统一管理昼夜时间、海雾浓度、海湾风浪、车流密度、航船速度、夜间亮灯、海鸥群飞、当前机位与镜头距离
 */
export const useBridgeStore = defineStore('bridge', () => {
  /** 一天中的时间（0 ~ 24 小时），默认黄金日落前晴昼 16.4 */
  const timeOfDay = ref(16.4)
  /** 海雾浓度百分比（0 ~ 100） */
  const fogDensity = ref(24)
  /** 海湾风浪强度百分比（0 ~ 100） */
  const waveIntensity = ref(38)
  /** 桥面车流密度百分比（0 ~ 100） */
  const trafficDensity = ref(68)
  /** 航船巡航速度百分比（0 ~ 200） */
  const vesselSpeed = ref(100)
  /** 桥塔夜景投光灯、桥面路灯与灯塔光束开关 */
  const floodlightsEnabled = ref(true)
  /** 海湾盘旋海鸥群开关 */
  const seagullsEnabled = ref(true)
  /** 当前选中的机位预设 ID，若用户手动拖动接管则置为 'custom' */
  const activePresetId = ref<string>('panorama')
  /** 当前镜头到焦点的距离（米） */
  const cameraDistance = ref(2120)
  /** 是否暂停动态模拟（车辆/船只/海鸥） */
  const isPaused = ref(false)

  const currentPreset = computed(
    () => BRIDGE_CAMERA_PRESETS.find((p) => p.id === activePresetId.value) ?? null,
  )

  /** 太阳高度归一化因子（-1 深夜 ~ +1 正午） */
  const daylightFactor = computed(() => {
    const rad = ((timeOfDay.value - 6) / 24) * Math.PI * 2
    return Math.sin(rad)
  })

  const isNight = computed(() => daylightFactor.value < 0.08)

  function setPreset(id: string) {
    activePresetId.value = id
  }

  function markCustomCamera() {
    activePresetId.value = 'custom'
  }

  return {
    timeOfDay,
    fogDensity,
    waveIntensity,
    trafficDensity,
    vesselSpeed,
    floodlightsEnabled,
    seagullsEnabled,
    activePresetId,
    cameraDistance,
    isPaused,
    currentPreset,
    daylightFactor,
    isNight,
    setPreset,
    markCustomCamera,
  }
})
