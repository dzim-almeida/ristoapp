<script setup lang="ts">
// The cards of the CMV by cycle (G03a; Stock-Count 32 §10.5): the sum of the closed cycles, how many they are
// and how many were revised after the validation. With the sales read, the CMV % of the period (Stock-Count 61
// §8.6): only over the cycles with a reliable revenue, and it says how many entered (sales decision 222).
import { Check } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { CmvCycles } from '../schemas/cmv.schema'
import { percentText } from '../utils'

const { cmv } = defineProps<{ cmv: CmvCycles }>()

const revised = computed(() => cmv.cycles.filter((cycle) => cycle.revisions.length > 0).length)

const period = computed(() => {
  const sales = cmv.sales
  if (!sales) return null
  const none = (note: string) => ({ value: '—', note, partial: null })
  if (sales.cycles_used === 0) return none('Nenhum ciclo do período tem faturamento confiável.')
  if (sales.cmv_percent === null || sales.revenue === null) return none('Sem faturamento no período')
  const covered = sales.covered_percent === null ? '' : ` · ${percentText(sales.covered_percent)} com ficha ou revenda`
  return {
    value: percentText(sales.cmv_percent),
    note: `${formatMoney(sales.revenue)} de faturamento${covered}`,
    // The CMV of the card beside sums every cycle: without this the percent would not add up
    partial:
      sales.cycles_used < cmv.cycles.length
        ? `Calculado com ${sales.cycles_used} de ${cmv.cycles.length} ciclos: ${formatMoney(sales.cmv ?? '0')} de CMV. Os outros não têm faturamento confiável.`
        : null,
  }
})

const CARD = 'flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-5 shadow-field'
const LABEL = 'text-2xs font-semibold tracking-wide text-text-muted uppercase'
</script>

<template>
  <dl data-part="cmv-cards" class="grid grid-cols-1 gap-4" :class="period ? 'md:grid-cols-2 xl:grid-cols-4' : 'md:grid-cols-3'">
    <div :class="CARD">
      <div class="flex items-center justify-between gap-2">
        <dt :class="LABEL">CMV do período</dt>
        <BaseBadge data-part="cmv-seal" tone="success" shape="pill" :icon="Check">CMV fechado</BaseBadge>
      </div>
      <dd data-part="cmv-total" class="text-3xl font-bold text-text tabular-nums">{{ formatMoney(cmv.total ?? '0') }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Ciclos fechados</dt>
      <dd data-part="cmv-cycles" class="text-3xl font-bold text-text tabular-nums">{{ cmv.cycles.length }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Revisados</dt>
      <dd data-part="cmv-revised" class="text-2xl font-bold text-text tabular-nums">{{ revised }} {{ revised === 1 ? 'ciclo' : 'ciclos' }}</dd>
    </div>
    <div v-if="period" data-part="cmv-period-percent" :class="CARD">
      <dt :class="LABEL">CMV % do período</dt>
      <dd data-part="period-percent" class="text-3xl font-bold text-text tabular-nums">{{ period.value }}</dd>
      <dd data-part="period-note" class="text-xs text-text-muted">{{ period.note }}</dd>
      <dd v-if="period.partial" data-part="period-partial" class="text-xs text-amber">{{ period.partial }}</dd>
    </div>
  </dl>
</template>
