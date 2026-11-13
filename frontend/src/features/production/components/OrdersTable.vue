<script setup lang="ts">
import { RouterLink } from 'vue-router'

import {
  BaseAvatar,
  BaseBadge,
  BaseButton,
  BaseEmptyState,
  BaseTable,
  BaseTooltip,
  type TableColumn,
} from '@/shared/components'

import { LOT_ROUTE_NAME, ORDER_ROUTE_NAME } from '../route'
import type { OrderListItem } from '../types'
import { formatDateTime, formatQuantity, openedFor, percentBelow } from '../utils'
import OrderActionsMenu from './OrderActionsMenu.vue'
import { LOSS_BADGE, LOW_YIELD_BADGE, ORDER_STATUS_DOT } from './order-status-presentation'
import OrderStatusBadge from './OrderStatusBadge.vue'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const {
  orders,
  loading = false,
  busy = false,
  hasFilters = false,
  now = new Date(),
} = defineProps<{
  orders: OrderListItem[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  hasFilters?: boolean
  /** Clock of "aberta há…" (tests and stories pass a fixed one). */
  now?: Date
}>()

const emit = defineEmits<{ clearFilters: [] }>()

// Decision 32: no values in R$ here (decision 26)
const columns: TableColumn[] = [
  { key: 'code', label: 'Código / Data' },
  // The recipe name stays while the table scrolls: it is what the cook reads (audit ENH-007)
  { key: 'recipe', label: 'Ficha técnica', sticky: true },
  { key: 'planned', label: 'Previsto', align: 'end' },
  { key: 'actual', label: 'Rendido', align: 'end' },
  { key: 'status', label: 'Status' },
  { key: 'author', label: 'Responsável' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="orders"
      :row-key="(order: OrderListItem) => order.id"
      caption="Ordens de produção"
      :loading="loading || busy"
      :row-muted="(order: OrderListItem) => order.status === 'cancelled'"
    >
      <template #cell-code="{ row }">
        <!-- The API code, without "#" (D2) -->
        <RouterLink
          :to="{ name: routeName(ORDER_ROUTE_NAME), params: { orderId: row.id } }"
          class="font-mono text-xs font-bold whitespace-nowrap text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        >
          {{ row.code }}
        </RouterLink>
        <p class="mt-0.5 text-xs whitespace-nowrap text-text-muted">{{ formatDateTime(row.created_at) }}</p>
      </template>
      <template #cell-recipe="{ row }">
        <p class="flex max-w-56 min-w-0 items-center gap-2">
          <span data-part="status-dot" :class="['size-2 shrink-0 rounded-full', ORDER_STATUS_DOT[row.status]]" aria-hidden="true" />
          <span class="font-medium" :class="row.status === 'cancelled' ? 'text-text-body' : 'text-text'">{{ row.recipe.name }}</span>
        </p>
        <p class="mt-0.5 pl-4 text-xs text-text-muted">{{ row.recipe.category_name }}</p>
      </template>
      <template #cell-planned="{ row }">
        <span class="font-mono text-sm whitespace-nowrap tabular-nums">{{ formatQuantity(row.planned_quantity, row.unit) }}</span>
      </template>
      <template #cell-actual="{ row }">
        <span data-part="actual" class="font-mono text-sm whitespace-nowrap tabular-nums">
          {{ row.actual_quantity === null ? '—' : formatQuantity(row.actual_quantity, row.unit) }}
        </span>
      </template>
      <template #cell-status="{ row }">
        <div class="flex flex-wrap items-center gap-1.5">
          <OrderStatusBadge :status="row.status" />
          <BaseBadge v-if="row.cancel_kind === 'loss'" :tone="LOSS_BADGE.tone" :icon="LOSS_BADGE.icon" shape="pill">
            {{ LOSS_BADGE.label }}
          </BaseBadge>
          <BaseTooltip
            v-if="row.low_yield && row.yield_variance_percent"
            :text="`Rendeu ${percentBelow(row.yield_variance_percent)}% abaixo do previsto`"
          >
            <span tabindex="0" class="inline-flex rounded-full focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
              <BaseBadge :tone="LOW_YIELD_BADGE.tone" :icon="LOW_YIELD_BADGE.icon" shape="pill">{{ LOW_YIELD_BADGE.label }}</BaseBadge>
            </span>
          </BaseTooltip>
          <!-- Pending with semi-prepared items: what is separated for it (V6), on the line of the
               status while it fits (production review R11) -->
          <BaseBadge
            v-if="row.status === 'pending' && row.separation_status"
            data-part="separation"
            :tone="row.separation_status === 'separated' ? 'success' : 'neutral'"
            shape="pill"
          >
            {{ row.separation_status === 'separated' ? 'Separado' : 'Falta separar' }}
          </BaseBadge>
        </div>
        <!-- Completed after the lots: the lot it became (Production 07) -->
        <RouterLink
          v-if="row.lot"
          data-part="lot"
          :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: row.lot.id } }"
          class="mt-1 block font-mono text-xs font-bold whitespace-nowrap text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        >
          Lote {{ row.lot.code }}
        </RouterLink>
        <p v-if="row.status === 'pending'" data-part="opened-for" class="mt-1 text-xs text-text-muted">
          {{ openedFor(row.created_at, now) }}
        </p>
      </template>
      <template #cell-author="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.responsible_name" size="sm" />
          <span class="max-w-32 truncate text-sm text-text-body" :title="row.responsible_name">{{ row.responsible_name }}</span>
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <OrderActionsMenu :order="row" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="hasFilters"
          title="Nenhuma ordem encontrada com esses filtros."
          description="Ajuste a busca ou os filtros."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhuma ordem de produção ainda."
          description="As ordens abertas aparecem aqui com o previsto, o rendido e quem abriu."
          as="h3"
        >
          <template #actions>
            <slot name="empty-actions" />
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
