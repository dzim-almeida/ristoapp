<script setup lang="ts">
import { AlertTriangle, Info, List, Trash2 } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'

import { BaseBadge, BaseEmptyState, BaseIconButton, BaseSectionHeader, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { LIST_QUANTITY_HINT, UNIT_LABELS } from '../constants'
import type { PurchaseListItem } from '../types'
import { itemsNoun, listItemMeta, listLastPurchaseText, listProblemLabel, listSupplierText } from '../utils'

const {
  items,
  removable = false,
  pendingItemIds = [],
  errors = {},
} = defineProps<{
  items: PurchaseListItem[]
  /** The edit form (Purchasing 16) turns the trash button on. */
  removable?: boolean
  /** Items added in the form and not saved yet (Purchasing 16). */
  pendingItemIds?: string[]
  /** Error of the API by item id (Purchasing 16 §10): shown on the row of the item. */
  errors?: Record<string, string>
}>()

const emit = defineEmits<{ remove: [itemId: string] }>()

const phone = useMediaQuery('(max-width: 639px)')

const columns = (): TableColumn[] => [
  { key: 'item', label: 'Insumo' },
  { key: 'supplier', label: 'Fornecedor' },
  { key: 'last', label: 'Última compra' },
  { key: 'price', label: 'Preço de referência', align: 'end' },
  ...(removable ? [{ key: 'actions', label: 'Ações', hideLabel: true, align: 'end' as const }] : []),
]

const priceText = (row: PurchaseListItem) =>
  row.reference_price === null ? null : `${formatMoney(row.reference_price)}/${UNIT_LABELS[row.item.unit]}`
const isPending = (row: PurchaseListItem) => pendingItemIds.includes(row.item.id)
// A new item has no reading of its last purchase until the save (Purchasing 16 D4): the search knows only its price
const pendingPrice = (row: PurchaseListItem) =>
  isPending(row) && row.pending_last_price ? `${formatMoney(row.pending_last_price)}/${UNIT_LABELS[row.item.unit]}` : null
const lastText = (row: PurchaseListItem) => (isPending(row) ? (pendingPrice(row) ?? '—') : listLastPurchaseText(row.last_purchase, row.item.unit))
</script>

<template>
  <section aria-labelledby="purchase-list-items-title" class="flex flex-col gap-4">
    <BaseSectionHeader id="purchase-list-items-title" title="Insumos da lista" :icon="List">
      <template #aside>
        <BaseBadge size="md" aria-live="polite">{{ items.length }} {{ itemsNoun(items.length) }}</BaseBadge>
      </template>
    </BaseSectionHeader>

    <!-- The form puts the search of items here: header, search, table -->
    <slot name="toolbar" />

    <div class="[&>div]:rounded-xl">
      <BaseTable :columns="columns()" :rows="items" :row-key="(row: PurchaseListItem) => row.id" :stacked="phone" caption="Insumos da lista">
        <template #cell-item="{ row }">
          <div class="min-w-0 max-w-72">
            <p class="truncate font-semibold text-text" :title="row.item.name">
              {{ row.item.name }}
              <BaseBadge v-if="isPending(row)" tone="info" class="ml-1 align-middle">Novo</BaseBadge>
            </p>
            <p class="mt-0.5 text-xs text-text-muted">{{ listItemMeta(row) }}</p>
            <BaseBadge v-if="listProblemLabel(row)" tone="amber" :icon="AlertTriangle" class="mt-1.5 whitespace-normal">{{
              listProblemLabel(row)
            }}</BaseBadge>
            <p v-if="errors[row.item.id]" class="mt-1.5 text-xs text-danger-text" role="alert">{{ errors[row.item.id] }}</p>
          </div>
        </template>
        <template #cell-supplier="{ row }">
          <div :class="listSupplierText(row).name === 'Sem fornecedor' ? 'text-text-muted' : 'text-text'">
            <p>{{ listSupplierText(row).name }}</p>
            <p v-if="listSupplierText(row).detail" class="mt-0.5 text-xs text-text-muted">{{ listSupplierText(row).detail }}</p>
          </div>
        </template>
        <template #cell-last="{ row }">
          <div v-if="pendingPrice(row)" class="text-text">
            <p class="tabular-nums">{{ pendingPrice(row) }}</p>
            <p class="mt-0.5 text-xs text-text-muted">preço da última compra</p>
          </div>
          <span v-else :class="row.last_purchase ? 'text-text' : 'text-text-muted'">{{ lastText(row) }}</span>
        </template>
        <template #cell-price="{ row }">
          <span v-if="row.problem === 'item_inactive'" class="text-text-muted">—</span>
          <BaseBadge v-else-if="priceText(row) === null" tone="amber" :icon="AlertTriangle">Sem preço</BaseBadge>
          <span v-else class="tabular-nums text-text">{{ priceText(row) }}</span>
        </template>
        <template #cell-actions="{ row }">
          <BaseIconButton :icon="Trash2" :label="`Remover ${row.item.name} da lista`" hover-tone="brand" @click="emit('remove', row.item.id)" />
        </template>

        <!-- Phone: one card per item (Purchasing 15 §9.5) -->
        <template #card="{ row }">
          <div class="flex flex-col gap-1.5 p-4">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="truncate font-semibold text-text" :title="row.item.name">{{ row.item.name }}</p>
                <p class="mt-0.5 text-xs text-text-muted">{{ listItemMeta(row) }}</p>
              </div>
              <BaseIconButton
                v-if="removable"
                :icon="Trash2"
                :label="`Remover ${row.item.name} da lista`"
                hover-tone="brand"
                @click="emit('remove', row.item.id)"
              />
            </div>
            <BaseBadge v-if="listProblemLabel(row)" tone="amber" :icon="AlertTriangle" class="self-start whitespace-normal">{{
              listProblemLabel(row)
            }}</BaseBadge>
            <p v-if="errors[row.item.id]" class="text-xs text-danger-text" role="alert">{{ errors[row.item.id] }}</p>
            <p class="text-sm text-text">
              {{ listSupplierText(row).name }}<span v-if="listSupplierText(row).detail" class="text-text-muted"> · {{ listSupplierText(row).detail }}</span>
            </p>
            <p class="text-sm text-text-muted">Última compra: {{ lastText(row) }}<span v-if="pendingPrice(row)"> (preço)</span></p>
            <p class="text-sm text-text-muted">
              Referência:
              <span v-if="row.problem === 'item_inactive'">—</span>
              <BaseBadge v-else-if="priceText(row) === null" tone="amber" :icon="AlertTriangle">Sem preço</BaseBadge>
              <span v-else class="tabular-nums text-text">{{ priceText(row) }}</span>
            </p>
          </div>
        </template>

        <template #empty>
          <BaseEmptyState :icon="List" title="Nenhum insumo na lista" description="Busque os insumos que você compra sempre para incluir na lista." as="h3" />
        </template>
      </BaseTable>
    </div>

    <footer class="flex flex-col gap-1 text-xs text-text-muted sm:flex-row sm:items-center sm:justify-between">
      <span>{{ items.length }} {{ itemsNoun(items.length) }}</span>
      <span class="flex items-center gap-1.5"><Info class="size-3.5 shrink-0" aria-hidden="true" />{{ LIST_QUANTITY_HINT }}</span>
    </footer>
  </section>
</template>
