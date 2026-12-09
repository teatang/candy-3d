import type { Config } from 'release-it'

/**
 * Candy 3D 自动化版本发布配置（release-it）
 * 结合 Conventional Changelog 自动更新版本号、生成 CHANGELOG.md，
 * 并在推送 v* 标签后触发 GitHub Actions 发布 Release 与 GitHub Pages 站点
 */
export default {
  git: {
    commitMessage: 'chore(release): v${version}',
    tagName: 'v${version}',
    tagAnnotation: 'Release v${version}',
    requireCleanWorkingDir: true,
    requireBranch: 'main',
    push: true,
  },
  npm: {
    publish: false,
  },
  github: {
    release: false,
  },
  hooks: {
    'before:init': ['pnpm run typecheck', 'pnpm run build'],
  },
  plugins: {
    '@release-it/conventional-changelog': {
      infile: 'CHANGELOG.md',
      header: '# 更新日志 · Changelog\n\nCandy 3D 所有正式版本发布记录均由 release-it 自动维护。\n',
      preset: {
        name: 'conventionalcommits',
        types: [
          { type: 'feat', section: '✨ Features · 新特性' },
          { type: 'fix', section: '🐛 Bug Fixes · 问题修复' },
          { type: 'perf', section: '⚡ Performance · 性能优化' },
          { type: 'refactor', section: '♻️ Refactor · 代码重构' },
          { type: 'docs', section: '📝 Documentation · 文档更新' },
          { type: 'build', section: '📦 Build & Assets · 构建与资产', hidden: true },
          { type: 'ci', section: '🤖 CI/CD · 自动化工作流', hidden: true },
        ],
      },
    },
  },
} satisfies Config
