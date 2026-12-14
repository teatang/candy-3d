import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '@/views/HomeView.vue'

/**
 * Candy 3D 路由表
 * 使用 import.meta.env.BASE_URL 适配本地根路径与 GitHub Pages 子路径部署
 */
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
      meta: { title: 'Candy 3D · 糖果3D模型实时交互展馆' },
    },
    {
      path: '/solar-system',
      name: 'solar-system',
      component: () => import('@/views/SolarSystemView.vue'),
      meta: { title: '交互太阳系 3D 模型 · Candy 3D' },
    },
    {
      path: '/film-camera',
      name: 'film-camera',
      component: () => import('@/views/FilmCameraView.vue'),
      meta: { title: '复古机械胶片相机爆炸图 3D · Candy 3D' },
    },
    {
      path: '/shadow-sculpture',
      name: 'shadow-sculpture',
      component: () => import('@/views/ShadowSculptureView.vue'),
      meta: { title: '废金属光影雕塑 3D 展馆 · Candy 3D' },
    },
    {
      path: '/lujiazui',
      name: 'lujiazui',
      component: () => import('@/views/LujiazuiView.vue'),
      meta: { title: '上海陆家嘴建筑群 3D 探索 · Candy 3D' },
    },
    {
      path: '/huajiang-bridge',
      name: 'huajiang-bridge',
      component: () => import('@/views/HuajiangView.vue'),
      meta: { title: '花江峡谷大桥 3D 探索 · Candy 3D' },
    },
    {
      path: '/golden-gate',
      name: 'golden-gate',
      component: () => import('@/views/GoldenGateView.vue'),
      meta: { title: '金门大桥实时 3D 探索 · Candy 3D' },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.afterEach((to) => {
  if (typeof document !== 'undefined' && to.meta?.title) {
    document.title = String(to.meta.title)
  }
})

export default router
