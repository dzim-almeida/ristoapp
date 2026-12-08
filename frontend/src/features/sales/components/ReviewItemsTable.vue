<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseEmptyState, BasePagination, BaseSegmentedControl, BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import { REVIEW_PAGE_SIZE } from '../constants'
import type { PreviewItem } from '../types'
import { balanceBefore, formatOutflow, formatQuantity, itemSituation, lotLabel, shortfallText } from '../utils'
import ItemSituationBadge from './ItemSituationBadge.vue'

// The backend sends the problems first (Sales 05 §6.4): the order is kept
const { items } = defineProps<{ items: PreviewItem[] }>()

type Tab = 'problems' | 'all'

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'before', label: 'Saldo atual', align: 'end' },
  { key: 'out', label: 'Saída prevista', align: 'end' },
  { key: 'after', label: 'Saldo após', align: 'end' },
  { key: 'cost', label: 'Custo', align: 'end' },
  { key: 'situation', label: 'Situação' },
]

const problems = computed(() => items.filter((item) => itemSituation(item) !== 'posted'))
// All the items first, the problems on top of the list (user review 2026-11-20, replaces D2)
const tab = ref<Tab>('all')
const tabs = computed(() => [
  { value: 'all', label: `Todos os insumos (${items.length})` },
  { value: 'problems', label: `Só com problema (${problems.value.length})` },
])
const visible = computed(() => (tab.value === 'problems' ? problems.value : items))
const page = ref(1)
watch(tab, () => (page.value = 1))
const pageRows = computed(() => visible.value.slice((page.value - 1) * REVIEW_PAGE_SIZE, page.value * REVIEW_PAGE_SIZE))

const subtitle = (item: PreviewItem) => (item.kind === 'semi_prepared' ? `Semi-preparado · ${lotLabel(item.lots)}` : item.category)
function detail(item: PreviewItem): string | null {
  const situation = itemSituation(item)
  if (situation === 'below_minimum' && item.min_stock !== null) return `mínimo ${formatQuantity(item.min_stock, item.unit)}`
  return situation === 'posted' ? null : shortfallText(item)
}
const isEmpty = (value: string) => compareDecimal(value, '0') <= 0
</script>

<template>
  <section aria-label="Efeito no estoque por insumo" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <div class="flex flex-col gap-3 p-5 md:flex-row md:items-center md:justify-between">
      <BaseSegmentedControl
        :model-value="tab"
        :options="tabs"
        legend="Insumos da conferência"
        wrap
        @update:model-value="tab = $event as Tab"
      />
      <p data-part="shown" class="text-xs text-text-muted">
        Exibindo <strong class="font-bold text-text">{{ visible.length }}</strong> {{ visible.length === 1 ? 'insumo' : 'insumos' }}
      </p>
    </div>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="COLUMNS" :rows="pageRows" :row-key="(item: PreviewItem) => item.item_id" caption="Efeito no estoque por insumo">
        <template #cell-item="{ row }">
          <div class="flex min-w-0 flex-col gap-0.5">
            <span class="font-semibold text-text">{{ row.name }}</span>
            <span data-part="subtitle" class="text-2xs text-text-muted">{{ subtitle(row) }}</span>
          </div>
        </template>
        <template #cell-before="{ row }">
          <span class="font-semibold whitespace-nowrap text-text">{{ formatQuantity(balanceBefore(row), row.unit) }}</span>
        </template>
        <template #cell-out="{ row }">
          <span :class="['font-semibold whitespace-nowrap', isEmpty(row.requested) ? 'text-text' : 'text-danger']">
            {{ formatOutflow(row.requested, row.unit) }}
          </span>
        </template>
        <template #cell-after="{ row }">
          <span :class="['whitespace-nowrap', isEmpty(row.balance_after) && !isEmpty(row.requested) ? 'text-danger' : 'text-text-body']">
            {{ formatQuantity(row.balance_after, row.unit) }}
          </span>
        </template>
        <template #cell-cost="{ row }">
          <span class="whitespace-nowrap text-text-body">{{ formatMoney(row.total_value) }}</span>
        </template>
        <template #cell-situation="{ row }">
          <ItemSituationBadge :situation="itemSituation(row)" :detail="detail(row)" />
        </template>
        <template #empty>
          <BaseEmptyState :title="tab === 'problems' ? 'Nenhum insumo com problema.' : 'Nenhum insumo baixado.'" as="h3" />
        </template>
      </BaseTable>
    </div>
    <BasePagination
      v-if="visible.length > REVIEW_PAGE_SIZE"
      v-model:page="page"
      :page-size="REVIEW_PAGE_SIZE"
      :total="visible.length"
      class="border-t border-divider px-5 py-3"
    />
  </section>
</template>
