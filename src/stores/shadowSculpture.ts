import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { SHADOW_ANGLE_PRESETS } from '@/data/shadowSculptureData'

/**
 * 影子雕塑 3D 美术馆状态管理
 * - 废金属雕塑水平旋转 (yawDeg 0°–360°) 与俯仰倾角 (pitchDeg 0°–90°)
 * - 两盏独立物理聚光灯：暖金主灯 (Lamp A) 与冷月白侧灯 (Lamp B) 的开关、亮度与色温调节
 * - 空气微尘光束与一键循迹演示状态
 */
export const useShadowSculptureStore = defineStore('shadowSculpture', () => {
  /** 废金属水平旋转角度（0° - 360°） */
  const yawDeg = ref(0)

  /** 废金属俯仰翻转角度（0° - 90°） */
  const pitchDeg = ref(0)

  /** 聚光灯 A（暖琥珀色调 #ffdfa8，照向主/右侧展墙） */
  const lampAEnabled = ref(true)
  const lampAIntensity = ref(95)
  const lampAWarmth = ref(65) // 默认偏暖琥珀 #ffdfa8

  /** 聚光灯 B（冷月光色调 #b8dcff，照向左侧展墙） */
  const lampBEnabled = ref(true)
  const lampBIntensity = ref(92)
  const lampBWarmth = ref(10) // 默认偏冷月光 #b8dcff

  /** 是否开启空气微尘体积光束锥 */
  const beamsVisible = ref(true)

  /** 是否持续缓速自动旋转废金属寻找动物影 */
  const autoSpin = ref(false)

  /** 当前机位/状态预设 */
  const activePresetId = ref('dual-magic')

  /** 镜头距离 */
  const cameraDistance = ref(13)

  /** 一键演示状态 */
  const isDemoPlaying = ref(false)
  const demoStep = ref(1)
  const demoProgress = ref(0)
  const demoCaptionZh = ref('')
  const demoCaptionEn = ref('')

  const currentPreset = computed(() =>
    SHADOW_ANGLE_PRESETS.find((p) => p.id === activePresetId.value) ?? null,
  )

  /** 实时估算当前废金属朝向是否接近某个经典动物剪影角度 */
  const activeSilhouetteHint = computed(() => {
    const normYaw = ((yawDeg.value % 360) + 360) % 360
    const p = pitchDeg.value

    if (p > 74) {
      return {
        matched: true,
        zh: '🦅 已对齐俯仰轴：主墙显现「翱翔雄鹰」',
        en: '🦅 Aligned · Back Wall: Soaring Eagle',
      }
    }
    if (p < 14 && (normYaw < 14 || normYaw > 346)) {
      return {
        matched: true,
        zh: '🦌🐘 0° 双影共振：主墙雄鹿 × 侧墙巨象',
        en: '🦌🐘 0° Sync · Stag (Back) & Elephant (Side)',
      }
    }
    if (p < 14 && Math.abs(normYaw - 90) < 14) {
      return {
        matched: true,
        zh: '🐘🦌 90° 换位共振：主墙巨象 × 侧墙雄鹿',
        en: '🐘🦌 90° Swap · Elephant (Back) & Stag (Side)',
      }
    }
    if (p < 14 && Math.abs(normYaw - 180) < 14) {
      return {
        matched: true,
        zh: '🦌🐘 180° 镜像剪影：对称雄鹿 × 巨象',
        en: '🦌🐘 180° Mirror · Inverted Stag & Elephant',
      }
    }
    if (p < 14 && Math.abs(normYaw - 270) < 14) {
      return {
        matched: true,
        zh: '🐘🦌 270° 镜像剪影：巨象 × 雄鹿',
        en: '🐘🦌 270° Mirror · Inverted Elephant & Stag',
      }
    }
    return {
      matched: false,
      zh: '⚙️ 混沌废金属态（旋转 0° / 90° 或俯仰 90° 唤醒剪影）',
      en: '⚙️ Raw Scrap Chaos (Dial 0°/90° Yaw or 90° Pitch)',
    }
  })

  function applyPreset(id: string) {
    const p = SHADOW_ANGLE_PRESETS.find((item) => item.id === id)
    activePresetId.value = id
    if (!p) return
    yawDeg.value = p.yawDeg
    pitchDeg.value = p.pitchDeg
    lampAEnabled.value = p.lampAOn
    lampBEnabled.value = p.lampBOn
  }

  function markCustomCamera() {
    activePresetId.value = 'custom'
  }

  function startDemo() {
    isDemoPlaying.value = true
  }

  function stopDemo() {
    isDemoPlaying.value = false
    demoProgress.value = 0
  }

  function toggleDemo() {
    if (isDemoPlaying.value) stopDemo()
    else startDemo()
  }

  return {
    yawDeg,
    pitchDeg,
    lampAEnabled,
    lampAIntensity,
    lampAWarmth,
    lampBEnabled,
    lampBIntensity,
    lampBWarmth,
    beamsVisible,
    autoSpin,
    activePresetId,
    cameraDistance,
    isDemoPlaying,
    demoStep,
    demoProgress,
    demoCaptionZh,
    demoCaptionEn,
    currentPreset,
    activeSilhouetteHint,
    applyPreset,
    markCustomCamera,
    startDemo,
    stopDemo,
    toggleDemo,
  }
})
