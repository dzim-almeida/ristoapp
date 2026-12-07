<script setup lang="ts">
// "Riscos de vencimento" (Dashboard 09 §5.3): lots with balance in three bands without overlap.
// The "a vencer" pill is the sum of the two last bands (decision 44).
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'
import CardEmpty from './CardEmpty.vue'

import type { Stock } from '../schemas/stock.schema'

import TimeBasisChip from './TimeBasisChip.vue'

const props = defineProps<{ expiry: Stock['expiry'] }>()

const zero = computed(() => props.expiry.expired + props.expiry.within_24h + props.expiry.in_2_to_3_days === 0)
const bands = computed(() => [
  { label: 'Vencidos', count: props.expiry.expired, tone: 'bg-danger-soft text-danger-text' },
  { label: 'Em 24 horas', count: props.expiry.within_24h, tone: 'bg-amber-soft text-amber' },
  { label: '2 a 3 dias', count: props.expiry.in_2_to_3_days, tone: 'bg-surface-muted text-text' },
])
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <h3 class="text-[15px] font-bold text-text">Riscos de vencimento</h3>
        <TimeBasisChip text="Hoje" />
      </div>
      <BaseBadge v-if="!zero" tone="neutral" size="md">{{ props.expiry.expiring_total }} lotes a vencer</BaseBadge>
    </div>

    <CardEmpty v-if="zero" title="Nenhum lote em risco" />
    <div v-else class="grid grid-cols-3 gap-3">
      <div v-for="band in bands" :key="band.label" class="flex flex-col gap-1 rounded-lg p-3" :class="band.tone">
        <span class="text-2xl font-bold">{{ band.count }}</span>
        <span class="text-sm text-text-body">{{ band.label }}</span>
      </div>
    </div>
  </article>
</template>
