<script setup lang="ts">
// Bordered notice card of the dashboard without data (frame S2): icon, title, text and the "Ver contagens" button
import { ChartColumn } from '@lucide/vue'
import { BaseIconTile } from '@/shared/components'

defineProps<{ title: string; description: string }>()
</script>

<template>
  <div class="flex flex-col items-center rounded-xl border border-border bg-surface px-6 py-6 text-center shadow-card">
    <BaseIconTile :icon="ChartColumn" />
    <h3 class="mt-3 text-[15px] font-bold text-text">{{ title }}</h3>
    <p class="mt-1.5 max-w-lg text-xs leading-5 text-text-muted">{{ description }}</p>
    <RouterLink
      to="/contagem"
      class="mt-4 inline-flex h-9 items-center rounded-lg border border-border bg-surface px-4 text-[13px] font-semibold text-text hover:bg-surface-muted focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      Ver contagens
    </RouterLink>
  </div>
</template>
