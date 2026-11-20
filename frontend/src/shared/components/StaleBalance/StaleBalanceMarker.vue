<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import BaseTooltip, { type TooltipSide } from '../BaseTooltip/BaseTooltip.vue'
import { describeStaleBalance, type StaleBalanceState } from './stale-balance'

const { state, side = 'top' } = defineProps<{ state: StaleBalanceState; side?: TooltipSide }>()

// Beside the "SALDO" label of a table (UI 14 §6.2): the header text belongs to who uses it
const text = computed(() => describeStaleBalance(state))
</script>

<template>
  <BaseTooltip :text="text.short" :side="side" decorative>
    <span
      tabindex="0"
      role="img"
      :aria-label="text.short"
      data-part="stale-marker"
      :class="[
        'inline-flex rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
        text.tone === 'late' ? 'text-amber' : 'text-text-muted',
      ]"
    >
      <Clock class="size-3" aria-hidden="true" />
    </span>
  </BaseTooltip>
</template>
