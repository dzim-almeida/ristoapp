<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { computed } from 'vue'

import { adjustmentTone, formatSigned } from '../utils'

const { value, kind, unit, costMissing = false } = defineProps<{
  /** Signed decimal text; null with costMissing shows "sem custo". */
  value: string | null
  kind: 'quantity' | 'percent' | 'money'
  unit?: string
  /** The item has no cost: "sem custo" in place of the value (§9.4). */
  costMissing?: boolean
}>()

// Red with "−" for shortages, green with "+" for surpluses, no arrow (§9.4)
const tone = computed(() => adjustmentTone(value))
const text = computed(() => (costMissing || value === null ? 'sem custo' : formatSigned(value, kind, unit)))
const colors = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text-muted' }
</script>

<template>
  <span
    data-part="signed-value"
    :class="['inline-flex items-center gap-1 whitespace-nowrap tabular-nums', costMissing ? 'font-semibold text-amber' : colors[tone]]"
  >
    <CircleCheck v-if="kind === 'quantity' && tone === 'neutral' && !costMissing" class="size-3.5 text-success-text" aria-hidden="true" />{{ text }}
  </span>
</template>
