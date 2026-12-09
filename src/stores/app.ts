import { defineStore } from 'pinia'
import { ref } from 'vue'

/**
 * Candy 3D 全局应用状态管理（Pinia）
 * 控制 HUD 面板显隐、移动端菜单状态与画质/交互提示状态
 */
export const useAppStore = defineStore('app', () => {
  /** 是否显示场景控制面板（按 H 键或点击折叠按钮切换） */
  const hudVisible = ref(true)
  /** 移动端导航抽屉开关 */
  const mobileMenuOpen = ref(false)
  /** 是否显示键盘/触控操作提示胶囊 */
  const showControlsHint = ref(true)

  function toggleHud() {
    hudVisible.value = !hudVisible.value
  }

  function setHudVisible(val: boolean) {
    hudVisible.value = val
  }

  return {
    hudVisible,
    mobileMenuOpen,
    showControlsHint,
    toggleHud,
    setHudVisible,
  }
})
