<script setup lang="ts">
// The total at the right of the title of a card
defineProps<{ value: string; note?: string }>()
</script>

<template>
  <div class="flex shrink-0 flex-col items-end">
    <p class="text-[22px] leading-7 font-bold text-text tabular-nums">{{ value }}</p>
    <p v-if="note" class="text-xs leading-4 text-text-muted">{{ note }}</p>
  </div>
</template>
