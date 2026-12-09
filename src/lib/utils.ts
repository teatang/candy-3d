import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

/**
 * 合并 Tailwind CSS 类名，自动解决样式冲突（shadcn-vue 标准工具函数）
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * 将数值限制在 [min, max] 区间内
 */
export function clamp(val: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, val))
}

/**
 * 线性插值工具函数
 */
export function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t
}
