<script setup lang="ts">
// "Devoluções não encontradas" (G01; Stock-Count 21 §9.5, D2): the labels returned in the week that the
// count did not find, by person.
import { PackageCheck } from '@lucide/vue'

import { BaseAvatar, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import type { ReturnNotFound } from '../schemas/report.schema'
import { quantityText } from '../utils'

const { returns, units = {} } = defineProps<{
  returns: ReturnNotFound[]
  /** The display unit by stock item, from the items of the report; without it the quantity goes bare. */
  units?: Record<string, string>
}>()

const columns: TableColumn[] = [
  { key: 'person', label: 'Pessoa', sticky: true },
  { key: 'item', label: 'Insumo' },
  { key: 'labels', label: 'Etiquetas', align: 'end' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
]
const key = (row: ReturnNotFound) => `${row.returned_by_name}:${row.item.id}`
</script>

<template>
  <section data-part="report-returns" aria-labelledby="report-returns-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-col gap-0.5 p-5">
      <h2 id="report-returns-title" class="font-semibold text-text">Devoluções não encontradas</h2>
      <p class="text-xs text-text-muted">Etiquetas devolvidas na semana que a contagem não achou.</p>
    </header>
    <BaseTable :columns="columns" :rows="returns" :row-key="key" caption="Devoluções não encontradas na contagem">
      <template #cell-person="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.returned_by_name" size="sm" />
          <span data-part="person" class="font-semibold text-text">{{ row.returned_by_name }}</span>
        </span>
      </template>
      <template #cell-item="{ row }"><span data-part="return-item">{{ row.item.name }}</span></template>
      <template #cell-labels="{ row }"><span data-part="return-labels" class="tabular-nums">{{ row.labels }}</span></template>
      <template #cell-quantity="{ row }"><span data-part="return-quantity" class="tabular-nums">{{ quantityText(row.quantity, units[row.item.id] ?? null) }}</span></template>
      <template #empty>
        <BaseEmptyState data-part="returns-empty" title="Nenhuma devolução na semana." description="Toda etiqueta devolvida foi achada pela contagem." :icon="PackageCheck" as="h3" />
      </template>
    </BaseTable>
  </section>
</template>
