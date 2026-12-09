<script setup lang="ts">
import { RouterView } from 'vue-router'
import AppNavbar from '@/components/common/AppNavbar.vue'

/**
 * Candy 3D 应用根组件
 */
</script>

<template>
  <div class="min-h-screen bg-background text-foreground">
    <AppNavbar />
    <RouterView />
  </div>
</template>
