<script setup lang="ts">
import { toRef } from 'vue'

import { BaseEmptyState, BaseTable, BaseTableFooter, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { useExpectedItems } from '../composables/useExpectedItems'
import { REVIEW_PAGE_SIZE } from '../constants'
import type { PreviewItem } from '../types'
import { formatQuantity, formatUnitCost, itemSubtitle } from '../utils'
import ExpectedItemsFilters from './ExpectedItemsFilters.vue'

// The review has no resale flag per item: the draft says what went to a resale item (Sales 21 §9)
const props = defineProps<{ items: PreviewItem[]; resaleIds: ReadonlySet<string> }>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'expected', label: 'Esperado', align: 'end' },
  { key: 'cost', label: 'Custo médio', align: 'end' },
  { key: 'value', label: 'Valor', align: 'end' },
]

const isResale = (item: PreviewItem) => props.resaleIds.has(item.item_id)
const { search, kind, page, visible, pageRows, filtered } = useExpectedItems(toRef(props, 'items'), isResale, REVIEW_PAGE_SIZE)
</script>

<template>
  <section aria-label="Consumo esperado por insumo" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <ExpectedItemsFilters v-model:search="search" v-model:kind="kind" class="border-b border-divider bg-surface-muted/40 p-5" />
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="COLUMNS" :rows="pageRows" :row-key="(item: PreviewItem) => item.item_id" caption="Consumo esperado por insumo">
        <template #cell-item="{ row }">
          <div class="flex min-w-0 flex-col gap-0.5">
            <span data-part="name" class="font-semibold text-text">{{ row.name }}</span>
            <span data-part="subtitle" class="text-2xs text-text-muted">{{ itemSubtitle(row, isResale(row)) }}</span>
          </div>
        </template>
        <template #cell-expected="{ row }">
          <span data-part="expected" class="font-semibold whitespace-nowrap text-text">{{ formatQuantity(row.requested, row.unit) }}</span>
        </template>
        <template #cell-cost="{ row }">
          <span data-part="unit-cost" class="whitespace-nowrap text-text-body">{{ formatUnitCost(row.unit_cost, row.unit) }}</span>
        </template>
        <template #cell-value="{ row }">
          <span data-part="value" class="font-semibold whitespace-nowrap text-text">{{ formatMoney(row.total_value) }}</span>
        </template>
        <template #empty>
          <BaseEmptyState :title="filtered ? 'Nenhum insumo encontrado.' : 'Nenhum insumo no consumo esperado.'" as="h3" />
        </template>
      </BaseTable>
    </div>
    <BaseTableFooter
      v-model:page="page"
      :page-size="REVIEW_PAGE_SIZE"
      :count="pageRows.length"
      :total="visible.length"
      :noun="(n: number) => (n === 1 ? 'insumo' : 'insumos')"
    />
  </section>
</template>
