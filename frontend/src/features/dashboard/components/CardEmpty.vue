<script setup lang="ts">
// Compact notice inside a card of the dashboard (no data yet): centered title and an optional line
defineProps<{ title: string; description?: string }>()
</script>

<template>
  <div class="flex flex-1 flex-col items-center justify-center gap-1.5 px-4 py-10 text-center">
    <p class="text-sm font-bold text-text">{{ title }}</p>
    <p v-if="description" class="max-w-xs text-xs leading-5 text-text-muted">{{ description }}</p>
  </div>
</template>
