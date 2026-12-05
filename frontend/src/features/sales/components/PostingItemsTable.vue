<script setup lang="ts">
import { toRef } from 'vue'

import { BaseEmptyState, BaseTable, BaseTableFooter, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { useExpectedItems } from '../composables/useExpectedItems'
import { POSTING_ITEMS_PAGE_SIZE } from '../constants'
import type { PostingItem } from '../types'
import { formatQuantity, itemSubtitle } from '../utils'
import ExpectedItemsFilters from './ExpectedItemsFilters.vue'

// The frame K03: what the recipes expected, at the cost of the confirmation (no unit cost)
const props = defineProps<{ items: PostingItem[] }>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'expected', label: 'Esperado', align: 'end' },
  { key: 'value', label: 'Valor', align: 'end' },
]

const isResale = (item: PostingItem) => item.is_resale
const { search, kind, page, visible, pageRows, filtered } = useExpectedItems(toRef(props, 'items'), isResale, POSTING_ITEMS_PAGE_SIZE)
</script>

<template>
  <section aria-label="Consumo esperado por insumo" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <ExpectedItemsFilters v-model:search="search" v-model:kind="kind" class="border-b border-divider bg-surface-muted/40 p-5" />
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="COLUMNS" :rows="pageRows" :row-key="(item: PostingItem) => item.item_id" caption="Consumo esperado por insumo">
        <template #cell-item="{ row }">
          <div class="flex min-w-0 flex-col gap-0.5">
            <span data-part="name" class="font-semibold text-text">{{ row.name }}</span>
            <span data-part="subtitle" class="text-2xs text-text-muted">{{ itemSubtitle(row, row.is_resale) }}</span>
          </div>
        </template>
        <template #cell-expected="{ row }">
          <span data-part="expected" class="font-semibold whitespace-nowrap text-text">{{ formatQuantity(row.requested, row.unit) }}</span>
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
      :page-size="POSTING_ITEMS_PAGE_SIZE"
      :count="pageRows.length"
      :total="visible.length"
      :noun="(n: number) => (n === 1 ? 'insumo' : 'insumos')"
    />
  </section>
</template>
