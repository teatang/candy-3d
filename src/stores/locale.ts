import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { MESSAGES, type Locale } from '@/i18n/messages'

const STORAGE_KEY = 'candy3d-locale'

/**
 * 读取本地持久化的语言偏好，默认中文
 */
function getInitialLocale(): Locale {
  if (typeof window !== 'undefined') {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    if (saved === 'zh' || saved === 'en') return saved
  }
  return 'zh'
}

/**
 * 全局中英文语言切换状态管理（Pinia）
 */
export const useLocaleStore = defineStore('locale', () => {
  const locale = ref<Locale>(getInitialLocale())

  const t = computed(() => MESSAGES[locale.value])

  const isZh = computed(() => locale.value === 'zh')

  function setLocale(next: Locale) {
    locale.value = next
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, next)
      document.documentElement.lang = next === 'zh' ? 'zh-CN' : 'en'
    }
  }

  function toggleLocale() {
    setLocale(locale.value === 'zh' ? 'en' : 'zh')
  }

  return {
    locale,
    t,
    isZh,
    setLocale,
    toggleLocale,
  }
})
