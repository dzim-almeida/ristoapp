<script setup lang="ts">
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import type { ResultSummary } from '../types'
import AccuracyValue from './AccuracyValue.vue'

const { summary, loading = false } = defineProps<{ summary: ResultSummary | null; loading?: boolean }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

// The stockist: counts only, never a value in R$ (decision 13)
const cards = computed(() => {
  const current = summary
  if (!current) return []
  const withDifference = current.shortage_count + current.surplus_count
  return [
    {
      key: 'accuracy',
      label: 'Acuracidade',
      value: current.accuracy === null ? '—' : `${formatDecimal(current.accuracy, { maxPlaces: 0 })}%`,
      caption: `${current.items_counted - current.items_with_difference} de ${current.items_counted} itens sem divergência`,
    },
    {
      key: 'divergent',
      label: 'Com divergência',
      value: String(withDifference),
      caption: `${plural(current.shortage_count, 'falta', 'faltas')} e ${plural(current.surplus_count, 'sobra', 'sobras')}`,
    },
    { key: 'counted', label: 'Contados', value: String(current.items_counted), caption: `de ${plural(current.items_total, 'item', 'itens')}` },
    { key: 'excluded', label: 'Excluídos', value: String(current.items_excluded), caption: 'pelo administrador' },
  ]
})
</script>

<template>
  <section aria-label="Resumo do resultado" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <template v-if="loading && !summary">
      <BaseSkeleton v-for="n in 4" :key="n" width="w-full" height="h-28" />
    </template>
    <div
      v-for="card in cards"
      v-else
      :key="card.key"
      :data-part="`summary-${card.key}`"
      class="flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-5 shadow-field"
    >
      <p class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ card.label }}</p>
      <p v-if="card.key === 'accuracy'" class="text-2xl font-bold tabular-nums">
        <AccuracyValue :accuracy="summary?.accuracy ?? null" :text="card.value" />
      </p>
      <p v-else class="text-2xl font-bold text-text tabular-nums">{{ card.value }}</p>
      <p class="text-xs text-text-muted">{{ card.caption }}</p>
    </div>
  </section>
</template>
