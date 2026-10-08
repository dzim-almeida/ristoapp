<script setup lang="ts">
import { RadioGroupItem, RadioGroupRoot } from 'reka-ui'

export interface SegmentedOption {
  value: string
  label: string
}

const { options, legend, block = false } = defineProps<{
  options: SegmentedOption[]
  /** Accessible name of the group (or aria-labelledby). */
  legend?: string
  /** Stretches to the container width, options with equal width. */
  block?: boolean
}>()

// Single choice, always filled: there is no "unselect" (UI-05 R3)
const model = defineModel<string>({ required: true })
</script>

<template>
  <RadioGroupRoot
    v-model="model"
    orientation="horizontal"
    :aria-label="legend"
    :class="[
      'gap-1 rounded-xl border border-border bg-surface-muted p-1',
      block ? 'flex w-full' : 'inline-flex',
    ]"
  >
    <!-- One highlight for keyboard and mouse: Reka moves the focus with the arrows
         (docs/components/learn, reka-roving-focus-no-focus-visible-style) -->
    <RadioGroupItem
      v-for="option in options"
      :key="option.value"
      :value="option.value"
      :class="[
        'h-9 rounded-lg px-3 text-sm font-medium whitespace-nowrap outline-none transition-colors',
        'focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        option.value === model ? 'bg-surface text-text shadow-field' : 'text-text-body hover:text-text',
        block && 'flex-1',
      ]"
    >
      {{ option.label }}
    </RadioGroupItem>
  </RadioGroupRoot>
</template>
