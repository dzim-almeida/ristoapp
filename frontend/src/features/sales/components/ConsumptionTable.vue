<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core'
import { computed, toRef } from 'vue'

import { BaseBadge, BaseEmptyState, BaseTable, BaseTableFooter, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { useExpectedItems } from '../composables/useExpectedItems'
import { CONSUMPTION_PAGE_SIZE } from '../constants'
import type { ConsumptionRow } from '../types'
import { formatQuantity, formatUnitCost, hasNoCost, itemSubtitle, shareOfTotal } from '../utils'
import ExpectedItemsFilters from './ExpectedItemsFilters.vue'

// The expected consumption of the review and of the stored posting (Sales 36 D2): the most expensive
// first. The cost column exists only when the lines carry it (the posting does not keep it)
const props = defineProps<{ rows: ConsumptionRow[] }>()

const phone = useMediaQuery('(max-width: 639px)')
const hasCost = computed(() => props.rows.some((row) => row.unitCost !== undefined))
const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo' },
  { key: 'expected', label: 'Esperado', align: 'end' },
  ...(hasCost.value ? [{ key: 'cost', label: 'Custo médio', align: 'end' as const }] : []),
  { key: 'value', label: 'Valor', align: 'end' },
])

const { search, kind, page, visible, pageRows, total, filtered } = useExpectedItems(toRef(props, 'rows'), CONSUMPTION_PAGE_SIZE)
const emptyText = computed(() => (filtered.value ? 'Nenhum insumo encontrado.' : 'Nenhum insumo no consumo esperado.'))
</script>

<template>
  <section aria-label="Consumo esperado por insumo" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <ExpectedItemsFilters v-model:search="search" v-model:kind="kind" class="border-b border-divider bg-surface-muted/40 p-5" />
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="pageRows" :row-key="(row: ConsumptionRow) => row.id" caption="Consumo esperado por insumo" :stacked="phone">
        <template #cell-item="{ row }">
          <div class="flex min-w-32 flex-col gap-0.5">
            <span data-part="name" class="font-semibold break-words text-text">{{ row.name }}</span>
            <span data-part="subtitle" class="text-2xs text-text-muted">{{ itemSubtitle(row, row.isResale) }}</span>
          </div>
        </template>
        <template #cell-expected="{ row }">
          <span data-part="expected" class="font-semibold whitespace-nowrap text-text">{{ formatQuantity(row.quantity, row.unit) }}</span>
        </template>
        <template #cell-cost="{ row }">
          <span data-part="unit-cost" class="whitespace-nowrap text-text-body">{{ formatUnitCost(row.unitCost ?? null, row.unit) }}</span>
        </template>
        <template #cell-value="{ row }">
          <div class="flex flex-col items-end gap-0.5 whitespace-nowrap">
            <BaseBadge v-if="hasNoCost(row)" data-part="value" tone="amber" shape="pill" size="sm">Sem custo</BaseBadge>
            <template v-else>
              <span data-part="value" class="font-semibold text-text tabular-nums">{{ formatMoney(row.value) }}</span>
              <span data-part="share" class="text-2xs text-text-muted">{{ shareOfTotal(row.value, total) }}</span>
            </template>
          </div>
        </template>

        <template #card="{ row }">
          <p data-part="name" class="font-semibold break-words text-text">{{ row.name }}</p>
          <p data-part="subtitle" class="text-2xs text-text-muted">{{ itemSubtitle(row, row.isResale) }}</p>
          <dl class="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-sm">
            <dt class="text-text-muted">Esperado</dt>
            <dd data-part="expected" class="text-right font-semibold text-text">{{ formatQuantity(row.quantity, row.unit) }}</dd>
            <template v-if="hasCost">
              <dt class="text-text-muted">Custo médio</dt>
              <dd data-part="unit-cost" class="text-right text-text-body">{{ formatUnitCost(row.unitCost ?? null, row.unit) }}</dd>
            </template>
            <dt class="text-text-muted">Valor</dt>
            <dd class="flex flex-col items-end gap-0.5">
              <BaseBadge v-if="hasNoCost(row)" data-part="value" tone="amber" shape="pill" size="sm">Sem custo</BaseBadge>
              <template v-else>
                <span data-part="value" class="font-semibold text-text tabular-nums">{{ formatMoney(row.value) }}</span>
                <span data-part="share" class="text-2xs text-text-muted">{{ shareOfTotal(row.value, total) }}</span>
              </template>
            </dd>
          </dl>
        </template>

        <template #empty>
          <BaseEmptyState :title="emptyText" as="h3" />
        </template>
      </BaseTable>
    </div>
    <BaseTableFooter
      v-model:page="page"
      :page-size="CONSUMPTION_PAGE_SIZE"
      :count="pageRows.length"
      :total="visible.length"
      :noun="(n: number) => (n === 1 ? 'insumo' : 'insumos')"
    />
  </section>
</template>
