<script setup lang="ts">
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import type { ResultSummary } from '../types'
import { adjustmentTone, formatSigned } from '../utils'
import AccuracyValue from './AccuracyValue.vue'

const { summary, loading = false } = defineProps<{ summary: ResultSummary | null; loading?: boolean }>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
const colors = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text' }

// The value cards only when the API sent the values (the admin, D3)
const cards = computed(() => {
  const current = summary
  if (!current) return []
  const withoutDifference = current.items_counted - current.items_with_difference
  type Tone = ReturnType<typeof adjustmentTone>
  const list: { key: string; label: string; value: string; tone: Tone; caption: string }[] = [
    {
      key: 'accuracy',
      label: 'Acuracidade',
      value: current.accuracy === null ? '—' : `${formatDecimal(current.accuracy, { maxPlaces: 0 })}%`,
      tone: 'neutral',
      caption: `${withoutDifference} de ${current.items_counted} itens sem divergência`,
    },
  ]
  if (current.shortage_value !== undefined && current.surplus_value !== undefined && current.net_value !== undefined) {
    list.push(
      { key: 'shortage', label: 'Faltas', value: formatSigned(current.shortage_value, 'money'), tone: adjustmentTone(current.shortage_value), caption: plural(current.shortage_count, 'item', 'itens') },
      { key: 'surplus', label: 'Sobras', value: formatSigned(current.surplus_value, 'money'), tone: adjustmentTone(current.surplus_value), caption: plural(current.surplus_count, 'item', 'itens') },
      {
        key: 'net',
        label: 'Diferença total',
        value: formatSigned(current.net_value, 'money'),
        // Neutral, never red or green: the sum of shortages and surpluses is not a verdict (pending item 2b)
        tone: 'neutral',
        // The Figma (validation) has no subtitle; the note stays only when items without cost are left out
        caption: current.items_without_cost ? `${plural(current.items_without_cost, 'item sem custo fica fora', 'itens sem custo ficam fora')}` : '',
      },
    )
  } else {
    list.push(
      { key: 'shortage', label: 'Faltas', value: String(current.shortage_count), tone: 'neutral', caption: 'itens com menos do que o esperado' },
      { key: 'surplus', label: 'Sobras', value: String(current.surplus_count), tone: 'neutral', caption: 'itens com mais do que o esperado' },
    )
  }
  return list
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
      <p v-else :class="['text-2xl font-bold tabular-nums', colors[card.tone]]">{{ card.value }}</p>
      <p v-if="card.caption" class="text-xs text-text-muted">{{ card.caption }}</p>
    </div>
  </section>
</template>
