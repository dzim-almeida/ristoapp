<script setup lang="ts">
// "Consumo e perdas" (Stock-Count 67 §6.4): what left against what the productions expected, and the declared
// losses. An item used straight in a dish is not compared: without the sales, the productions tell only a part (118).
import { computed } from 'vue'

import { formatMoney } from '@/shared/utils/decimal'

import type { ReportItem } from '../schemas/report.schema'
import { barShare, consumptionSummary, formatSigned, quantityText, REPORT_TOP, type ComparedItem } from '../utils'
import ReportBars from './ReportBars.vue'
import ReportBlock from './ReportBlock.vue'

const { items, error } = defineProps<{ items: ReportItem[]; error: boolean }>()
defineEmits<{ retry: [] }>()

const summary = computed(() => consumptionSummary(items))

function unexplainedText({ unexplained_value: value }: ComparedItem): string {
  if (Number(value) === 0) return 'Dentro do previsto'
  return value.startsWith('-') ? `${formatMoney(value.slice(1))} a menos que o previsto` : `Não explicado: ${formatMoney(value)}`
}
/** A net surplus leaves a negative consumption: with its sign; the usual one has none. */
const consumedText = (value: string) => (value.startsWith('-') ? formatSigned(value, 'money') : formatMoney(value))

const comparedRows = computed(() => {
  const shown = summary.value.compared.slice(0, REPORT_TOP)
  const max = Math.max(0, ...shown.flatMap((item) => [Number(item.real_value), Number(item.estimated_value)]))
  return shown.map((item) => ({
    key: item.item.id,
    name: item.item.name,
    detail: unexplainedText(item),
    bars: [
      { key: 'real', label: 'Saiu', tone: 'real' as const, share: barShare(item.real_value, max), text: consumedText(item.real_value) },
      { key: 'estimated', label: 'Previsto', tone: 'estimated' as const, share: barShare(item.estimated_value, max), text: formatMoney(item.estimated_value) },
    ],
  }))
})
const lossRows = computed(() => {
  const shown = summary.value.losses.slice(0, REPORT_TOP)
  const max = Math.max(0, ...shown.map((item) => Number(item.losses_value)))
  return shown.map((item) => ({
    key: item.item.id,
    name: item.item.name,
    detail: quantityText(item.losses, item.unit),
    bars: [{ key: 'losses', tone: 'losses' as const, share: barShare(item.losses_value, max), text: formatMoney(item.losses_value) }],
  }))
})

/** What the comparison leaves out, and why. */
const leftOut = computed(() => {
  const { direct, withoutEstimate, withoutCost } = summary.value
  return [
    direct > 0 ? `${direct} de uso direto em prato (as produções não mostram todo o uso)` : '',
    withoutEstimate > 0 ? `${withoutEstimate} sem previsão nas produções` : '',
    withoutCost > 0 ? `${withoutCost} sem custo médio` : '',
  ].filter(Boolean)
})
</script>

<template>
  <ReportBlock
    data-part="report-usage"
    title="Consumo e perdas"
    subtitle="Desde a medição anterior de cada insumo. O que saiu já inclui as perdas declaradas."
    :error="error"
    @retry="$emit('retry')"
  >
    <div class="grid gap-x-10 gap-y-6 lg:grid-cols-2">
      <section data-part="usage-compared" aria-label="Saiu e previsto pelas produções" class="flex min-w-0 flex-col gap-4">
        <h3 class="text-sm font-semibold text-text">Saiu e previsto pelas produções</h3>
        <ReportBars v-if="comparedRows.length > 0" :rows="comparedRows" />
        <p v-else data-part="no-estimate" class="text-sm text-text-muted">Nenhuma produção com previsão para comparar neste período.</p>
        <p v-if="summary.compared.length > REPORT_TOP" class="text-xs text-text-muted">Os {{ REPORT_TOP }} com maior valor a explicar, de {{ summary.compared.length }} comparados.</p>
        <p v-if="leftOut.length > 0" data-part="left-out" class="text-xs text-text-muted">Fora da comparação: {{ leftOut.join('; ') }}.</p>
      </section>
      <section data-part="usage-losses" aria-label="Perdas declaradas" class="flex min-w-0 flex-col gap-4">
        <div class="flex flex-wrap items-baseline justify-between gap-x-3">
          <h3 class="text-sm font-semibold text-text">Perdas declaradas</h3>
          <p v-if="lossRows.length > 0" data-part="losses-total" class="text-sm font-semibold text-text tabular-nums">Total {{ consumedText(summary.lossesTotal) }}</p>
        </div>
        <ReportBars v-if="lossRows.length > 0" :rows="lossRows" />
        <p v-else data-part="no-losses" class="text-sm text-text-muted">Nenhuma perda declarada com valor neste período.</p>
        <p v-if="summary.losses.length > REPORT_TOP" class="text-xs text-text-muted">As {{ REPORT_TOP }} maiores, de {{ summary.losses.length }} insumos com perda. O total inclui todas.</p>
      </section>
    </div>
  </ReportBlock>
</template>
