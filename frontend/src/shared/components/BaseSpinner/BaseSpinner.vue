<script setup lang="ts">
export type SpinnerSize = 'sm' | 'md' | 'lg'

withDefaults(
  defineProps<{
    size?: SpinnerSize
    /** Text for screen readers. */
    label?: string
  }>(),
  { size: 'md', label: 'Carregando' },
)

const sizes: Record<SpinnerSize, string> = { sm: 'size-4', md: 'size-5', lg: 'size-8' }
</script>

<template>
  <span role="status" class="inline-flex">
    <!-- currentColor: works on the red button and on white surfaces -->
    <svg
      :class="[
        sizes[size],
        'animate-spin motion-reduce:animate-[spin_1.5s_linear_infinite]',
      ]"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity="0.25" stroke-width="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
    </svg>
    <span class="sr-only">{{ label }}</span>
  </span>
</template>
