import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { CELESTIAL_BODIES, type SolarViewMode } from '@/data/solarSystemData'

/**
 * 交互太阳系 3D 场景状态管理（Pinia）
 * 管理当前选中天体、机位模式（受光面/晨昏线/极区/夜侧/细节）、模拟速度与各项开关
 */
export const useSolarStore = defineStore('solar', () => {
  /** 当前跟踪聚焦的天体 ID（默认聚焦地球，直观体验昼夜云层与月球系统） */
  const selectedBodyId = ref<string>('earth')
  /** 当前机位观察模式，若用户手动拖动接管则置为 null（保留自由环绕角度） */
  const activeViewMode = ref<SolarViewMode | null>('terminator')
  /** 是否暂停全部时间模拟 */
  const isPaused = ref(false)
  /** 模拟速度倍率（0.1x ~ 8x） */
  const timeScale = ref(1.0)
  /** 自转开关 */
  const showRotation = ref(true)
  /** 公转开关 */
  const showRevolution = ref(true)
  /** 轨道线开关 */
  const showOrbits = ref(true)
  /** 3D 投影标签开关 */
  const showLabels = ref(true)
  /** 火星-木星主小行星带开关 */
  const showAsteroidBelt = ref(true)
  /** 左侧目录抽屉开关（窄屏默认收起避免遮挡） */
  const catalogOpen = ref(true)
  /** 右侧百科信息面板开关 */
  const infoOpen = ref(true)
  /** 递增计数器，每次点击机位按钮强制触发一次相机飞行（即使模式名相同） */
  const flyTriggerNonce = ref(0)

  const selectedBody = computed(
    () => CELESTIAL_BODIES.find((b) => b.id === selectedBodyId.value) ?? CELESTIAL_BODIES[0],
  )

  const selectedIndex = computed(() =>
    CELESTIAL_BODIES.findIndex((b) => b.id === selectedBodyId.value),
  )

  function selectBody(id: string, preserveViewMode = true) {
    selectedBodyId.value = id
    if (!preserveViewMode || activeViewMode.value === null) {
      activeViewMode.value = id === 'sun' ? 'dayside' : 'terminator'
    }
    flyTriggerNonce.value += 1
  }

  function prevBody() {
    const idx = selectedIndex.value
    const nextIdx = (idx - 1 + CELESTIAL_BODIES.length) % CELESTIAL_BODIES.length
    selectBody(CELESTIAL_BODIES[nextIdx].id, true)
  }

  function nextBody() {
    const idx = selectedIndex.value
    const nextIdx = (idx + 1) % CELESTIAL_BODIES.length
    selectBody(CELESTIAL_BODIES[nextIdx].id, true)
  }

  function setViewMode(mode: SolarViewMode) {
    activeViewMode.value = mode
    flyTriggerNonce.value += 1
  }

  function markUserTakeover() {
    activeViewMode.value = null
  }

  return {
    selectedBodyId,
    activeViewMode,
    isPaused,
    timeScale,
    showRotation,
    showRevolution,
    showOrbits,
    showLabels,
    showAsteroidBelt,
    catalogOpen,
    infoOpen,
    flyTriggerNonce,
    selectedBody,
    selectedIndex,
    selectBody,
    prevBody,
    nextBody,
    setViewMode,
    markUserTakeover,
  }
})
