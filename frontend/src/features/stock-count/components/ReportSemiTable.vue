<script setup lang="ts">
// "Semi-preparado" (G01; Stock-Count 21 §9.4): what left, what was read, what left without reading and
// what was expected, with the band of the unexplained. "Saiu" (F4, 2026-12-04) holds the reads inside an
// OP too, which "Lido" leaves out: without it the unexplained did not add up.
import { computed } from 'vue'

import { BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import type { ReportItem } from '../schemas/report.schema'
import { REPORT_USE_LABELS, quantityText } from '../utils'
import ReportBandBadge from './ReportBandBadge.vue'
import ReportItemMenu from './ReportItemMenu.vue'

const { items } = defineProps<{ items: ReportItem[] }>()

const rows = computed(() => [...items].sort((a, b) => a.item.name.localeCompare(b.item.name, 'pt-BR')))
const columns: TableColumn[] = [
  { key: 'item', label: 'Semi-preparado', sticky: true },
  { key: 'real', label: 'Saiu', align: 'end' },
  { key: 'read', label: 'Lido', align: 'end' },
  { key: 'without_reading', label: 'Sem leitura', align: 'end' },
  { key: 'discarded', label: 'Descartado', align: 'end' },
  { key: 'estimated', label: 'Estimado OPs', align: 'end' },
  { key: 'expected', label: 'Esperado vendas', align: 'end' },
  { key: 'unexplained', label: 'Não explicado', align: 'end' },
  { key: 'actions', label: 'Ações', hideLabel: true, width: 'w-12' },
]
/** Zero without the unit, as the frame. */
const amount = (value: string, unit: string) => quantityText(value, compareDecimal(value, '0') === 0 ? null : unit)
</script>

<template>
  <section data-part="report-semi" aria-labelledby="report-semi-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-col gap-0.5 p-5">
      <h2 id="report-semi-title" class="font-semibold text-text">Semi-preparado</h2>
      <p class="text-xs text-text-muted">O que foi lido, o que saiu sem leitura e o que era esperado.</p>
    </header>
    <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.item.id" caption="Consumo dos semi-preparados">
      <template #cell-item="{ row }">
        <span class="flex flex-col">
          <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
          <span class="text-xs text-text-muted">{{ row.use ? REPORT_USE_LABELS[row.use] : '—' }}</span>
        </span>
      </template>
      <template #cell-real="{ row }">
        <span class="flex flex-col items-end">
          <span data-part="real" class="font-medium text-text tabular-nums">{{ quantityText(row.real, row.unit) }}</span>
          <span data-part="real-value" class="text-2xs text-text-muted tabular-nums">{{ row.cost_missing ? 'sem custo' : formatMoney(row.real_value) }}</span>
        </span>
      </template>
      <template #cell-read="{ row }"><span data-part="read" class="tabular-nums">{{ amount(row.semi?.read ?? '0', row.unit) }}</span></template>
      <template #cell-without_reading="{ row }">
        <span class="flex flex-col items-end">
          <span data-part="without-reading" class="tabular-nums">{{ amount(row.semi?.without_reading ?? '0', row.unit) }}</span>
          <span v-if="row.semi && compareDecimal(row.semi.without_reading, '0') !== 0" class="text-2xs text-text-muted">pote pesado</span>
        </span>
      </template>
      <template #cell-discarded="{ row }"><span data-part="discarded" class="tabular-nums">{{ amount(row.semi?.discarded ?? '0', row.unit) }}</span></template>
      <template #cell-estimated="{ row }"><span data-part="estimated" class="tabular-nums">{{ amount(row.estimated, row.unit) }}</span></template>
      <template #cell-expected="{ row }">
        <span v-if="row.expected === null" data-part="expected" class="text-text-muted">—</span>
        <span v-else data-part="expected" class="tabular-nums">{{ amount(row.expected, row.unit) }}</span>
      </template>
      <template #cell-unexplained="{ row }">
        <span v-if="!row.judged || row.unexplained === null" data-part="unexplained" class="text-text-muted">—</span>
        <span v-else class="flex flex-col items-end gap-0.5">
          <span data-part="unexplained" class="font-semibold text-text tabular-nums">{{ quantityText(row.unexplained, row.unit) }}</span>
          <span class="text-2xs text-text-muted tabular-nums">{{ row.cost_missing ? 'sem custo' : formatMoney(row.unexplained_value ?? '0') }}</span>
          <ReportBandBadge v-if="row.band" :band="row.band" :percent="row.unexplained_percent" />
        </span>
      </template>
      <template #cell-actions="{ row }"><ReportItemMenu :name="row.item.name" /></template>
    </BaseTable>
  </section>
</template>
