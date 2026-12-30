<script setup lang="ts">
// The cycle item by item (Stock-Count 32 §10.6): opening balance, entries, closing balance and CMV in R$,
// the alert "Sobra" when the CMV of an item is below zero (it never blocks) and, in the last row, the
// totals, which are the ones of the cycle.
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { usePhone } from '../composables/useScreen'
import type { CycleDetail, CycleItem } from '../schemas/cmv.schema'
import { absoluteMoney, hasCostAdjustment } from '../utils'

const { cycle } = defineProps<{ cycle: CycleDetail }>()

type Row = { id: string; item: CycleItem | null }
// Stock-Count 43: the column of the cost adjustment only when the cycle or an item has one (D1)
const adjusted = computed(() => hasCostAdjustment(cycle) || cycle.items.some(hasCostAdjustment))
const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo', sticky: true },
  { key: 'opening', label: 'Saldo inicial', align: 'end' },
  { key: 'entries', label: 'Entradas', align: 'end' },
  ...(adjusted.value ? [{ key: 'adjustment', label: 'Ajuste de custo', align: 'end' as const }] : []),
  { key: 'closing', label: 'Saldo final', align: 'end' },
  { key: 'cmv', label: 'CMV', align: 'end' },
])
const rows = computed<Row[]>(() => [...cycle.items.map((item) => ({ id: item.item_id, item })), { id: 'totals', item: null }])

// One card per item on a phone: with five columns the CMV, the one that matters, was behind the sideways
// scroll (responsive review 2026-12-14). The totals row is the last card.
const phone = usePhone()
type BalanceKey = 'opening' | 'entries' | 'adjustment' | 'closing'
const balances = computed<{ key: BalanceKey; label: string }[]>(() => [
  { key: 'opening', label: 'Saldo inicial' },
  { key: 'entries', label: 'Entradas' },
  ...(adjusted.value ? [{ key: 'adjustment' as const, label: 'Ajuste de custo' }] : []),
  { key: 'closing', label: 'Saldo final' },
])
const adjustment = (row: Row): string => absoluteMoney((row.item ?? cycle).cost_adjustments_value)
const balance = (row: Row, key: BalanceKey): string =>
  key === 'adjustment' ? adjustment(row) : formatMoney(row.item ? row.item[`${key}_value`] : cycle[`${key}_value`])
</script>

<template>
  <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.id" caption="Insumos do ciclo" :stacked="phone">
    <template #card="{ row }">
      <div data-part="cycle-item-card" class="flex flex-col gap-3">
        <div class="flex items-start justify-between gap-3">
          <span class="flex min-w-0 flex-col gap-0.5">
            <span v-if="row.item" class="flex flex-wrap items-center gap-2">
              <span data-part="item-name" class="font-semibold break-words text-text">{{ row.item.name }}</span>
              <BaseBadge v-if="row.item.kind === 'semi_prepared'" shape="pill">Produzido</BaseBadge>
              <BaseBadge v-if="row.item.negative" data-part="item-surplus" tone="amber" shape="pill" :icon="TriangleAlert">Sobra</BaseBadge>
            </span>
            <span v-else class="font-bold text-text">Total do ciclo</span>
            <span v-if="row.item" class="text-xs text-text-muted">{{ row.item.unit }}</span>
          </span>
          <span class="flex shrink-0 flex-col items-end">
            <span class="text-2xs font-semibold tracking-wide text-text-muted uppercase">CMV</span>
            <span
              v-if="row.item"
              data-part="item-cmv"
              class="text-lg font-semibold tabular-nums"
              :class="row.item.negative ? 'text-amber' : 'text-text'"
              >{{ formatMoney(row.item.cmv) }}</span
            >
            <span v-else data-part="total-cmv" class="text-lg font-bold text-primary tabular-nums">{{ formatMoney(cycle.total) }}</span>
          </span>
        </div>
        <dl class="grid gap-x-3 text-sm" :class="adjusted ? 'grid-cols-2 gap-y-2 sm:grid-cols-4' : 'grid-cols-3'">
          <div v-for="entry in balances" :key="entry.key" class="flex min-w-0 flex-col gap-0.5">
            <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ entry.label }}</dt>
            <dd :data-part="`${row.item ? 'item' : 'total'}-${entry.key}`" :class="['tabular-nums', row.item ? 'text-text-body' : 'font-bold text-text']">{{ balance(row, entry.key) }}</dd>
          </div>
        </dl>
      </div>
    </template>
    <template #cell-item="{ row }">
      <span v-if="row.item" data-part="cycle-item" class="flex flex-col gap-0.5">
        <span class="flex flex-wrap items-center gap-2">
          <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
          <BaseBadge v-if="row.item.kind === 'semi_prepared'" shape="pill">Produzido</BaseBadge>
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
    <template #cell-adjustment="{ row }">
      <span :data-part="row.item ? 'item-adjustment' : 'total-adjustment'" class="tabular-nums" :class="row.item ? 'text-text-body' : 'font-bold text-text'">{{ adjustment(row) }}</span>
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
