<script setup lang="ts">
import { RouterLink } from 'vue-router'

import { BaseAvatar, BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { ORDER_ROUTE_NAME } from '../constants'

import type { Movement } from '../types'
import { formatAbsoluteMoney, formatDateTime, formatSignedQuantity, formatUnitCost } from '../utils'
import MovementActionsMenu from './MovementActionsMenu.vue'
import MovementTypeBadge from './MovementTypeBadge.vue'

const {
  movements,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
} = defineProps<{
  movements: Movement[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  details: [movement: Movement]
  reverse: [movement: Movement]
  clearFilters: []
  retry: []
}>()

const columns: TableColumn[] = [
  { key: 'code', label: 'Código / Data' },
  { key: 'item', label: 'Insumo / Categoria' },
  { key: 'type', label: 'Tipo' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  { key: 'value', label: 'Valor', align: 'end' },
  { key: 'actor', label: 'Usuário' },
  { key: 'reason', label: 'Motivo' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const isOutgoing = (movement: Movement) => movement.quantity.startsWith('-')
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="movements"
      :row-key="(movement: Movement) => movement.id"
      caption="Histórico de movimentações"
      :loading="loading || busy"
    >
      <template #cell-code="{ row }">
        <span class="flex flex-col gap-0.5">
          <span data-part="code" class="font-mono text-sm font-semibold whitespace-nowrap text-primary">{{ row.code }}</span>
          <span class="text-xs whitespace-nowrap text-text-muted">{{ formatDateTime(row.created_at) }}</span>
        </span>
      </template>
      <template #cell-item="{ row }">
        <span class="flex max-w-44 min-w-0 flex-col gap-0.5">
          <span class="truncate font-semibold text-text" :title="row.item.name">{{ row.item.name }}</span>
          <span class="truncate text-xs text-text-muted">{{ row.item.category_name }}</span>
        </span>
      </template>
      <template #cell-type="{ row }">
        <span class="flex flex-wrap items-center gap-1.5">
          <MovementTypeBadge :type="row.movement_type" :origin="row.origin" />
          <BaseBadge v-if="row.reversed_by" size="sm" data-part="reversed">Estornado</BaseBadge>
        </span>
      </template>
      <template #cell-quantity="{ row }">
        <span
          data-part="quantity"
          class="font-semibold whitespace-nowrap tabular-nums"
          :class="isOutgoing(row) ? 'text-danger-text' : 'text-success-text'"
        >
          {{ formatSignedQuantity(row.quantity, row.quantity_unit) }}
        </span>
      </template>
      <template #cell-value="{ row }">
        <span class="flex flex-col items-end gap-0.5">
          <span data-part="value" class="font-semibold whitespace-nowrap text-text tabular-nums">
            {{ formatAbsoluteMoney(row.total_value) }}
          </span>
          <span v-if="row.unit_cost !== null" data-part="unit-cost" class="text-xs whitespace-nowrap text-text-muted">
            {{ formatUnitCost(row.unit_cost, row.quantity_unit) }}
          </span>
        </span>
      </template>
      <template #cell-actor="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.actor_name" size="sm" />
          <span class="max-w-32 truncate text-sm text-text-body" :title="row.actor_name">{{ row.actor_name }}</span>
        </span>
      </template>
      <template #cell-reason="{ row }">
        <!-- The production order first: it is the "why" of the line (Transactions 12 D1) -->
        <RouterLink
          v-if="row.reference"
          data-part="order-link"
          :to="{ name: ORDER_ROUTE_NAME, params: { orderId: row.reference.id } }"
          class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        >
          {{ row.reference.code }}
        </RouterLink>
        <!-- One line; the whole text in the title (decision 30) -->
        <span data-part="reason" class="block max-w-48 truncate text-sm text-text-body" :title="row.reason ?? undefined">
          {{ row.reason ?? '—' }}
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <MovementActionsMenu :movement="row" @details="emit('details', $event)" @reverse="emit('reverse', $event)" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as movimentações." :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhuma movimentação encontrada com esses filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else title="Nenhuma movimentação neste período." as="h3" />
      </template>
    </BaseTable>
  </div>
</template>
