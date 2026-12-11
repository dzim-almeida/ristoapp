<script setup lang="ts">
// The cycle item by item (Stock-Count 32 §10.6): opening balance, entries, closing balance and CMV in R$,
// the alert "Sobra" when the CMV of an item is below zero (it never blocks) and, in the last row, the
// totals, which are the ones of the cycle.
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { CycleDetail, CycleItem } from '../schemas/cmv.schema'

const { cycle } = defineProps<{ cycle: CycleDetail }>()

type Row = { id: string; item: CycleItem | null }
const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo', sticky: true },
  { key: 'opening', label: 'Saldo inicial', align: 'end' },
  { key: 'entries', label: 'Entradas', align: 'end' },
  { key: 'closing', label: 'Saldo final', align: 'end' },
  { key: 'cmv', label: 'CMV', align: 'end' },
]
const rows = computed<Row[]>(() => [...cycle.items.map((item) => ({ id: item.item_id, item })), { id: 'totals', item: null }])
</script>

<template>
  <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.id" caption="Insumos do ciclo">
    <template #cell-item="{ row }">
      <span v-if="row.item" data-part="cycle-item" class="flex flex-col gap-0.5">
        <span class="flex flex-wrap items-center gap-2">
          <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
          <BaseBadge v-if="row.item.kind === 'semi_prepared'" shape="pill">Semi</BaseBadge>
          <BaseBadge v-if="row.item.negative" data-part="item-surplus" tone="amber" shape="pill" :icon="TriangleAlert">Sobra</BaseBadge>
        </span>
        <span class="text-xs text-text-muted">{{ row.item.unit }}</span>
      </span>
      <span v-else class="font-bold text-text">Total do ciclo</span>
    </template>
    <template #cell-opening="{ row }">
      <span v-if="row.item" data-part="item-opening" class="tabular-nums">{{ formatMoney(row.item.opening_value) }}</span>
      <span v-else data-part="total-opening" class="font-bold text-text tabular-nums">{{ formatMoney(cycle.opening_value) }}</span>
    </template>
    <template #cell-entries="{ row }">
      <span v-if="row.item" data-part="item-entries" class="tabular-nums">{{ formatMoney(row.item.entries_value) }}</span>
      <span v-else data-part="total-entries" class="font-bold text-text tabular-nums">{{ formatMoney(cycle.entries_value) }}</span>
    </template>
    <template #cell-closing="{ row }">
      <span v-if="row.item" data-part="item-closing" class="tabular-nums">{{ formatMoney(row.item.closing_value) }}</span>
      <span v-else data-part="total-closing" class="font-bold text-text tabular-nums">{{ formatMoney(cycle.closing_value) }}</span>
    </template>
    <template #cell-cmv="{ row }">
      <span v-if="row.item" data-part="item-cmv" class="font-semibold tabular-nums" :class="row.item.negative ? 'text-amber' : 'text-text'">{{ formatMoney(row.item.cmv) }}</span>
      <span v-else data-part="total-cmv" class="font-bold text-primary tabular-nums">{{ formatMoney(cycle.total) }}</span>
    </template>
  </BaseTable>
</template>
