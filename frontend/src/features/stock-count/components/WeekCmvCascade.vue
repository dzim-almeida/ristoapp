<script setup lang="ts">
// "CMV da semana" (G01f, G02; Stock-Count 21 §9.1): the cascade from top to bottom, values in a column,
// bars in CSS (D5). Exact only between two complete counts; otherwise "Não fecha" without the cascade.
import { Check, ChartColumn, CircleDashed, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseBadge, BaseEmptyState } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { WeekCmv } from '../schemas/report.schema'
import { dayTime, percentText, sumMoney, type CascadeLine } from '../utils'

const { week, completeness, missingItems, rawItems } = defineProps<{
  week: WeekCmv | null
  completeness: 'complete' | 'partial'
  missingItems: number
  /** The raw items of the report, for "{n} insumos" under "Bruto contado". */
  rawItems: number
}>()

const closes = computed(() => week !== null && week.closed && completeness === 'complete')

const negate = (value: string) => (value.startsWith('-') ? value.slice(1) : compareDecimal(value, '0') === 0 ? value : `-${value}`)
const lines = computed<CascadeLine[]>(() => {
  if (!week) return []
  const all: CascadeLine[] = [
    { key: 'raw_counted', label: 'Bruto contado', caption: `${rawItems} ${rawItems === 1 ? 'insumo' : 'insumos'}`, value: week.raw_counted },
    { key: 'semi_produced', label: 'Semi produzido', caption: 'produção da semana', value: negate(week.semi_produced) },
    { key: 'semi_out', label: 'Semi que saiu', caption: 'lido e sem leitura', value: week.semi_out },
    { key: 'discards', label: 'Descartes', caption: 'descartes da semana', value: week.discards },
    { key: 'surpluses', label: 'Sobras', caption: 'sobras da contagem', value: negate(week.surpluses) },
  ]
  if (compareDecimal(week.others, '0') !== 0) all.push({ key: 'others', label: 'Outros', caption: 'outras saídas e entradas', value: week.others })
  return all
})

const magnitude = (value: string) => Math.abs(Number(value))
const largest = computed(() => Math.max(...lines.value.map((line) => magnitude(line.value)), week ? magnitude(week.total) : 0, 0.01))
const width = (value: string) => `${Math.max((magnitude(value) / largest.value) * 100, magnitude(value) > 0 ? 1 : 0.5)}%`
const subtracts = (value: string) => value.startsWith('-')
const signed = (value: string) => `${subtracts(value) ? '−' : '+'} ${formatMoney(subtracts(value) ? value.slice(1) : value)}`

/** "Confere: 840,50 − 76,80 = R$ 763,70" */
const check = computed(() => {
  if (!week) return ''
  const adds = sumMoney(lines.value.filter((line) => !subtracts(line.value)).map((line) => line.value))
  const takes = sumMoney(lines.value.filter((line) => subtracts(line.value)).map((line) => line.value.slice(1)))
  const money = (value: string) => formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })
  return `Confere: ${money(adds)} − ${money(takes)} = ${formatMoney(week.total)}`
})

/** Under the total: the share of the revenue, the revenue alone, or no revenue (Stock-Count 28). */
const revenueText = computed(() => {
  if (!week) return ''
  if (week.cmv_percent !== null) return `${percentText(week.cmv_percent)} do faturamento`
  if (week.revenue !== null) return `faturamento de ${formatMoney(week.revenue)}`
  return 'sem faturamento para comparar'
})

const period = computed(() => (week ? `De ${dayTime(week.start)} a ${dayTime(week.end)}` : ''))
</script>

<template>
  <section data-part="week-cmv" aria-labelledby="week-cmv-title" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <header class="flex items-start justify-between gap-3">
      <div class="flex flex-col gap-0.5">
        <h2 id="week-cmv-title" class="font-semibold text-text">CMV da semana</h2>
        <p v-if="week" data-part="week-period" class="text-xs text-text-muted">
          {{ period }}{{ closes ? ', entre duas contagens completas.' : '.' }}
        </p>
      </div>
      <template v-if="week">
        <BaseBadge v-if="closes" data-part="week-seal" tone="success" :icon="Check">Exato</BaseBadge>
        <BaseBadge v-else data-part="week-seal" tone="neutral" :icon="CircleDashed">Não fecha</BaseBadge>
      </template>
    </header>

    <BaseEmptyState
      v-if="!week"
      data-part="week-empty"
      title="Ainda não há CMV"
      description="O CMV começa na primeira contagem completa. Outra, num dia seguinte, fecha a primeira semana."
      :icon="ChartColumn"
      as="h3"
    />

    <BaseAlert v-else-if="!closes" data-part="week-partial" tone="warning" :icon="TriangleAlert" :title="completeness === 'partial' ? `Contagem parcial: faltam ${missingItems} ${missingItems === 1 ? 'insumo' : 'insumos'}` : 'A contagem anterior é parcial'">
      {{
        completeness === 'partial'
          ? 'O consumo dos insumos contados está abaixo. O CMV da semana só fecha com a contagem completa.'
          : 'O consumo dos insumos está abaixo. O CMV da semana só fecha entre duas contagens completas.'
      }}
    </BaseAlert>

    <template v-else>
      <ol class="flex flex-col">
        <li
          v-for="line in lines"
          :key="line.key"
          data-part="cascade-line"
          :data-line="line.key"
          class="grid grid-cols-[9rem_1fr_7rem] items-center gap-4 py-2 sm:grid-cols-[11rem_1fr_8rem]"
        >
          <span class="flex flex-col">
            <span class="text-sm font-semibold text-text">{{ line.label }}</span>
            <span class="text-2xs text-text-muted">{{ line.caption }}</span>
          </span>
          <span class="h-5" aria-hidden="true">
            <span class="block h-full rounded-sm" :class="subtracts(line.value) ? 'bg-primary/45' : 'bg-primary-active'" :style="{ width: width(line.value) }" />
          </span>
          <span data-part="cascade-value" class="text-end text-sm font-semibold text-text tabular-nums">{{ signed(line.value) }}</span>
        </li>
        <li data-part="cascade-total" class="grid grid-cols-[9rem_1fr_7rem] items-center gap-4 border-t border-divider pt-3 sm:grid-cols-[11rem_1fr_8rem]">
          <span class="flex flex-col">
            <span class="text-sm font-semibold text-text">CMV da semana</span>
            <span data-part="week-revenue" class="text-2xs text-text-muted">{{ revenueText }}</span>
          </span>
          <span class="h-5" aria-hidden="true">
            <span class="block h-full rounded-sm bg-primary" :style="{ width: width(week!.total) }" />
          </span>
          <span data-part="week-total" class="text-end text-sm font-bold text-primary tabular-nums">{{ formatMoney(week!.total) }}</span>
        </li>
      </ol>
      <footer class="flex flex-wrap items-center justify-between gap-2 border-t border-divider pt-3 text-2xs text-text-muted">
        <span class="flex items-center gap-4">
          <span class="flex items-center gap-1.5"><span class="size-2.5 rounded-xs bg-primary-active" aria-hidden="true" />Soma</span>
          <span class="flex items-center gap-1.5"><span class="size-2.5 rounded-xs bg-primary/45" aria-hidden="true" />Subtrai</span>
        </span>
        <span data-part="cascade-check" class="tabular-nums">{{ check }}</span>
      </footer>
    </template>
  </section>
</template>
