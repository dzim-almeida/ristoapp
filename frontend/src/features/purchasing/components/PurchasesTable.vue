<script setup lang="ts">
import { FileText, ShoppingCart } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { PURCHASE_ROUTE_NAME } from '../route'
import type { PurchaseListEntry, PurchaseTab } from '../types'
import { formatDateTime, purchaseDateText, sourceListText, supplierNamesText } from '../utils'
import PurchaseRowMenu from './PurchaseRowMenu.vue'
import PurchaseStatusBadge from './PurchaseStatusBadge.vue'

const {
  purchases,
  tab = 'purchases',
  loading = false,
  busy = false,
  error = null,
  hasFilters = false,
  phone = false,
  actionsDisabled = false,
} = defineProps<{
  purchases: PurchaseListEntry[]
  tab?: PurchaseTab
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page, tab or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** Phone: rows as cards, without sideways scrolling. */
  phone?: boolean
  /** A discard or a cancel is going on: the menus wait. */
  actionsDisabled?: boolean
}>()

const emit = defineEmits<{
  clearFilters: []
  retry: []
  create: []
  discard: [purchase: PurchaseListEntry]
  cancel: [purchase: PurchaseListEntry]
}>()

const isDrafts = computed(() => tab === 'drafts')
const columns = computed<TableColumn[]>(() =>
  isDrafts.value
    ? [
        { key: 'name', label: 'Compra' },
        { key: 'items', label: 'Insumos', align: 'end' },
        { key: 'total', label: 'Total estimado', align: 'end' },
        { key: 'updated', label: 'Atualizado em' },
        { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
      ]
    : [
        { key: 'name', label: 'Compra' },
        { key: 'suppliers', label: 'Fornecedores' },
        { key: 'items', label: 'Insumos', align: 'end' },
        { key: 'total', label: 'Total estimado', align: 'end' },
        { key: 'date', label: 'Data' },
        { key: 'status', label: 'Situação' },
        { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
      ],
)
const link = (row: PurchaseListEntry) => ({ name: PURCHASE_ROUTE_NAME, params: { purchaseId: row.id } })
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="purchases"
      :row-key="(purchase: PurchaseListEntry) => purchase.id"
      :loading="loading || busy"
      :stacked="phone"
      :caption="isDrafts ? 'Rascunhos' : 'Compras'"
    >
      <template #cell-name="{ row }">
        <div class="min-w-0 max-w-80">
          <RouterLink
            :to="link(row)"
            class="block truncate rounded font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :title="row.name"
          >
            {{ row.name }}
          </RouterLink>
          <p class="mt-0.5 truncate text-xs text-text-muted" :title="sourceListText(row)">{{ sourceListText(row) }}</p>
        </div>
      </template>
      <template #cell-suppliers="{ row }">
        <span :class="row.suppliers_count === 0 ? 'text-text-muted' : 'text-text'">{{
          supplierNamesText(row.supplier_names, row.suppliers_count)
        }}</span>
      </template>
      <template #cell-items="{ row }">
        <span class="tabular-nums">{{ row.items_count }}</span>
      </template>
      <template #cell-total="{ row }">
        <span class="tabular-nums">{{ formatMoney(row.estimated_total) }}</span>
      </template>
      <template #cell-date="{ row }">
        <span class="text-text-muted">{{ purchaseDateText(row) }}</span>
      </template>
      <template #cell-updated="{ row }">
        <span class="text-text-muted">{{ formatDateTime(row.updated_at) }}</span>
      </template>
      <template #cell-status="{ row }">
        <PurchaseStatusBadge :purchase="row" />
      </template>
      <template #cell-actions="{ row }">
        <PurchaseRowMenu :purchase="row" :disabled="actionsDisabled" @discard="emit('discard', $event)" @cancel="emit('cancel', $event)" />
      </template>

      <!-- Phone: one card per purchase (Purchasing 05 §9.2) -->
      <template #card="{ row }">
        <div class="flex flex-col gap-2 p-4">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <RouterLink
              :to="link(row)"
              class="min-w-0 truncate rounded font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
              :title="row.name"
            >
              {{ row.name }}
            </RouterLink>
            <div class="flex shrink-0 items-center gap-1">
              <PurchaseStatusBadge v-if="!isDrafts" :purchase="row" />
              <PurchaseRowMenu :purchase="row" :disabled="actionsDisabled" @discard="emit('discard', $event)" @cancel="emit('cancel', $event)" />
            </div>
          </div>
          <p class="truncate text-xs text-text-muted" :title="sourceListText(row)">{{ sourceListText(row) }}</p>
          <p v-if="!isDrafts" class="text-sm" :class="row.suppliers_count === 0 ? 'text-text-muted' : 'text-text'">
            {{ supplierNamesText(row.supplier_names, row.suppliers_count) }}
          </p>
          <p class="text-sm text-text tabular-nums">
            {{ row.items_count }} {{ row.items_count === 1 ? 'insumo' : 'insumos' }} · {{ formatMoney(row.estimated_total) }}
          </p>
          <p class="text-xs text-text-muted">
            {{ isDrafts ? `Atualizado em ${formatDateTime(row.updated_at)}` : purchaseDateText(row) }}
          </p>
        </div>
      </template>

      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as compras" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma compra encontrada"
          description="Ajuste a busca, a situação, o período ou o fornecedor."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="isDrafts"
          :icon="FileText"
          title="Nenhum rascunho salvo"
          description="Os rascunhos ficam aqui até virarem compra ou serem descartados."
          as="h3"
        >
          <template #actions>
            <BaseButton @click="emit('create')">Nova compra</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          :icon="ShoppingCart"
          title="Nenhuma compra feita ainda"
          description="Monte a primeira compra com os insumos e os fornecedores de cada um."
          as="h3"
        >
          <template #actions>
            <BaseButton @click="emit('create')">Nova compra</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
