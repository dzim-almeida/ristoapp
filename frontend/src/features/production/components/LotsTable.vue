<script setup lang="ts">
import { Snowflake } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAvatar, BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { LOT_ROUTE_NAME } from '../route'
import type { AnyLotListItem } from '../types'
import { balancePercent, expiryText, formatDateTime, formatQuantity, isManagerLot, lotPortionsText } from '../utils'
import { LOT_BAR, LOT_DOT, LOT_STATUS_PRESENTATION } from './lot-presentation'
import LotActionsMenu from './LotActionsMenu.vue'
import LotStatusBadge from './LotStatusBadge.vue'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const {
  lots,
  loading = false,
  busy = false,
  hasFilters = false,
  now = new Date(),
} = defineProps<{
  /** Admin and stockist: the balance in kg; the cook and the device: the portions (D01, D02). */
  lots: AnyLotListItem[]
  loading?: boolean
  busy?: boolean
  hasFilters?: boolean
  /** Clock of "vence em…" (tests and stories pass a fixed one). */
  now?: Date
}>()

const emit = defineEmits<{ clearFilters: []; discard: [lot: AnyLotListItem]; loss: [lot: AnyLotListItem] }>()

// The cook and the device get portions, not kg (D01): their list has no "Responsável", so the
// actions fit 1280 px
const portionsView = computed(() => lots.length > 0 && !isManagerLot(lots[0]!))

// Frame 533-2 (D02) and D01; ordered by the API (expiry first, PVPS)
const columns = computed<TableColumn[]>(() => [
  { key: 'code', label: 'Lote / Fabricação' },
  { key: 'item', label: 'Insumo' },
  { key: 'expiry', label: 'Validade / Conservação' },
  portionsView.value ? { key: 'balance', label: 'Porções' } : { key: 'balance', label: 'Saldo', align: 'end' },
  { key: 'status', label: 'Situação' },
  ...(portionsView.value ? [] : [{ key: 'author', label: 'Responsável' } satisfies TableColumn]),
  // Production review R15: the detail of the lot and the discard of an expired one
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

/** The bar of the portions still stored (D01); a whole lot has none. */
const portionsPercent = (lot: AnyLotListItem) =>
  'portion_count' in lot && lot.portioning === 'portions' && lot.portion_count
    ? Math.round((lot.labels_in_stock / lot.portion_count) * 100)
    : null

const labelsNoun = (count: number) => (count === 1 ? '1 etiqueta' : `${count} etiquetas`)
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <BaseTable
      :columns="columns"
      :rows="lots"
      :row-key="(lot: AnyLotListItem) => lot.id"
      caption="Lotes e validade"
      :loading="loading || busy"
      :row-muted="(lot: AnyLotListItem) => lot.status === 'depleted'"
    >
      <template #cell-code="{ row }">
        <RouterLink
          :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: row.id } }"
          class="font-mono text-xs font-bold whitespace-nowrap text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        >
          {{ row.code }}
        </RouterLink>
        <p class="mt-0.5 text-xs whitespace-nowrap text-text-muted">{{ formatDateTime(row.produced_at) }}</p>
      </template>
      <template #cell-item="{ row }">
        <p class="flex max-w-56 min-w-0 items-center gap-2">
          <span :class="['size-2 shrink-0 rounded-full', LOT_DOT[row.status]]" aria-hidden="true" />
          <span class="truncate font-medium text-text" :title="row.item.name">{{ row.item.name }}</span>
        </p>
        <p class="mt-0.5 pl-4 text-xs text-text-muted">{{ row.item.category_name }}</p>
      </template>
      <template #cell-expiry="{ row }">
        <p class="flex flex-wrap items-center gap-1.5">
          <span class="text-sm whitespace-nowrap" :class="row.status === 'expired' ? 'font-semibold text-danger' : 'text-text'">
            {{ formatDateTime(row.expires_at) }}
          </span>
          <BaseBadge v-if="row.limited_by_shorter_expiry" data-part="shorter-expiry" tone="info" size="sm">Menor prazo</BaseBadge>
        </p>
        <!-- May wrap: with the column of actions the table fits 1440 px without scrolling (review R15) -->
        <p class="mt-0.5 flex items-start gap-1 text-xs text-text-muted">
          <Snowflake class="mt-0.5 size-3 shrink-0" aria-hidden="true" />
          {{ row.conservation_mode.name }} · {{ row.conservation_mode.temperature_range }}
        </p>
      </template>
      <template #cell-balance="{ row }">
        <div v-if="!isManagerLot(row)" class="flex w-40 flex-col gap-1.5">
          <p data-part="lot-portions" class="text-sm font-semibold whitespace-nowrap text-text tabular-nums">{{ lotPortionsText(row) }}</p>
          <span v-if="portionsPercent(row) !== null" class="h-1 w-full overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
            <span
              data-part="portions-bar"
              :class="['block h-full rounded-full', LOT_BAR[row.status]]"
              :style="{ width: `${portionsPercent(row)}%` }"
            />
          </span>
        </div>
        <div v-else class="ml-auto flex w-24 flex-col items-end gap-1">
          <span class="text-sm font-bold whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.balance, row.item.unit) }}</span>
          <span class="h-1 w-full overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
            <span
              data-part="balance-bar"
              :class="['block h-full rounded-full', LOT_BAR[row.status]]"
              :style="{ width: `${balancePercent(row.balance, row.initial_quantity)}%` }"
            />
          </span>
          <span class="text-xs whitespace-nowrap text-text-muted">
            de {{ formatQuantity(row.initial_quantity, row.item.unit) }} · {{ labelsNoun(row.label_count) }}
          </span>
        </div>
      </template>
      <template #cell-status="{ row }">
        <LotStatusBadge :status="row.status" />
        <p data-part="expiry-text" class="mt-1 text-xs whitespace-nowrap" :class="LOT_STATUS_PRESENTATION[row.status].text">
          {{ expiryText(row, now) }}
        </p>
      </template>
      <template #cell-author="{ row }">
        <span class="flex items-center gap-2">
          <BaseAvatar :name="row.created_by_name" size="sm" />
          <span class="max-w-28 truncate text-sm text-text-body" :title="row.created_by_name">{{ row.created_by_name }}</span>
        </span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <LotActionsMenu :lot="row" @loss="emit('loss', row)" @discard="emit('discard', row)" />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="hasFilters" title="Nenhum lote encontrado com esses filtros." description="Ajuste a busca ou os filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          title="Nenhum lote ainda."
          description="Cada produção concluída vira um lote, com a validade, o saldo e as etiquetas."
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
