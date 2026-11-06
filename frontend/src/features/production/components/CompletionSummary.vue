<script setup lang="ts">
import { CalendarClock, Tag } from '@lucide/vue'

import { BaseBadge } from '@/shared/components'

import type { LotRef } from '../types'
import { formatDateTime, type PortioningSummary } from '../utils'

const { summary, expiry = null } = defineProps<{
  summary: PortioningSummary
  /** The foreseen expiry (D1); null when the order has no copied mode. */
  expiry?: { expiresAt: Date; limitedBy: LotRef | null; byRecipe: Date } | null
}>()

const labelsNoun = (count: number) => (count === 1 ? '1 etiqueta' : `${count} etiquetas`)
</script>

<template>
  <!-- Frame 536-2: labels and expiry at a glance -->
  <div data-part="completion-summary" class="flex flex-col gap-1 rounded-xl border border-border bg-surface-muted p-4 text-sm">
    <p class="flex flex-wrap items-center gap-2">
      <Tag class="size-4 text-text-muted" aria-hidden="true" />
      <strong class="text-text">{{ labelsNoun(summary.labels) }}</strong>
      <span class="text-text-muted">{{ summary.text }}</span>
    </p>
    <template v-if="expiry">
      <p class="flex flex-wrap items-center gap-2">
        <CalendarClock class="size-4 text-text-muted" aria-hidden="true" />
        <span class="text-text-body">Validade prevista <strong class="text-text">{{ formatDateTime(expiry.expiresAt.toISOString()) }}</strong></span>
        <BaseBadge v-if="expiry.limitedBy" data-part="shorter-expiry" tone="info" size="sm">Menor prazo</BaseBadge>
      </p>
      <p v-if="expiry.limitedBy" data-part="limited-by" class="text-xs text-text-muted">
        Limitada pelo {{ expiry.limitedBy.item_name }} <span class="font-mono font-bold text-primary">{{ expiry.limitedBy.code }}</span>. Pela
        ficha, seria {{ formatDateTime(expiry.byRecipe.toISOString()) }}.
      </p>
    </template>
  </div>
</template>
