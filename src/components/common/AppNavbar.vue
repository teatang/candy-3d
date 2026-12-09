<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { Compass, Eye, EyeOff, Globe, Home, Menu, Sparkles, X } from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'
import Button from '@/components/ui/Button.vue'

/**
 * Candy 3D 全局顶部悬浮导航栏
 * - 自适应桌面与移动端尺寸（窄屏自动切换抽屉菜单）
 * - 3D 探索页提供一键隐藏/恢复 HUD 面板开关
 */
const route = useRoute()
const appStore = useAppStore()

const isScenePage = computed(() => route.name === 'golden-gate' || route.name === 'solar-system')

const navLinks = [
  { name: 'home', label: '首页展厅', to: '/', icon: Home },
  { name: 'golden-gate', label: '金门大桥', to: '/golden-gate', icon: Compass },
  { name: 'solar-system', label: '交互太阳系', to: '/solar-system', icon: Globe },
]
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
            <span class="text-sm font-bold tracking-wide text-white sm:text-base">Candy 3D</span>
            <span class="hidden rounded-full bg-white/10 px-1.5 py-0.5 text-[10px] text-pink-200 sm:inline">
              糖果3D模型
            </span>
          </div>
          <p class="hidden text-[10px] text-zinc-400 md:block">Real-Time WebGL 3D Gallery</p>
        </div>
      </RouterLink>

      <!-- 桌面导航链接 -->
      <nav class="hidden items-center gap-1 md:flex" aria-label="主导航">
        <RouterLink
          v-for="item in navLinks"
          :key="item.name"
          :to="item.to"
          class="flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-sm font-medium transition-all"
          :class="
            route.name === item.name
              ? 'bg-gradient-to-r from-pink-500/25 via-purple-500/20 to-sky-500/25 text-white border border-pink-400/30 shadow-inner'
              : 'text-zinc-300 hover:bg-white/10 hover:text-white'
          "
        >
          <component :is="item.icon" class="h-4 w-4" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <!-- 右侧操作区 -->
      <div class="flex items-center gap-1.5">
        <Button
          v-if="isScenePage"
          variant="secondary"
          size="sm"
          class="text-xs"
          :title="appStore.hudVisible ? '隐藏控制面板 (快捷键 H)' : '显示控制面板 (快捷键 H)'"
          @click="appStore.toggleHud()"
        >
          <component :is="appStore.hudVisible ? EyeOff : Eye" class="h-3.5 w-3.5" />
          <span class="hidden sm:inline">{{ appStore.hudVisible ? '隐藏面板' : '显示面板' }}</span>
        </Button>

        <!-- 移动端汉堡按钮 -->
        <Button
          variant="ghost"
          size="icon"
          class="md:hidden"
          aria-label="切换导航菜单"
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
        class="mx-auto mt-2 max-w-7xl rounded-2xl border border-white/12 bg-zinc-950/92 p-2 backdrop-blur-xl shadow-2xl pointer-events-auto md:hidden"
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
