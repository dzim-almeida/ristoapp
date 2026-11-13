<script setup lang="ts">
import { ArrowLeftRight } from '@lucide/vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { BaseBadge, BaseIconTile, BaseLink, BasePagination, BaseTable, type BadgeTone, type TableColumn } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { LOT_MOVEMENTS_PAGE_SIZE, UNIT_LABELS } from '../constants'
import { ORDER_ROUTE_NAME } from '../route'
import type { LotMovement, Paginated, Unit } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const {
  movements,
  unit,
  page,
  loading = false,
  movementsLink = null,
} = defineProps<{
  movements: Paginated<LotMovement> | null
  unit: Unit
  page: number
  loading?: boolean
  /** "Ver em Movimentações": admin and stockist (decision 37). */
  movementsLink?: RouteLocationRaw | null
}>()

const emit = defineEmits<{ 'update:page': [page: number] }>()

const columns: TableColumn[] = [
  { key: 'date', label: 'Data / Usuário' },
  { key: 'type', label: 'Tipo' },
  { key: 'reference', label: 'Referência' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  { key: 'balance', label: 'Saldo', align: 'end' },
]

// The label comes from the API ("Consumo em OP" is a screen label, decision 72)
const TONES: Record<string, BadgeTone> = {
  production_output: 'success',
  production_use: 'info',
  waste: 'danger',
  reversal: 'violet',
  purchase: 'success',
  stock_adjustment: 'neutral',
  initial_balance: 'neutral',
}

function signed(value: string): string {
  const negative = value.startsWith('-')
  const text = `${formatDecimal(value.replace(/^-/, ''))} ${UNIT_LABELS[unit]}`
  return negative ? `−${text}` : `+${text}`
}
</script>

<template>
  <section aria-labelledby="lot-movements-title" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-wrap items-start justify-between gap-3 p-6 pb-4">
      <div class="flex items-start gap-3">
        <BaseIconTile :icon="ArrowLeftRight" tone="brand" size="sm" />
        <div>
          <h2 id="lot-movements-title" class="text-base font-semibold text-text">Movimentações do Lote</h2>
          <p class="text-xs text-text-muted">Para onde foi o saldo deste lote.</p>
        </div>
      </div>
      <BaseLink v-if="movementsLink" data-part="movements-link" :to="movementsLink" size="sm">Ver em Movimentações</BaseLink>
    </header>
    <div class="border-t border-divider [&>div]:rounded-none [&>div]:border-0">
      <BaseTable
        :columns="columns"
        :rows="movements?.data ?? []"
        :row-key="(row: LotMovement) => `${row.movement_code}-${row.created_at}`"
        caption="Movimentações do lote"
        :loading="loading"
      >
        <template #cell-date="{ row }">
          <p class="text-sm whitespace-nowrap text-text">{{ formatDateTime(row.created_at) }}</p>
          <p class="text-xs text-text-muted">{{ row.actor_name }}</p>
        </template>
        <template #cell-type="{ row }">
          <BaseBadge :tone="TONES[row.movement_type] ?? 'neutral'" shape="pill" size="sm" class="whitespace-nowrap">{{ row.label }}</BaseBadge>
        </template>
        <template #cell-reference="{ row }">
          <RouterLink
            v-if="row.reference"
            :to="{ name: routeName(ORDER_ROUTE_NAME), params: { orderId: row.reference.id } }"
            class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ row.reference.code }}
          </RouterLink>
          <p v-else class="font-mono text-xs font-bold text-text-body">{{ row.movement_code }}</p>
          <p v-if="row.reason" class="text-xs text-text-muted">{{ row.reason }}</p>
        </template>
        <template #cell-quantity="{ row }">
          <span
            class="font-semibold whitespace-nowrap tabular-nums"
            :class="row.quantity.startsWith('-') ? 'text-danger' : 'text-success-text'"
          >
            {{ signed(row.quantity) }}
          </span>
        </template>
        <template #cell-balance="{ row }">
          <span class="whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.lot_balance_after, unit) }}</span>
        </template>
      </BaseTable>
    </div>
    <BasePagination
      v-if="movements && movements.meta.total_pages > 1"
      :page="page"
      :page-size="LOT_MOVEMENTS_PAGE_SIZE"
      :total="movements.meta.total_items"
      label="Paginação das movimentações do lote"
      class="border-t border-divider px-5 py-3"
      @update:page="emit('update:page', $event)"
    />
  </section>
</template>
