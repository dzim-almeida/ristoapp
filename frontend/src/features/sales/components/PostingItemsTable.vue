<script setup lang="ts">
import { Package } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BasePagination, BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import { POSTING_ITEMS_PAGE_SIZE } from '../constants'
import type { PostingItem } from '../types'
import { formatOutflow, formatQuantity, postingShortfallText } from '../utils'
import ItemSituationBadge from './ItemSituationBadge.vue'

// Problems first, as the backend orders them (Sales 06 §5)
const { items } = defineProps<{ items: PostingItem[] }>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'consumption', label: 'Consumo', align: 'end' },
  { key: 'cost', label: 'Custo', align: 'end' },
  { key: 'after', label: 'Saldo após', align: 'end' },
  { key: 'situation', label: 'Situação' },
]

const page = ref(1)
const pageRows = computed(() => items.slice((page.value - 1) * POSTING_ITEMS_PAGE_SIZE, page.value * POSTING_ITEMS_PAGE_SIZE))

// The written posting keeps no lot (D6)
function subtitle(item: PostingItem): string {
  if (item.kind === 'semi_prepared') return 'Semi-preparado'
  return item.is_resale ? `Revenda · ${item.category}` : item.category
}
const hasShortfall = (item: PostingItem) => compareDecimal(item.shortfall, '0') > 0
</script>

<template>
  <section aria-labelledby="posting-items-title" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <div class="flex items-center justify-between gap-3 p-5">
      <h2 id="posting-items-title" class="flex items-center gap-2 text-base font-bold text-text">
        <Package class="size-4.5 text-primary" aria-hidden="true" />
        Consumo e custo por insumo
      </h2>
      <p class="text-xs text-text-muted">
        Exibindo <strong class="font-bold text-text">{{ items.length }}</strong> {{ items.length === 1 ? 'insumo' : 'insumos' }}
      </p>
    </div>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="COLUMNS" :rows="pageRows" :row-key="(item: PostingItem) => item.item_id" caption="Consumo e custo por insumo">
        <template #cell-item="{ row }">
          <div class="flex min-w-0 flex-col gap-0.5">
            <span class="font-semibold text-text">{{ row.name }}</span>
            <span data-part="subtitle" class="text-2xs text-text-muted">{{ subtitle(row) }}</span>
          </div>
        </template>
        <template #cell-consumption="{ row }">
          <span class="font-semibold whitespace-nowrap text-danger">{{ formatOutflow(row.posted, row.unit) }}</span>
        </template>
        <template #cell-cost="{ row }">
          <span class="whitespace-nowrap text-text-body">{{ formatMoney(row.total_value) }}</span>
        </template>
        <template #cell-after="{ row }">
          <span class="whitespace-nowrap text-text-body">{{ formatQuantity(row.balance_after, row.unit) }}</span>
        </template>
        <template #cell-situation="{ row }">
          <ItemSituationBadge
            :situation="hasShortfall(row) ? 'shortfall' : 'posted'"
            :detail="hasShortfall(row) ? postingShortfallText(row) : null"
            posted-tone="success"
          />
        </template>
      </BaseTable>
    </div>
    <BasePagination
      v-if="items.length > POSTING_ITEMS_PAGE_SIZE"
      v-model:page="page"
      :page-size="POSTING_ITEMS_PAGE_SIZE"
      :total="items.length"
      class="border-t border-divider px-5 py-3"
    />
  </section>
</template>
