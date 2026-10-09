<script setup lang="ts">
import type { Component } from 'vue'

export type BadgeTone =
  | 'neutral'
  | 'brand'
  | 'success'
  | 'danger'
  | 'danger-solid'
  | 'inverse'
  | 'violet'
  | 'amber'
  | 'info'
export type BadgeShape = 'rounded' | 'pill'
export type BadgeSize = 'sm' | 'md'

withDefaults(
  defineProps<{
    tone?: BadgeTone
    shape?: BadgeShape
    /** sm: 21 px ("Acesso Seguro", "Fiscal"); md: 30 px (badge of the login panel). */
    size?: BadgeSize
    /** Uppercase with letter spacing ("ISOLADO"). */
    uppercase?: boolean
    /** Decorative icon at the left. */
    icon?: Component
    /** 6 px status dot in the text color, decorative: the text carries the meaning (UI-04 D2). */
    dot?: boolean
  }>(),
  { tone: 'neutral', shape: 'rounded', size: 'sm', uppercase: false, dot: false },
)

const sizes: Record<BadgeSize, { badge: string; rounded: string; icon: string }> = {
  sm: { badge: 'px-2 py-0.5 text-2xs', rounded: 'rounded-md', icon: 'size-3' },
  md: { badge: 'px-3 py-1.5 text-xs', rounded: 'rounded-lg', icon: 'size-3.5' },
}

const tones: Record<BadgeTone, string> = {
  // No visible border, as in the Figma
  neutral: 'border-transparent bg-surface-subtle text-text-body',
  // primary-hover text: primary (#DC2626) on primary-soft is below 4.5:1 at 12 px
  brand: 'border-primary-soft-border bg-primary-soft text-primary-hover',
  success: 'border-success-border bg-success-soft text-success-text',
  danger: 'border-danger-border bg-danger-soft text-danger-text',
  // The strongest state of a scale ("Sem estoque"): white on danger, 4.83:1 (UI-04 revision 5)
  'danger-solid': 'border-danger bg-danger text-white',
  // Over the dark login panel (UI-01 §10.8)
  inverse: 'border-inverse-border bg-inverse-soft text-inverse-text',
  // Role and status tones of the team screens (UI-04 §10.10)
  violet: 'border-violet-border bg-violet-soft text-violet',
  amber: 'border-amber-border bg-amber-soft text-amber',
  info: 'border-info-border bg-info-soft text-info',
}
</script>

<template>
  <span
    :class="[
      'inline-flex items-center gap-1.5 border font-medium whitespace-nowrap',
      sizes[size].badge,
      shape === 'pill' ? 'rounded-full' : sizes[size].rounded,
      uppercase && 'tracking-wider uppercase',
      tones[tone],
    ]"
  >
    <!-- Informative text: no focus, no role -->
    <span v-if="dot" data-part="dot" class="size-1.5 shrink-0 rounded-full bg-current" aria-hidden="true" />
    <component :is="icon" v-if="icon" :class="[sizes[size].icon, 'shrink-0']" aria-hidden="true" />
    <slot />
  </span>
</template>
