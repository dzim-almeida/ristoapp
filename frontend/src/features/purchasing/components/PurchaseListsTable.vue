<script setup lang="ts">
import { ListChecks, Repeat } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { DUE_TODAY_BADGE, LISTS_SUBTITLE, PURCHASE_LIST_STATUS_BADGES } from '../constants'
import { PURCHASE_LIST_ROUTE_NAME, PURCHASE_ROUTE_NAME } from '../route'
import type { PurchaseListRow } from '../types'
import { frequencyText, listLastOrderText, nextDateShort, supplierNamesText } from '../utils'

const {
  lists,
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
  phone = false,
} = defineProps<{
  lists: PurchaseListRow[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** Phone: rows as cards, without sideways scrolling. */
  phone?: boolean
}>()

const emit = defineEmits<{
  clearFilters: []
  retry: []
  create: []
}>()

const columns: TableColumn[] = [
  { key: 'name', label: 'Lista' },
  { key: 'next', label: 'Próxima compra' },
  { key: 'last', label: 'Última compra' },
  { key: 'suppliers', label: 'Fornecedores' },
  { key: 'items', label: 'Insumos', align: 'end' },
]

const listLink = (row: PurchaseListRow) => ({ name: PURCHASE_LIST_ROUTE_NAME, params: { listId: row.id } })
const orderLink = (row: PurchaseListRow) => ({ name: PURCHASE_ROUTE_NAME, params: { purchaseId: row.last_purchase!.id } })
const linkClass =
  'rounded hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none'
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="lists"
      :row-key="(list: PurchaseListRow) => list.id"
      :loading="loading || busy"
      :stacked="phone"
      caption="Listas de compra"
    >
      <template #cell-name="{ row }">
        <div class="min-w-0 max-w-80">
          <RouterLink :to="listLink(row)" :class="[linkClass, 'block truncate font-semibold text-text']" :title="row.name">
            {{ row.name }}
          </RouterLink>
          <p class="mt-0.5 flex items-center gap-1 text-xs text-text-muted">
            <Repeat class="size-3 shrink-0" aria-hidden="true" />{{ frequencyText(row) }}
          </p>
        </div>
      </template>
      <template #cell-next="{ row }">
        <BaseBadge v-if="row.due_today" :tone="DUE_TODAY_BADGE.tone" dot>{{ DUE_TODAY_BADGE.label }}</BaseBadge>
        <BaseBadge v-else-if="row.status === 'inactive'" :tone="PURCHASE_LIST_STATUS_BADGES.inactive.tone" dot>{{
          PURCHASE_LIST_STATUS_BADGES.inactive.label
        }}</BaseBadge>
        <span v-else-if="row.next_dates[0]" class="text-text">{{ nextDateShort(row.next_dates[0]) }}</span>
        <span v-else class="text-text-muted">—</span>
      </template>
      <template #cell-last="{ row }">
        <div v-if="row.last_purchase">
          <RouterLink :to="orderLink(row)" :class="[linkClass, 'font-semibold text-text']">{{ row.last_purchase.code }}</RouterLink>
          <p class="mt-0.5 text-xs text-text-muted">{{ listLastOrderText(row.last_purchase) }}</p>
        </div>
        <span v-else class="text-text-muted">—</span>
      </template>
      <template #cell-suppliers="{ row }">
        <span :class="row.suppliers_count === 0 ? 'text-text-muted' : 'text-text'">{{
          supplierNamesText(row.supplier_names, row.suppliers_count)
        }}</span>
      </template>
      <template #cell-items="{ row }">
        <span class="tabular-nums">{{ row.items_count }}</span>
      </template>

      <!-- Phone: one card per list (Purchasing 15 §9.2) -->
      <template #card="{ row }">
        <div class="flex flex-col gap-2 p-4">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <RouterLink :to="listLink(row)" :class="[linkClass, 'min-w-0 truncate font-semibold text-text']" :title="row.name">
              {{ row.name }}
            </RouterLink>
            <BaseBadge v-if="row.due_today" :tone="DUE_TODAY_BADGE.tone" dot>{{ DUE_TODAY_BADGE.label }}</BaseBadge>
            <BaseBadge v-else-if="row.status === 'inactive'" :tone="PURCHASE_LIST_STATUS_BADGES.inactive.tone" dot>{{
              PURCHASE_LIST_STATUS_BADGES.inactive.label
            }}</BaseBadge>
          </div>
          <p class="flex items-center gap-1 text-xs text-text-muted">
            <Repeat class="size-3 shrink-0" aria-hidden="true" />{{ frequencyText(row) }}
          </p>
          <p v-if="!row.due_today && row.status === 'active' && row.next_dates[0]" class="text-sm text-text">
            Próxima compra: {{ nextDateShort(row.next_dates[0]) }}
          </p>
          <p v-if="row.last_purchase" class="text-sm text-text">
            Última compra:
            <RouterLink :to="orderLink(row)" :class="[linkClass, 'font-semibold']">{{ row.last_purchase.code }}</RouterLink>
            <span class="text-text-muted"> · {{ listLastOrderText(row.last_purchase) }}</span>
          </p>
          <p class="text-sm" :class="row.suppliers_count === 0 ? 'text-text-muted' : 'text-text'">
            {{ supplierNamesText(row.supplier_names, row.suppliers_count) }}
          </p>
          <p class="text-sm text-text tabular-nums">{{ row.items_count }} {{ row.items_count === 1 ? 'insumo' : 'insumos' }}</p>
        </div>
      </template>

      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as listas de compra" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma lista encontrada"
          description="Ajuste a busca ou o filtro de situação."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else :icon="ListChecks" title="Nenhuma lista de compra ainda" :description="LISTS_SUBTITLE" as="h3">
          <template #actions>
            <BaseButton @click="emit('create')">Nova lista</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
