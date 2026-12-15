<script setup lang="ts">
import { RadioGroupItem, RadioGroupRoot } from 'reka-ui'
import type { Component } from 'vue'

export interface SegmentedOption {
  value: string
  label: string
  /** Decorative icon before the label ("Ler QR Code", A04; "Todos os insumos", L01). */
  icon?: Component
}

const { options, legend, block = false, disabled = false, tone = 'neutral', wrap = false } = defineProps<{
  options: SegmentedOption[]
  /** Accessible name of the group (or aria-labelledby). */
  legend?: string
  /** Stretches to the container width, options with equal width. */
  block?: boolean
  /** Every option blocked, the choice kept (UI-05 revision 5). */
  disabled?: boolean
  /** brand: the chosen option on the light brand background with the primary border (the kind
   * of item of the inventory overview, manual test 2026-10-26). */
  tone?: 'neutral' | 'brand'
  /** The label breaks into lines inside its option instead of ending in an ellipsis; for narrow
   * screens where the options would otherwise be cut (audit ISSUE-002, ISSUE-010). Off by default. */
  wrap?: boolean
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
      // max-w-full: never wider than its container; a long option is cut instead (UI-07)
      'max-w-full gap-1 rounded-xl border border-border bg-surface-muted p-1',
      block ? 'flex w-full' : 'inline-flex',
    ]"
  >
    <!-- One highlight for keyboard and mouse: Reka moves the focus with the arrows
         (docs/components/learn, reka-roving-focus-no-focus-visible-style) -->
    <RadioGroupItem
      v-for="option in options"
      :key="option.value"
      :value="option.value"
      :title="option.label"
      :class="[
        // 20 px each side: the options read as buttons, not as packed labels (UI-05 revision 4).
        // A label that does not fit ends in an ellipsis, whole in the title (a package name, UI-07)
        wrap
          ? 'h-auto min-h-9 min-w-0 whitespace-normal overflow-visible rounded-lg px-3 py-1.5 text-sm leading-tight font-medium outline-none transition-colors sm:px-5'
          : 'h-9 min-w-0 truncate rounded-lg px-5 text-sm font-medium outline-none transition-colors',
        'focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        tone === 'brand' && 'border',
        option.value === model
          ? tone === 'brand'
            ? 'border-primary bg-primary-soft text-primary-hover'
            : 'bg-surface text-text shadow-field'
          : ['text-text-body hover:text-text', tone === 'brand' && 'border-transparent'],
        'disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:text-text-body',
        block && 'flex-1',
      ]"
    >
      <!-- Inline, not flex: the label keeps its ellipsis when it does not fit -->
      <component :is="option.icon" v-if="option.icon" class="mr-2 -mt-0.5 inline size-4 align-middle" aria-hidden="true" />{{ option.label }}
    </RadioGroupItem>
  </RadioGroupRoot>
</template>
