<script setup lang="ts">
import { RadioGroupItem, RadioGroupRoot } from 'reka-ui'

export interface SegmentedOption {
  value: string
  label: string
}

const { options, legend, block = false, disabled = false } = defineProps<{
  options: SegmentedOption[]
  /** Accessible name of the group (or aria-labelledby). */
  legend?: string
  /** Stretches to the container width, options with equal width. */
  block?: boolean
  /** Every option blocked, the choice kept (UI-05 revision 5). */
  disabled?: boolean
}>()

// Single choice, always filled: there is no "unselect" (UI-05 R3)
const model = defineModel<string>({ required: true })
</script>

<template>
  <RadioGroupRoot
    v-model="model"
    orientation="horizontal"
    :disabled="disabled"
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
        // 20 px each side: the options read as buttons, not as packed labels (UI-05 revision 4)
        'h-9 rounded-lg px-5 text-sm font-medium whitespace-nowrap outline-none transition-colors',
        'focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        option.value === model ? 'bg-surface text-text shadow-field' : 'text-text-body hover:text-text',
        'disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:text-text-body',
        block && 'flex-1',
      ]"
    >
      {{ option.label }}
    </RadioGroupItem>
  </RadioGroupRoot>
</template>
