<script setup lang="ts">
import AppSidebarContent from './AppSidebarContent.vue'
import { useSidebar } from './useSidebar'

const { collapsed } = useSidebar()
</script>

<template>
  <aside
    id="menu-lateral"
    aria-label="Menu lateral"
    :class="[
      'sticky top-0 z-30 h-dvh shrink-0 overflow-x-hidden overflow-y-auto border-r border-border/80 bg-sidebar',
      'transition-[width] duration-200 motion-reduce:transition-none',
      collapsed ? 'w-18' : 'w-64',
    ]"
  >
    <!-- Desktop only (from 1024 px); below it the same content lives in the drawer (R4) -->
    <AppSidebarContent :collapsed="collapsed" />
  </aside>
</template>
