<script setup lang="ts">
import { RouterLink } from 'vue-router'
import {
  ArrowRight,
  Box,
  Compass,
  Cpu,
  Globe,
  Keyboard,
  Layers,
  MousePointerClick,
  Smartphone,
  Sparkles,
} from 'lucide-vue-next'
import { SCENE_SHOWCASE_ITEMS } from '@/data/scenes'
import HeroCanvas from '@/components/home/HeroCanvas.vue'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'

/**
 * Candy 3D (糖果3D模型) 炫酷首页视图
 * - 左侧展示品牌故事、核心技术栈与快速入口
 * - 右侧嵌入可实时拖动旋转的 TresJS 糖果晶体 3D 展台
 * - 下方呈现在线展品矩阵（金门大桥 & 交互太阳系）与未来扩展展位
 */

const techPipelineCards = [
  {
    icon: Box,
    title: 'Blender 建模与纹理合成',
    desc: '程序化高精度几何构造与 PBR 贴图烘焙，兼顾艺术表现与真实结构比例。',
  },
  {
    icon: Layers,
    title: 'Draco + KTX2 双重压缩',
    desc: 'gltf-transform 结合 BasisU 超压缩与 Edgebreaker 网格压缩，模型体积缩减 75%~87%。',
  },
  {
    icon: MousePointerClick,
    title: 'camera-controls + GSAP',
    desc: '电影级缓动飞行机位与运动目标增量跟拍，任意时刻拖动触屏即可丝滑接管。',
  },
  {
    icon: Cpu,
    title: 'TresJS + Vue 3 + Pinia',
    desc: '响应式 3D 声明式场景树与实时 HUD 状态联动，零延迟切换昼夜、雾效与天体视角。',
  },
]
</script>

<template>
  <main class="relative min-h-screen overflow-x-hidden bg-[#070612] pb-20 pt-24 sm:pt-28">
    <!-- 背景氛围光晕 -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden">
      <div
        class="absolute -top-40 left-1/4 h-[520px] w-[520px] rounded-full bg-pink-600/20 blur-[130px]"
      />
      <div
        class="absolute top-1/3 -right-24 h-[460px] w-[460px] rounded-full bg-sky-500/18 blur-[130px]"
      />
      <div
        class="absolute bottom-0 left-0 h-[400px] w-[480px] rounded-full bg-purple-600/15 blur-[130px]"
      />
      <!-- 科技感微网格纹理 -->
      <div
        class="absolute inset-0 opacity-[0.07]"
        style="
          background-image: linear-gradient(to right, #fff 1px, transparent 1px),
            linear-gradient(to bottom, #fff 1px, transparent 1px);
          background-size: 48px 48px;
        "
      />
    </div>

    <div class="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
      <!-- Hero 主视觉区域 -->
      <section class="grid items-center gap-8 lg:grid-cols-12 lg:gap-10">
        <div class="space-y-6 lg:col-span-6">
          <div class="flex flex-wrap items-center gap-2">
            <Badge variant="default">
              <Sparkles class="h-3.5 w-3.5" />
              Candy 3D · 糖果3D模型
            </Badge>
            <Badge variant="sky">TresJS × Blender × KTX2</Badge>
          </div>

          <h1 class="text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.12]">
            把世界装进浏览器，
            <span class="candy-text-gradient block mt-1">指尖触碰的 3D 奇境</span>
          </h1>

          <p class="max-w-xl text-base leading-relaxed text-zinc-300 sm:text-lg">
            欢迎来到 <strong class="text-white">Candy 3D</strong> 实时交互三维展馆。我们融合
            Blender 高精资产管线、Draco + KTX2 极速压缩与自定义 WebGL 着色器，让壮阔的
            <span class="text-orange-300 font-medium">金门大桥</span>与深邃的
            <span class="text-sky-300 font-medium">太阳系天体</span>在任何屏幕上流畅运转。
          </p>

          <div class="flex flex-wrap items-center gap-3 pt-1">
            <RouterLink to="/golden-gate">
              <Button variant="candy" size="lg">
                <Compass class="h-4 w-4" />
                探索金门大桥
                <ArrowRight class="h-4 w-4" />
              </Button>
            </RouterLink>
            <RouterLink to="/solar-system">
              <Button variant="outline" size="lg">
                <Globe class="h-4 w-4 text-sky-400" />
                漫游太阳系
              </Button>
            </RouterLink>
          </div>

          <!-- 多端交互兼容性标识 -->
          <div class="flex flex-wrap items-center gap-4 pt-2 text-xs text-zinc-400">
            <span class="inline-flex items-center gap-1.5">
              <MousePointerClick class="h-3.5 w-3.5 text-pink-400" />
              鼠标拖拽 / 滚轮缩放
            </span>
            <span class="inline-flex items-center gap-1.5">
              <Smartphone class="h-3.5 w-3.5 text-sky-400" />
              触屏双指缩放 / 单指环绕
            </span>
            <span class="inline-flex items-center gap-1.5">
              <Keyboard class="h-3.5 w-3.5 text-purple-400" />
              全键盘快捷键控制
            </span>
          </div>
        </div>

        <!-- 右侧实时 3D 糖果晶体交互舞台 -->
        <div class="lg:col-span-6">
          <div
            class="relative h-[340px] sm:h-[420px] lg:h-[470px] w-full overflow-hidden rounded-3xl border border-white/15 bg-gradient-to-b from-purple-950/35 via-zinc-950/75 to-sky-950/30 shadow-2xl"
          >
            <HeroCanvas />
            <div
              class="pointer-events-none absolute bottom-3 left-3 right-3 flex items-center justify-between rounded-xl border border-white/10 bg-black/50 px-3.5 py-2 text-xs text-zinc-300 backdrop-blur-md"
            >
              <span class="flex items-center gap-2">
                <span class="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                Blender 程序化糖果晶体 · Draco + KTX2 实时渲染
              </span>
              <span class="hidden sm:inline text-zinc-400">拖动或双指旋转查看切面光泽</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 3D 作品展示矩阵 -->
      <section class="mt-20 space-y-6">
        <div class="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <Badge variant="secondary" class="mb-2">精选实时 3D 展馆</Badge>
            <h2 class="text-2xl font-bold text-white sm:text-3xl">立即进入实时探索</h2>
          </div>
          <p class="text-sm text-zinc-400">
            目前已上线 2 座可深度交互的 3D 网页世界，更多模型专题将持续扩充
          </p>
        </div>

        <div class="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          <Card
            v-for="item in SCENE_SHOWCASE_ITEMS"
            :key="item.id"
            class="group relative flex flex-col justify-between overflow-hidden p-6 transition-all duration-300 hover:-translate-y-1 hover:border-white/25"
          >
            <!-- 顶部霓虹色条 -->
            <div
              class="absolute top-0 left-0 right-0 h-1 opacity-85 transition-opacity group-hover:opacity-100"
              :style="{ background: `linear-gradient(90deg, ${item.accentFrom}, ${item.accentTo})` }"
            />

            <div class="space-y-4">
              <div class="flex items-center justify-between gap-2">
                <Badge :variant="item.status === 'live' ? 'emerald' : 'amber'">
                  <span
                    class="h-1.5 w-1.5 rounded-full"
                    :class="item.status === 'live' ? 'bg-emerald-400' : 'bg-amber-400'"
                  />
                  {{ item.status === 'live' ? '已上线 · 实时交互' : '即将推出' }}
                </Badge>
                <span class="text-xs text-zinc-400">{{ item.tag }}</span>
              </div>

              <div>
                <h3 class="text-xl font-bold text-white group-hover:text-pink-200 transition-colors">
                  {{ item.title }}
                </h3>
                <p class="text-xs font-medium text-zinc-400 mt-0.5">{{ item.subtitle }}</p>
              </div>

              <p class="text-sm leading-relaxed text-zinc-300">
                {{ item.description }}
              </p>

              <ul class="space-y-1.5 text-xs text-zinc-300">
                <li v-for="hl in item.highlights" :key="hl" class="flex items-start gap-2">
                  <span class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-pink-400" />
                  <span>{{ hl }}</span>
                </li>
              </ul>
            </div>

            <div class="mt-6 space-y-4 pt-4 border-t border-white/10">
              <div class="flex flex-wrap gap-1.5">
                <span
                  v-for="spec in item.techSpecs"
                  :key="spec"
                  class="rounded-md bg-white/8 px-2 py-0.5 text-[11px] text-zinc-300"
                >
                  {{ spec }}
                </span>
              </div>

              <RouterLink v-if="item.status === 'live'" :to="item.route" class="block">
                <Button variant="candy" class="w-full justify-between">
                  <span>进入 3D 实时场景</span>
                  <ArrowRight class="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </Button>
              </RouterLink>
              <Button v-else variant="secondary" disabled class="w-full">
                模型策划与建模中 · 敬请期待
              </Button>
            </div>
          </Card>
        </div>
      </section>

      <!-- 技术架构与模型管线 -->
      <section class="mt-20 space-y-6">
        <div>
          <Badge variant="sky" class="mb-2">工程架构与资产管线</Badge>
          <h2 class="text-2xl font-bold text-white sm:text-3xl">为流畅 WebGL 体验而设计</h2>
        </div>

        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card v-for="card in techPipelineCards" :key="card.title" class="p-5 space-y-3">
            <div
              class="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-pink-500/20 to-sky-500/20 border border-white/10 text-pink-300"
            >
              <component :is="card.icon" class="h-5 w-5" />
            </div>
            <h3 class="font-semibold text-white">{{ card.title }}</h3>
            <p class="text-xs leading-relaxed text-zinc-400">{{ card.desc }}</p>
          </Card>
        </div>
      </section>

      <!-- 底部声明 -->
      <footer
        class="mt-20 flex flex-col items-center justify-between gap-3 border-t border-white/10 pt-8 text-xs text-zinc-500 sm:flex-row"
      >
        <p>© 2026 Candy 3D (糖果3D模型) · 基于 MIT 开源协议发布</p>
        <p>适配桌面端 / 平板 / 触屏手机 · 支持 Cloudflare Workers 与 GitHub Pages</p>
      </footer>
    </div>
  </main>
</template>
