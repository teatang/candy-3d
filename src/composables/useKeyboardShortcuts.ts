import { onMounted, onUnmounted } from 'vue'

/**
 * 场景键盘快捷键监听组合式函数
 * - 自动忽略输入框 / 文本域内的按键
 * - 支持多场景自定义热键映射与销毁时自动解绑
 */
export function useKeyboardShortcuts(handler: (e: KeyboardEvent) => void) {
  const onKeyDown = (e: KeyboardEvent) => {
    const target = e.target as HTMLElement | null
    if (
      target &&
      (target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.tagName === 'SELECT' ||
        target.isContentEditable)
    ) {
      return
    }
    handler(e)
  }

  onMounted(() => {
    window.addEventListener('keydown', onKeyDown)
  })

  onUnmounted(() => {
    window.removeEventListener('keydown', onKeyDown)
  })
}
