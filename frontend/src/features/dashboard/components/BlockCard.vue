<script setup lang="ts">
// The white card of every block
defineProps<{ title?: string; description?: string }>()
defineSlots<{
  default(): unknown
  /** At the right of the title: a legend or a total. */
  aside?(): unknown
}>()
</script>

<template>
  <div class="min-w-0 rounded-2xl border border-border bg-surface shadow-field">
    <header v-if="title" class="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 px-5 pt-4 pb-3 sm:pt-4.5 sm:pb-3.5">
      <!-- The title breaks beside a total; what is wide, like a legend, goes under it -->
      <div class="flex min-w-0 flex-1 basis-40 flex-col gap-0.5">
        <h3 class="font-heading text-base leading-5.5 font-bold text-text">{{ title }}</h3>
        <p v-if="description" class="text-xs leading-4.25 text-text-muted">{{ description }}</p>
      </div>
      <slot name="aside" />
    </header>
    <slot />
  </div>
</template>
