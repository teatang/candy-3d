<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import gsap from 'gsap'
import {
  ArrowRight,
  Compass,
  Globe,
  Keyboard,
  MousePointerClick,
  Orbit,
  Smartphone,
  Sparkles,
  SunMoon,
  Video,
} from 'lucide-vue-next'
import { SCENE_SHOWCASE_ITEMS } from '@/data/scenes'
import { useLocaleStore } from '@/stores/locale'
import HeroCanvas from '@/components/home/HeroCanvas.vue'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'

/**
 * Candy 3D 焕新酷炫首页
 * - 彻底隐藏所有底层技术实现细节，聚焦沉浸式体验与视觉美学
 * - 融合 GSAP 编排入场动效、极光呼吸光晕、流光扫掠卡片、无限跑马灯预告与鼠标聚光追踪
 * - 完整支持中英文实时切换
 */
const localeStore = useLocaleStore()
const pageRef = ref<HTMLElement | null>(null)
const spotlightPos = ref({ x: 50, y: 25 })

function handleHeroMouseMove(e: MouseEvent) {
  spotlightPos.value = {
    x: (e.clientX / window.innerWidth) * 100,
    y: (e.clientY / window.innerHeight) * 100,
  }
}

const localizedShowcase = computed(() =>
  SCENE_SHOWCASE_ITEMS.map((item) => ({
    ...item,
    localeData: item.content[localeStore.locale],
  })),
)

const pillarIcons = [SunMoon, Video, Orbit, Smartphone]

const localizedPillars = computed(() =>
  localeStore.t.home.pillars.map((p, idx) => ({
    ...p,
    icon: pillarIcons[idx % pillarIcons.length],
  })),
)

onMounted(() => {
  // GSAP 首页多层次节奏入场动画
  const ctx = gsap.context(() => {
    gsap.from('.hero-stagger', {
      y: 28,
      opacity: 0,
      duration: 0.8,
      stagger: 0.1,
      ease: 'power3.out',
      clearProps: 'transform,opacity',
    })

    gsap.from('.hero-stage-card', {
      scale: 0.94,
      opacity: 0,
      duration: 0.95,
      delay: 0.15,
      ease: 'power3.out',
      clearProps: 'transform,opacity',
    })

    gsap.from('.showcase-card-anim', {
      y: 26,
      opacity: 0,
      duration: 0.75,
      stagger: 0.12,
      delay: 0.28,
      ease: 'power2.out',
      clearProps: 'transform,opacity',
    })
  }, pageRef.value ?? undefined)

  return () => ctx.revert()
})
</script>

<template>
  <main
    ref="pageRef"
    class="relative min-h-screen overflow-x-hidden bg-[#060510] pb-20 pt-24 sm:pt-28"
    @mousemove="handleHeroMouseMove"
  >
    <!-- 动态极光氛围背景与鼠标聚光追踪 -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div
        class="absolute inset-0 transition-opacity duration-300"
        :style="{
          background: `radial-gradient(620px circle at ${spotlightPos.x}% ${spotlightPos.y}%, rgba(236, 72, 153, 0.14), rgba(56, 189, 248, 0.06) 40%, transparent 72%)`,
        }"
      />
      <div
        class="animate-aurora-slow absolute -top-40 left-1/5 h-[520px] w-[520px] rounded-full bg-pink-600/22 blur-[135px]"
      />
      <div
        class="animate-aurora-slow absolute top-1/3 -right-24 h-[480px] w-[480px] rounded-full bg-sky-500/20 blur-[135px]"
        style="animation-delay: -4s"
      />
      <div
        class="animate-aurora-slow absolute bottom-0 left-0 h-[420px] w-[500px] rounded-full bg-purple-600/18 blur-[135px]"
        style="animation-delay: -7s"
      />
      <!-- 细微透视光格纹理 -->
      <div
        class="absolute inset-0 opacity-[0.06]"
        style="
          background-image: linear-gradient(to right, #fff 1px, transparent 1px),
            linear-gradient(to bottom, #fff 1px, transparent 1px);
          background-size: 52px 52px;
        "
      />
    </div>

    <div class="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
      <!-- Hero 主视觉区域 -->
      <section class="grid items-center gap-8 lg:grid-cols-12 lg:gap-10">
        <div class="space-y-6 lg:col-span-6">
          <div class="hero-stagger flex flex-wrap items-center gap-2">
            <Badge variant="default" class="animate-float-gentle">
              <Sparkles class="h-3.5 w-3.5" />
              {{ localeStore.t.home.heroBadge }}
            </Badge>
            <Badge variant="sky">{{ localeStore.t.home.heroSeason }}</Badge>
          </div>

          <h1
            class="hero-stagger text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.12]"
          >
            {{ localeStore.t.home.heroTitleLine1 }}
            <span class="candy-text-gradient block mt-1.5">
              {{ localeStore.t.home.heroTitleLine2 }}
            </span>
          </h1>

          <p class="hero-stagger max-w-xl text-base leading-relaxed text-zinc-300 sm:text-lg">
            {{ localeStore.t.home.heroDesc }}
          </p>

          <div class="hero-stagger flex flex-wrap items-center gap-3 pt-1">
            <RouterLink to="/solar-system">
              <Button
                variant="candy"
                size="lg"
                class="group relative overflow-hidden"
              >
                <span
                  class="animate-shimmer-sweep pointer-events-none absolute inset-y-0 left-0 w-16 bg-white/25 blur-sm"
                />
                <Globe class="h-4 w-4 transition-transform group-hover:rotate-12" />
                {{ localeStore.t.home.ctaSecondary }}
                <ArrowRight class="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Button>
            </RouterLink>
            <RouterLink to="/golden-gate">
              <Button variant="outline" size="lg" class="group">
                <Compass class="h-4 w-4 text-orange-400" />
                {{ localeStore.t.home.ctaPrimary }}
              </Button>
            </RouterLink>
          </div>

          <!-- 多端交互提示条 -->
          <div class="hero-stagger flex flex-wrap items-center gap-4 pt-2 text-xs text-zinc-400">
            <span class="inline-flex items-center gap-1.5">
              <MousePointerClick class="h-3.5 w-3.5 text-pink-400" />
              {{ localeStore.t.home.inputMouse }}
            </span>
            <span class="inline-flex items-center gap-1.5">
              <Smartphone class="h-3.5 w-3.5 text-sky-400" />
              {{ localeStore.t.home.inputTouch }}
            </span>
            <span class="inline-flex items-center gap-1.5">
              <Keyboard class="h-3.5 w-3.5 text-purple-400" />
              {{ localeStore.t.home.inputKeyboard }}
            </span>
          </div>
        </div>

        <!-- 右侧实时 3D 主视觉交互舞台 -->
        <div class="hero-stage-card lg:col-span-6">
          <div
            class="group relative h-[350px] sm:h-[430px] lg:h-[480px] w-full overflow-hidden rounded-3xl border border-white/15 bg-gradient-to-b from-purple-950/35 via-zinc-950/75 to-sky-950/35 shadow-2xl transition-colors duration-500 hover:border-pink-400/35"
          >
            <!-- 舞台顶部柔光环 -->
            <div
              class="pointer-events-none absolute -top-24 left-1/2 h-48 w-72 -translate-x-1/2 rounded-full bg-pink-500/20 blur-3xl transition-opacity duration-500 group-hover:opacity-90"
            />
            <HeroCanvas />
            <div
              class="pointer-events-none absolute bottom-3 left-3 right-3 flex items-center justify-between rounded-xl border border-white/12 bg-black/50 px-3.5 py-2 text-xs text-zinc-200 backdrop-blur-md"
            >
              <span class="flex items-center gap-2">
                <span class="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                {{ localeStore.t.home.stageBadge }}
              </span>
              <span class="hidden sm:inline text-zinc-400">
                {{ localeStore.t.home.stageHint }}
              </span>
            </div>
          </div>
        </div>
      </section>

      <!-- 流动预告跑马灯彩带 -->
      <section
        class="mt-14 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03] py-3 backdrop-blur-md"
      >
        <div class="animate-marquee items-center gap-8 text-xs font-medium text-zinc-300">
          <template v-for="loop in 2" :key="loop">
            <span class="inline-flex items-center gap-2 text-pink-300 uppercase tracking-wider pl-6">
              <Sparkles class="h-3.5 w-3.5" />
              {{ localeStore.t.home.marqueeLabel }}
            </span>
            <span
              v-for="mItem in localeStore.t.home.marqueeItems"
              :key="`${loop}-${mItem}`"
              class="inline-flex items-center gap-2.5 rounded-full border border-white/10 bg-white/5 px-3.5 py-1 text-zinc-200"
            >
              <span class="h-1.5 w-1.5 rounded-full bg-gradient-to-r from-pink-400 to-sky-400" />
              {{ mItem }}
            </span>
          </template>
        </div>
      </section>

      <!-- 3D 展品矩阵 -->
      <section class="mt-16 space-y-6">
        <div class="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <Badge variant="secondary" class="mb-2">{{ localeStore.t.home.showcaseKicker }}</Badge>
            <h2 class="text-2xl font-bold text-white sm:text-3xl">
              {{ localeStore.t.home.showcaseTitle }}
            </h2>
          </div>
          <p class="text-sm text-zinc-400">
            {{ localeStore.t.home.showcaseSub }}
          </p>
        </div>

        <div class="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          <Card
            v-for="item in localizedShowcase"
            :key="item.id"
            class="showcase-card-anim group relative flex flex-col justify-between overflow-hidden p-6 transition-all duration-300 hover:-translate-y-1.5 hover:border-white/30 hover:shadow-2xl hover:shadow-pink-500/10"
          >
            <!-- 顶部渐变流光条 -->
            <div
              class="absolute top-0 left-0 right-0 h-1.5 opacity-85 transition-all duration-300 group-hover:h-2 group-hover:opacity-100"
              :style="{ background: `linear-gradient(90deg, ${item.accentFrom}, ${item.accentTo})` }"
            />
            <!-- 悬停径向光晕 -->
            <div
              class="pointer-events-none absolute -top-24 right-0 h-44 w-44 rounded-full opacity-0 blur-3xl transition-opacity duration-500 group-hover:opacity-25"
              :style="{ background: item.accentFrom }"
            />

            <div class="space-y-4">
              <div class="flex items-center justify-between gap-2">
                <Badge :variant="item.status === 'live' ? 'emerald' : 'amber'">
                  <span
                    class="h-1.5 w-1.5 rounded-full"
                    :class="
                      item.status === 'live' ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                    "
                  />
                  {{
                    item.status === 'live'
                      ? localeStore.t.home.statusLive
                      : localeStore.t.home.statusComing
                  }}
                </Badge>
                <span class="text-xs text-zinc-400">{{ item.localeData.tag }}</span>
              </div>

              <div>
                <h3 class="text-xl font-bold text-white transition-colors group-hover:text-pink-200">
                  {{ item.localeData.title }}
                </h3>
                <p class="mt-0.5 text-xs font-medium text-zinc-400">
                  {{ item.localeData.subtitle }}
                </p>
              </div>

              <p class="text-sm leading-relaxed text-zinc-300">
                {{ item.localeData.description }}
              </p>

              <ul class="space-y-1.5 text-xs text-zinc-300">
                <li
                  v-for="hl in item.localeData.highlights"
                  :key="hl"
                  class="flex items-start gap-2"
                >
                  <span
                    class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full"
                    :style="{ backgroundColor: item.accentFrom }"
                  />
                  <span>{{ hl }}</span>
                </li>
              </ul>
            </div>

            <div class="mt-6 space-y-4 border-t border-white/10 pt-4">
              <div class="flex flex-wrap gap-1.5">
                <span
                  v-for="tag in item.localeData.experienceTags"
                  :key="tag"
                  class="rounded-md bg-white/8 px-2 py-0.5 text-[11px] text-zinc-300"
                >
                  {{ tag }}
                </span>
              </div>

              <RouterLink v-if="item.status === 'live'" :to="item.route" class="block">
                <Button variant="candy" class="w-full justify-between group/btn">
                  <span>{{ localeStore.t.home.enterExhibit }}</span>
                  <ArrowRight class="h-4 w-4 transition-transform group-hover/btn:translate-x-1" />
                </Button>
              </RouterLink>
              <Button v-else variant="secondary" disabled class="w-full">
                {{ localeStore.t.home.comingSoonBtn }}
              </Button>
            </div>
          </Card>
        </div>
      </section>

      <!-- 沉浸体验四大亮点（无任何技术名词） -->
      <section class="mt-20 space-y-6">
        <div>
          <Badge variant="sky" class="mb-2">{{ localeStore.t.home.pillarsKicker }}</Badge>
          <h2 class="text-2xl font-bold text-white sm:text-3xl">
            {{ localeStore.t.home.pillarsTitle }}
          </h2>
        </div>

        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card
            v-for="card in localizedPillars"
            :key="card.title"
            class="group space-y-3 p-5 transition-all duration-300 hover:-translate-y-1 hover:border-pink-400/30"
          >
            <div
              class="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-gradient-to-br from-pink-500/20 to-sky-500/20 text-pink-300 transition-transform duration-300 group-hover:scale-110"
            >
              <component :is="card.icon" class="h-5 w-5" />
            </div>
            <h3 class="font-semibold text-white">{{ card.title }}</h3>
            <p class="text-xs leading-relaxed text-zinc-400">{{ card.desc }}</p>
          </Card>
        </div>
      </section>

      <!-- 底部信息 -->
      <footer
        class="mt-20 flex flex-col items-center justify-between gap-3 border-t border-white/10 pt-8 text-xs text-zinc-500 sm:flex-row"
      >
        <p>{{ localeStore.t.home.footerLeft }}</p>
        <p>{{ localeStore.t.home.footerRight }}</p>
      </footer>
    </div>
  </main>
</template>
