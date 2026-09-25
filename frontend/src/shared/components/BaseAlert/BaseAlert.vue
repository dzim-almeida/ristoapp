<script setup lang="ts">
import { CircleAlert, CircleCheck } from '@lucide/vue'
import { computed, type Component } from 'vue'

import BaseIconTile from '../BaseIconTile/BaseIconTile.vue'

export type AlertTone = 'neutral' | 'danger' | 'success'

const props = withDefaults(
  defineProps<{
    tone?: AlertTone
    title?: string
    /** Defaults per tone: neutral has none, danger CircleAlert, success CircleCheck. */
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
}>()

const defaultIcons: Record<AlertTone, Component | undefined> = {
  neutral: undefined,
  danger: CircleAlert,
  success: CircleCheck,
}

const tones: Record<AlertTone, string> = {
  neutral: 'rounded-2xl border-border bg-surface-muted text-text-body',
  danger: 'rounded-xl border-danger-border bg-danger-soft text-danger-text',
  success: 'rounded-xl border-success-border bg-success-soft text-success-text',
}

const icon = computed(() => props.icon ?? defaultIcons[props.tone])
// danger interrupts (alert); the others are polite (status)
const role = computed(() => (props.live ? (props.tone === 'danger' ? 'alert' : 'status') : undefined))
</script>

<template>
  <div :role="role" :class="['flex items-start gap-3 border p-4 text-sm', tones[tone]]">
    <BaseIconTile v-if="icon && tone === 'neutral'" :icon="icon" tone="neutral" size="sm" />
    <component :is="icon" v-else-if="icon" class="mt-0.5 size-4.5 shrink-0" aria-hidden="true" />

    <div class="min-w-0 flex-1">
      <!-- Not an h2–h4: the panel does not open a page section -->
      <div v-if="title || $slots.badge" class="mb-1 flex flex-wrap items-center gap-2">
        <p v-if="title" data-part="title" class="font-heading font-bold text-text">{{ title }}</p>
        <slot name="badge" />
      </div>
      <div><slot /></div>
    </div>
  </div>
</template>
