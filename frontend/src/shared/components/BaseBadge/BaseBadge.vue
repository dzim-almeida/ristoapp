<script setup lang="ts">
import type { Component } from 'vue'

export type BadgeTone = 'neutral' | 'brand' | 'success' | 'danger' | 'inverse'
export type BadgeShape = 'rounded' | 'pill'

withDefaults(
  defineProps<{
    tone?: BadgeTone
    shape?: BadgeShape
    /** Uppercase with letter spacing ("ISOLADO"). */
    uppercase?: boolean
    /** Decorative icon at the left. */
    icon?: Component
  }>(),
  { tone: 'neutral', shape: 'rounded', uppercase: false },
)

const tones: Record<BadgeTone, string> = {
  neutral: 'border-border bg-surface-subtle text-text-body',
  // primary-hover text: primary (#DC2626) on primary-soft is below 4.5:1 at 12 px
  brand: 'border-primary-soft-border bg-primary-soft text-primary-hover',
  success: 'border-success-border bg-success-soft text-success-text',
  danger: 'border-danger-border bg-danger-soft text-danger-text',
  // Over the dark login panel (UI-01 §10.8)
  inverse: 'border-inverse-border bg-inverse-soft text-inverse-text',
}
</script>

<template>
  <span
    :class="[
      'inline-flex items-center gap-1.5 border px-2 py-0.5 text-xs font-medium whitespace-nowrap',
      shape === 'pill' ? 'rounded-full' : 'rounded-md',
      uppercase && 'tracking-wider uppercase',
      tones[tone],
    ]"
  >
    <!-- Informative text: no focus, no role -->
    <component :is="icon" v-if="icon" class="size-3.5 shrink-0" aria-hidden="true" />
    <slot />
  </span>
</template>
