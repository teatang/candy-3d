<script setup lang="ts">
import { computed, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  Building2,
  Camera,
  Compass,
  Eye,
  EyeOff,
  Globe,
  Home,
  LampCeiling,
  Languages,
  Menu,
  Mountain,
  Sparkles,
  X,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import { useLocaleStore } from '@/stores/locale'
import Button from '@/components/ui/Button.vue'

/**
 * Candy 3D 全局顶部悬浮导航栏
 * - 支持全站中英文一键切换（中文 / EN）
 * - 自适应桌面与移动端尺寸（窄屏自动折叠抽屉）
 * - 3D 探索页提供一键隐藏/恢复 HUD 面板按钮
 */
const route = useRoute()
const appStore = useAppStore()
const localeStore = useLocaleStore()

const isScenePage = computed(
  () =>
    route.name === 'golden-gate' ||
    route.name === 'solar-system' ||
    route.name === 'film-camera' ||
    route.name === 'shadow-sculpture' ||
    route.name === 'lujiazui' ||
    route.name === 'huajiang-bridge',
)

const navLinks = computed(() => [
  { name: 'home', label: localeStore.t.nav.home, to: '/', icon: Home },
  { name: 'solar-system', label: localeStore.t.nav.solarSystem, to: '/solar-system', icon: Globe },
  {
    name: 'film-camera',
    label: localeStore.t.nav.filmCamera,
    to: '/film-camera',
    icon: Camera,
  },
  {
    name: 'shadow-sculpture',
    label: localeStore.t.nav.shadowSculpture,
    to: '/shadow-sculpture',
    icon: LampCeiling,
  },
  {
    name: 'huajiang-bridge',
    label: localeStore.t.nav.huajiang,
    to: '/huajiang-bridge',
    icon: Mountain,
  },
  { name: 'golden-gate', label: localeStore.t.nav.goldenGate, to: '/golden-gate', icon: Compass },
  { name: 'lujiazui', label: localeStore.t.nav.lujiazui, to: '/lujiazui', icon: Building2 },
])

// 语言或路由切换时同步刷新浏览器标签标题
watch(
  () => [route.name, localeStore.locale],
  () => {
    if (typeof document === 'undefined') return
    const titles = localeStore.t.pageTitles
    if (route.name === 'golden-gate') {
      document.title = titles.goldenGate
    } else if (route.name === 'solar-system') {
      document.title = titles.solarSystem
    } else if (route.name === 'film-camera') {
      document.title = titles.filmCamera
    } else if (route.name === 'shadow-sculpture') {
      document.title = titles.shadowSculpture
    } else if (route.name === 'lujiazui') {
      document.title = titles.lujiazui
    } else if (route.name === 'huajiang-bridge') {
      document.title = titles.huajiang
    } else {
      document.title = titles.home
    }
  },
  { immediate: true },
)
</script>

<template>
  <header
    class="fixed top-0 left-0 right-0 z-50 px-3 pt-3 sm:px-5 sm:pt-4 pointer-events-none"
  >
    <div
      class="mx-auto flex max-w-7xl items-center justify-between gap-2 rounded-2xl border border-white/12 bg-zinc-950/70 px-3 py-2 backdrop-blur-xl shadow-2xl pointer-events-auto"
    >
      <!-- 品牌标识 -->
      <RouterLink
        to="/"
        class="flex items-center gap-2.5 rounded-xl px-2 py-1 transition-opacity hover:opacity-90"
        @click="appStore.mobileMenuOpen = false"
      >
        <div
          class="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-pink-500 via-purple-500 to-sky-400 shadow-lg shadow-pink-500/30"
        >
          <Sparkles class="h-4 w-4 text-white" />
        </div>
        <div class="leading-tight">
          <div class="flex items-center gap-1.5">
            <span class="text-sm font-bold tracking-wide text-white sm:text-base">
              {{ localeStore.t.brand.name }}
            </span>
            <span class="hidden rounded-full bg-white/10 px-1.5 py-0.5 text-[10px] text-pink-200 sm:inline">
              {{ localeStore.t.brand.cnTag }}
            </span>
          </div>
          <p class="hidden text-[10px] text-zinc-400 md:block">{{ localeStore.t.brand.tagline }}</p>
        </div>
      </RouterLink>

      <!-- 桌面导航链接 -->
      <nav class="hidden items-center gap-0.5 lg:flex" aria-label="Main navigation">
        <RouterLink
          v-for="item in navLinks"
          :key="item.name"
          :to="item.to"
          class="flex items-center gap-1 rounded-xl px-2 xl:px-2.5 py-1.5 text-xs xl:text-[13px] font-medium whitespace-nowrap transition-all"
          :class="
            route.name === item.name
              ? 'bg-gradient-to-r from-pink-500/25 via-purple-500/20 to-sky-500/25 text-white border border-pink-400/30 shadow-inner'
              : 'text-zinc-300 hover:bg-white/10 hover:text-white'
          "
        >
          <component :is="item.icon" class="h-3.5 w-3.5 xl:h-4 xl:w-4" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <!-- 右侧操作区：中英文切换 + HUD 开关 + 移动端菜单 -->
      <div class="flex items-center gap-1.5">
        <Button
          variant="outline"
          size="sm"
          class="h-8 px-2.5 text-xs font-semibold"
          :title="localeStore.t.nav.langSwitchTitle"
          @click="localeStore.toggleLocale()"
        >
          <Languages class="h-3.5 w-3.5 text-sky-300" />
          <span>{{ localeStore.t.nav.langSwitch }}</span>
        </Button>

        <Button
          v-if="isScenePage"
          variant="secondary"
          size="sm"
          class="h-8 text-xs"
          :title="appStore.hudVisible ? localeStore.t.nav.hideHudTitle : localeStore.t.nav.showHudTitle"
          @click="appStore.toggleHud()"
        >
          <component :is="appStore.hudVisible ? EyeOff : Eye" class="h-3.5 w-3.5" />
          <span class="hidden sm:inline">
            {{ appStore.hudVisible ? localeStore.t.nav.hideHud : localeStore.t.nav.showHud }}
          </span>
        </Button>

        <!-- 移动端汉堡按钮 -->
        <Button
          variant="ghost"
          size="icon"
          class="h-8 w-8 lg:hidden"
          :aria-label="localeStore.t.nav.menuAria"
          @click="appStore.mobileMenuOpen = !appStore.mobileMenuOpen"
        >
          <component :is="appStore.mobileMenuOpen ? X : Menu" class="h-5 w-5" />
        </Button>
      </div>
    </div>

    <!-- 移动端折叠菜单 -->
    <transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 -translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 -translate-y-2"
    >
      <div
        v-if="appStore.mobileMenuOpen"
        class="mx-auto mt-2 max-w-7xl rounded-2xl border border-white/12 bg-zinc-950/92 p-2 backdrop-blur-xl shadow-2xl pointer-events-auto lg:hidden"
      >
        <RouterLink
          v-for="item in navLinks"
          :key="item.name"
          :to="item.to"
          class="flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors"
          :class="
            route.name === item.name
              ? 'bg-pink-500/20 text-white border border-pink-400/25'
              : 'text-zinc-300 hover:bg-white/10'
          "
          @click="appStore.mobileMenuOpen = false"
        >
          <component :is="item.icon" class="h-4 w-4 text-pink-300" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </div>
    </transition>
  </header>
</template>
