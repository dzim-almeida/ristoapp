<script setup lang="ts">
// A row below 768 px: what it is and its main value over the others
defineProps<{ value: string; lines: { label: string; value: string }[] }>()
defineSlots<{
  /** What the row is. */
  default(): unknown
  /** Under everything. */
  after?(): unknown
}>()
</script>

<template>
  <div class="flex flex-col gap-2 text-sm leading-5">
    <!-- The link of the name covers this part, and not what comes after it, which may have its own button -->
    <div class="relative flex flex-col gap-2">
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0 flex-1"><slot /></div>
        <p class="shrink-0 font-bold text-text">{{ value }}</p>
      </div>
      <dl :class="['grid gap-x-6 gap-y-1 text-xs leading-4.5 max-sm:gap-x-4', lines.length > 1 && 'grid-cols-2']">
        <div v-for="line in lines" :key="line.label" class="flex min-w-0 flex-wrap justify-between gap-x-2">
          <dt class="text-text-muted">{{ line.label }}</dt>
          <dd class="ml-auto min-w-0 text-right text-text-body">{{ line.value }}</dd>
        </div>
      </dl>
    </div>
    <slot name="after" />
  </div>
</template>
