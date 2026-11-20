<script setup lang="ts">
import { BaseDrawer } from '@/shared/components'

import AppSidebarContent from './AppSidebarContent.vue'
import { useSidebar } from './useSidebar'

const emit = defineEmits<{
  /** Lets the MainLayout keep the focus on the content after a navigation (§10.13). */
  closeAutoFocus: [event: Event]
}>()

const { drawerOpen } = useSidebar()
</script>

<template>
  <!-- Below 1024 px. Never collapsed; closes on Esc, outside click, the close button,
       a route change and when the screen reaches 1024 px (§10.11) -->
  <BaseDrawer
    v-model:open="drawerOpen"
    title="Menu"
    hide-title
    side="left"
    width="sm"
    @close-auto-focus="emit('closeAutoFocus', $event)"
  >
    <div class="flex min-h-0 flex-1 flex-col bg-sidebar">
      <AppSidebarContent />
    </div>
  </BaseDrawer>
</template>
