<script setup lang="ts">
import { computed } from 'vue'

import { paidShareText } from '../utils'

const { estimated, paid } = defineProps<{ estimated: string; paid: string }>()

// Only the widths come from numbers; the texts stay with the strings of the answer (Purchasing 19 §9.3)
const segments = computed(() => {
  const estimate = Number(estimated)
  const spent = Number(paid)
  if (!(estimate > 0)) return null
  if (spent > estimate) return { brand: (estimate / spent) * 100, rest: 100 - (estimate / spent) * 100, restTone: 'bg-danger' }
  return { brand: (spent / estimate) * 100, rest: 0, restTone: '' }
})
const label = computed(() => paidShareText({ estimated_total: estimated, paid_total: paid }))
</script>

<template>
  <div
    v-if="segments"
    class="flex h-3 w-full overflow-hidden rounded-full bg-surface-muted"
    role="img"
    :aria-label="label ?? undefined"
    data-part="analysis-bar"
  >
    <span class="h-full bg-text-muted" :style="{ width: `${segments.brand}%` }" data-segment="brand" />
    <span v-if="segments.rest > 0" class="h-full" :class="segments.restTone" :style="{ width: `${segments.rest}%` }" data-segment="over" />
  </div>
</template>
