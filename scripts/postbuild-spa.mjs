/**
 * 构建后处理脚本：
 * 为 GitHub Pages 生成 dist/404.html（与 dist/index.html 相同），
 * 确保在子路径下直接刷新 /golden-gate 或 /solar-system 等前端路由时不会返回 404。
 */
import { copyFileSync, existsSync } from 'node:fs'
import { resolve } from 'node:path'

const distDir = resolve(process.cwd(), 'dist')
const indexFile = resolve(distDir, 'index.html')
const fallbackFile = resolve(distDir, '404.html')

if (existsSync(indexFile)) {
  copyFileSync(indexFile, fallbackFile)
  console.log('[postbuild] 已生成 GitHub Pages SPA 回退页面 dist/404.html')
}
