<script setup lang="ts">
import { type HTMLAttributes, computed } from 'vue'
import { type VariantProps, cva } from 'class-variance-authority'
import { cn } from '@/lib/utils'

/**
 * shadcn-vue 风格标签徽章组件
 */
const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors',
  {
    variants: {
      variant: {
        default: 'border-pink-400/30 bg-pink-500/15 text-pink-200',
        secondary: 'border-white/15 bg-white/8 text-zinc-200',
        sky: 'border-sky-400/30 bg-sky-500/15 text-sky-200',
        amber: 'border-amber-400/30 bg-amber-500/15 text-amber-200',
        emerald: 'border-emerald-400/30 bg-emerald-500/15 text-emerald-200',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  },
)

type BadgeVariants = VariantProps<typeof badgeVariants>

const props = defineProps<{
  variant?: BadgeVariants['variant']
  class?: HTMLAttributes['class']
}>()

const classes = computed(() => cn(badgeVariants({ variant: props.variant }), props.class))
</script>

<template>
  <span :class="classes">
    <slot />
  </span>
</template>
