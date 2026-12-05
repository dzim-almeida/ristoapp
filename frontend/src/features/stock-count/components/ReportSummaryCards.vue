<script setup lang="ts">
// The four cards of the report (G01; Stock-Count 21 §9.2): what the API lets the screen add up (D1).
import { computed } from 'vue'

import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import type { ReportItem } from '../schemas/report.schema'
import { salesGapText, sumMoney } from '../utils'

const { items } = defineProps<{ items: ReportItem[] }>()

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`
const nonZero = (value: string | null) => value !== null && compareDecimal(value, '0') !== 0

// Only the shortages add up: a surplus does not offset another item's shortage, and shows apart
// in the caption, as on the dashboard (Stock-Count 30; dashboard decision 54)
const unexplained = computed(() => {
  const judged = items.filter((item) => item.judged && item.unexplained_value !== null)
  const sign = (value: string) => compareDecimal(value, '0')
  const shortages = sumMoney(judged.map((item) => item.unexplained_value!).filter((value) => sign(value) > 0))
  // Decimal text: the absolute value of a negative one is the text without its sign
  const surpluses = sumMoney(judged.map((item) => item.unexplained_value!).filter((value) => sign(value) < 0).map((value) => value.slice(1)))
  const caption = plural(judged.filter((item) => item.unexplained !== null && sign(item.unexplained) > 0).length, 'insumo', 'insumos')
  return {
    value: formatMoney(shortages),
    caption: sign(surpluses) > 0 ? `${caption} · sobras de ${formatMoney(surpluses)}` : caption,
  }
})
const losses = computed(() => ({
  value: formatMoney(sumMoney(items.map((item) => item.losses_value))),
  caption: plural(items.filter((item) => nonZero(item.losses)).length, 'insumo', 'insumos'),
}))
const withoutReading = computed(() => plural(items.filter((item) => item.semi !== null && nonZero(item.semi.without_reading)).length, 'semi-preparado', 'semi-preparados'))
const notCompared = computed(() => {
  const free = items.filter((item) => !item.judged)
  // The most common gap names the card
  const counts = new Map<string, number>()
  for (const gap of free.flatMap((item) => item.sales_gaps)) counts.set(gap, (counts.get(gap) ?? 0) + 1)
  const common = [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0]
  return { value: plural(free.length, 'insumo', 'insumos'), caption: free.length > 0 ? salesGapText(common) : 'todos comparados' }
})

const CARD = 'flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-5 shadow-field'
const LABEL = 'text-2xs font-semibold tracking-wide text-text-muted uppercase'
</script>

<template>
  <dl data-part="report-cards" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <div :class="CARD">
      <dt :class="LABEL">Não explicado</dt>
      <dd data-part="card-unexplained" class="text-2xl font-bold text-primary tabular-nums">{{ unexplained.value }}</dd>
      <dd data-part="card-unexplained-caption" class="text-xs text-text-muted">{{ unexplained.caption }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Perda declarada</dt>
      <dd data-part="card-losses" class="text-2xl font-bold text-text tabular-nums">{{ losses.value }}</dd>
      <dd data-part="card-losses-caption" class="text-xs text-text-muted">{{ losses.caption }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Sem leitura</dt>
      <dd data-part="card-without-reading" class="text-2xl font-bold text-text">{{ withoutReading }}</dd>
      <dd class="text-xs text-text-muted">saída sem leitura</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Sem comparação</dt>
      <dd data-part="card-not-compared" class="text-2xl font-bold text-text">{{ notCompared.value }}</dd>
      <dd data-part="card-not-compared-caption" class="text-xs text-text-muted">{{ notCompared.caption }}</dd>
    </div>
  </dl>
</template>
