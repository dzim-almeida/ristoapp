<script setup lang="ts">
import { CircleAlert, CircleCheck, Info, TriangleAlert } from '@lucide/vue'
import { computed, type Component } from 'vue'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

export type AlertTone = 'neutral' | 'info' | 'danger' | 'success' | 'warning'

const props = withDefaults(
  defineProps<{
    tone?: AlertTone
    title?: string
    /** Defaults per tone: neutral has none, info Info, danger CircleAlert, success CircleCheck. */
    icon?: Component
    /** Announces the content when it appears (form errors). */
    live?: boolean
  }>(),
  { tone: 'neutral', live: false },
)

defineSlots<{
  default(): unknown
  /** Badge next to the title ("ISOLADO"). */
  badge?(): unknown
  /** An action at the right of the text ("Lançar vendas", UI 14); below it on a phone. */
  actions?(): unknown
}>()

const defaultIcons: Record<AlertTone, Component | undefined> = {
  neutral: undefined,
  info: Info,
  danger: CircleAlert,
  success: CircleCheck,
  warning: TriangleAlert,
}

const tones: Record<AlertTone, string> = {
  neutral: 'rounded-2xl border-border bg-surface-muted text-text-body',
  // A notice to read, not a problem: the count series (CMV, all-items routine), same colors as the info badge
  info: 'rounded-xl border-info-border bg-info-soft text-info',
  danger: 'rounded-xl border-danger-border bg-danger-soft text-danger-text',
  success: 'rounded-xl border-success-border bg-success-soft text-success-text',
  // Attention without an error: the balance without lot (production review R14)
  warning: 'rounded-xl border-amber-border bg-amber-soft text-amber',
}

const icon = computed(() => props.icon ?? defaultIcons[props.tone])
// danger interrupts (alert); the others are polite (status)
const role = computed(() => (props.live ? (props.tone === 'danger' ? 'alert' : 'status') : undefined))
</script>

<template>
  <div :role="role" :class="['flex items-start gap-3 border p-4 text-sm', $slots.actions && 'flex-wrap sm:flex-nowrap', tones[tone]]">
    <BaseIconTile v-if="icon && tone === 'neutral'" :icon="icon" tone="neutral" size="sm" />
    <component :is="icon" v-else-if="icon" class="mt-0.5 size-4.5 shrink-0" aria-hidden="true" />

    <!-- Next to the tile, one line sits at its middle; more lines grow down from its top (UI 10) -->
    <div data-part="body" :class="['min-w-0 flex-1', icon && tone === 'neutral' && 'flex min-h-8 flex-col justify-center']">
      <!-- Not an h2–h4: the panel does not open a page section -->
      <div v-if="title || $slots.badge" class="mb-1 flex flex-wrap items-center gap-2">
        <p v-if="title" data-part="title" class="font-heading font-bold text-text">{{ title }}</p>
        <slot name="badge" />
      </div>
      <div><slot /></div>
    </div>
    <div v-if="$slots.actions" data-part="actions" class="ml-auto flex shrink-0 items-center self-center sm:pl-3">
      <slot name="actions" />
    </div>
  </div>
</template>
