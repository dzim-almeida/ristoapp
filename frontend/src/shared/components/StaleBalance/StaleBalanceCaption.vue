<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import { describeStaleBalance, type StaleBalanceState } from './stale-balance'

const { state } = defineProps<{ state: StaleBalanceState }>()

// Under the balance card of the item detail (UI 14 §6.3): static text, no role
const text = computed(() => describeStaleBalance(state))
</script>

<template>
  <p
    data-part="stale-caption"
    :class="['flex items-center gap-1.5 text-xs', text.tone === 'late' ? 'font-medium text-amber' : 'text-text-muted']"
  >
    <Clock class="size-3 shrink-0" aria-hidden="true" />
    <span>{{ text.short }}</span>
  </p>
</template>
