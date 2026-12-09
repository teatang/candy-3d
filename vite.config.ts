import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { templateCompilerOptions } from '@tresjs/core'

/**
 * Vite 构建配置
 * - 注入 TresJS 模板编译器选项，使 <TresMesh>、<TresGroup> 等 3D 标签被正确识别
 * - 集成 Tailwind CSS v4 Vite 插件
 * - 通过 VITE_BASE_PATH 环境变量兼容本地开发 (/) 与 GitHub Pages 子路径 (/<repo>/)
 */
export default defineConfig({
  base: process.env.VITE_BASE_PATH || '/',
  plugins: [
    vue({
      ...templateCompilerOptions,
    }),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  build: {
    target: 'esnext',
    chunkSizeWarningLimit: 1200,
  },
})
