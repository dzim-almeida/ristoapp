<script setup lang="ts">
// "contado há X dias" under a balance (Inventory 32 §11.1, I01): grey up to a week, amber with a
// clock up to two weeks, red with an alert after that (count decision 55).
import { Clock, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { countedAgo } from '../utils'

const { at, now } = defineProps<{
  /** The last validated count; null when never counted. */
  at: string | null
  now?: Date
}>()

const state = computed(() => countedAgo(at, now))

const TONE_CLASS = {
  muted: 'text-text-muted',
  warning: 'font-medium text-amber',
  danger: 'font-medium text-danger',
} as const
</script>

<template>
  <span
    data-part="counted-ago"
    :data-tone="state.tone"
    class="inline-flex items-start gap-1 text-right text-xs"
    :class="TONE_CLASS[state.tone]"
  >
    <!-- It wraps only when the table runs out of room: the table fits 960 px (sidebar open, 1280 px) -->
    <Clock v-if="state.tone === 'warning'" class="mt-0.5 size-3 shrink-0" aria-hidden="true" />
    <TriangleAlert v-else-if="state.tone === 'danger'" class="mt-0.5 size-3 shrink-0" aria-hidden="true" />
    {{ state.text }}
  </span>
</template>
