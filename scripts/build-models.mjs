/**
 * Blender -> gltf-transform 完整模型管线调度脚本：
 * 1. 依次调用本地安装的 blender 无头执行建模与纹理生成脚本；
 * 2. 调用 scripts/optimize-models.mjs 执行 Draco + KTX2 压缩；
 * 3. 同步 Draco/Basis 解码器到 public/。
 */
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = process.cwd()

const blenderScripts = [
  resolve(root, 'blender/build_candy_mascot.py'),
  resolve(root, 'blender/build_golden_gate_assets.py'),
  resolve(root, 'blender/build_solar_assets.py'),
  resolve(root, 'blender/build_lujiazui_assets.py'),
  resolve(root, 'blender/build_huajiang_assets.py'),
  resolve(root, 'blender/build_film_camera_assets.py'),
  resolve(root, 'blender/build_shadow_sculpture_assets.py'),
]

for (const script of blenderScripts) {
  console.log(`[models:build] 调用 Blender 生成模型: ${script}`)
  execFileSync('blender', ['--background', '--python', script], {
    stdio: 'inherit',
  })
}

console.log('[models:build] 执行 gltf-transform (Draco + KTX2) 压缩优化...')
execFileSync('node', [resolve(root, 'scripts/optimize-models.mjs')], {
  stdio: 'inherit',
})

execFileSync('node', [resolve(root, 'scripts/sync-decoders.mjs')], {
  stdio: 'inherit',
})

console.log('[models:build] 模型管线执行完毕！')
