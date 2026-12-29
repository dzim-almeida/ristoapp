<script setup lang="ts">
// The lot of the label at hand (A04, A07): name, code, situation and expiry.
import { Snowflake } from '@lucide/vue'

import { dayAndTime } from '../label-reading'
import type { LotSituation } from '../types'
import LotSituationBadge from './LotSituationBadge.vue'

defineProps<{
  itemName: string
  code: string
  status: LotSituation
  expiresAt: string
  /** "Refrigerado (0 a 5 °C)"; the label info does not carry it. */
  conservation?: string | null
}>()
</script>

<template>
  <div data-part="lot-card" class="flex flex-col gap-1 rounded-xl border border-border bg-surface-muted/40 px-4 py-3">
    <div class="flex flex-wrap items-center gap-2">
      <p class="font-semibold text-text">{{ itemName }}</p>
      <span class="font-mono text-xs font-bold text-primary">{{ code }}</span>
      <LotSituationBadge :status="status" />
    </div>
    <p class="flex items-center gap-1 text-xs text-text-muted">
      <Snowflake v-if="conservation" class="size-3" aria-hidden="true" />
      Vence {{ dayAndTime(expiresAt) }}<template v-if="conservation"> · {{ conservation }}</template>
    </p>
    <slot />
  </div>
</template>
