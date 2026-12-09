<script setup lang="ts">
import { TresCanvas } from '@tresjs/core'
import CandyHeroInner from '@/components/home/CandyHeroInner.vue'

/**
 * 首页交互 3D 画布外层容器
 */
</script>

<template>
  <div class="relative h-full w-full select-none">
    <TresCanvas :alpha="true" :antialias="true" class="h-full w-full">
      <CandyHeroInner />
    </TresCanvas>
  </div>
</template>
