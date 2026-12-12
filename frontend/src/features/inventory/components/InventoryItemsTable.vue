<script setup lang="ts">
import { Tag } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { AVERAGE_COST_LABEL } from '../constants'
import { ITEM_DETAIL_ROUTE_NAME } from '../route'
import type { ItemAction, ItemCookEntry, ItemListEntry } from '../types'
import { categoryLabel, formatQuantity, formatUnitCost } from '../utils'
import CountedAgo from './CountedAgo.vue'
import ItemActionsMenu from './ItemActionsMenu.vue'
import StockLevelBadge from './StockLevelBadge.vue'

const {
  items,
  cook = false,
  showValues,
  canEdit,
  loading = false,
  busy = false,
  actionsDisabled = false,
  error = null,
  hasFilters = false,
  semiPreparedView = false,
} = defineProps<{
  /** Admin and stockist rows, or the cook's (name, unit, group, category and kind; Inventory 41, 49 D7). */
  items: ItemListEntry[] | ItemCookEntry[]
  /** The cook's view: no stock, level, values nor row actions (Inventory 41 §10.1). */
  cook?: boolean
  /** Value column: hidden from cooks (decision 16). */
  showValues: boolean
  /** Status actions in the row menu; "Ver detalhes" is there for every role (Inventory 08 §9.8). */
  canEdit: boolean
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** The kind selector shows the semi-prepared items: they come from recipes only (decision 38). */
  semiPreparedView?: boolean
}>()

const emit = defineEmits<{
  request: [action: ItemAction, item: ItemListEntry]
  clearFilters: []
  retry: []
}>()

const cookColumns: TableColumn[] = [
  { key: 'name', label: 'Insumo', sticky: true },
  { key: 'unit', label: 'Unidade' },
  { key: 'group', label: 'Grupo', class: 'hidden sm:table-cell' },
  { key: 'category', label: 'Categoria', class: 'hidden sm:table-cell' },
]

// One typed table per view: the admin's rows and the cook's rows never share a slot type
const adminRows = computed(() => items as ItemListEntry[])
const cookRows = computed(() => items as ItemCookEntry[])

const columns = computed<TableColumn[]>(() => [
  // Phone: the code and the category leave the row; the item name stays while the table scrolls (audit ENH-001)
  { key: 'sku', label: 'Código', class: 'hidden sm:table-cell' },
  { key: 'name', label: 'Insumo', sticky: true },
  { key: 'group', label: 'Grupo', class: 'hidden sm:table-cell' },
  { key: 'category', label: 'Categoria', class: 'hidden sm:table-cell' },
  { key: 'stock', label: 'Saldo', align: 'end' },
  { key: 'minStock', label: 'Mínimo', align: 'end' },
  ...(showValues ? [{ key: 'value', label: 'Valor em estoque', align: 'end' } satisfies TableColumn] : []),
  { key: 'level', label: 'Nível' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

// Out of stock and critical show the balance in red, as the Figma critical row
// An inactive item keeps no color, as an inactive member (revision 3): no red balance
const isAlarming = (item: ItemListEntry) =>
  item.is_active && (item.stock_level === 'out_of_stock' || item.stock_level === 'critical')
const strongText = (item: ItemListEntry) => (item.is_active ? 'text-text' : 'text-text-body')
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      v-if="!cook"
      :columns="columns"
      :rows="adminRows"
      :row-key="(item: ItemListEntry) => item.id"
      caption="Insumos"
      :loading="loading || busy"
      :row-muted="(item: ItemListEntry) => !item.is_active"
    >
      <template #cell-sku="{ row }">
        <span class="font-mono text-2xs whitespace-nowrap text-text-muted">{{ row.sku ?? '—' }}</span>
      </template>
      <template #cell-name="{ row }">
        <!-- Long names are cut (full text in the title): they would widen the whole table -->
        <p class="flex max-w-36 min-w-0 items-center gap-2">
          <RouterLink
            :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: row.id } }"
            class="truncate font-semibold hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :class="row.is_active ? 'text-text' : 'text-text-body'"
            :title="row.name"
          >
            {{ row.name }}
          </RouterLink>
          <BaseBadge v-if="row.is_resale" tone="info" size="sm" data-part="resale">Revenda</BaseBadge>
          <BaseBadge v-if="!row.is_active" size="sm">Inativo</BaseBadge>
        </p>
      </template>
      <template #cell-group="{ row }">
        <span class="block max-w-32 truncate text-sm text-text-body" :title="row.group.name">{{ row.group.name }}</span>
      </template>
      <template #cell-category="{ row }">
        <!-- The kind in place of its category "Semi-preparados", as plain text like any category
             (manual test 2026-10-26) -->
        <span v-if="row.kind === 'semi_prepared'" class="flex max-w-32 items-center gap-1.5 text-sm text-text-body">
          <Tag class="size-3.5 shrink-0" aria-hidden="true" />
          <span class="truncate">Produzido</span>
        </span>
        <!-- No category (optional since Inventory 47) and an inactive one are muted (Inventory 49 D5) -->
        <span
          v-else
          class="flex max-w-32 items-center gap-1.5 text-sm"
          :class="row.category?.is_active ? 'text-text-body' : 'text-text-muted'"
          :title="row.category && !row.category.is_active ? 'Categoria inativa' : undefined"
        >
          <Tag class="size-3.5 shrink-0" aria-hidden="true" />
          <span class="truncate" :title="row.category?.is_active ? row.category.name : undefined">{{ categoryLabel(row.category) }}</span>
        </span>
      </template>
      <template #cell-stock="{ row }">
        <!-- "contado há X dias" under the balance (Inventory 32 §11.1, I01) -->
        <span class="flex flex-col items-end gap-0.5">
          <span data-part="stock" class="font-semibold whitespace-nowrap tabular-nums" :class="isAlarming(row) ? 'text-danger' : strongText(row)">
            {{ formatQuantity(row.stock, row.unit) }}
          </span>
          <CountedAgo :at="row.last_counted_at" class="min-w-14" />
        </span>
      </template>
      <template #cell-minStock="{ row }">
        <span class="whitespace-nowrap text-text-muted tabular-nums">{{ row.min_stock === null ? '—' : formatQuantity(row.min_stock, row.unit) }}</span>
      </template>
      <template #cell-value="{ row }">
        <!-- The cost goes under the value, not under the name (decision 21); it may wrap after
             the label, so the table fits 960 px with the sidebar open (1280 px screen) -->
        <span class="flex flex-col items-end gap-0.5">
          <span class="font-semibold whitespace-nowrap tabular-nums" :class="strongText(row)">{{ formatMoney(row.stock_value) }}</span>
          <span v-if="row.average_cost !== null" data-part="cost" class="text-right text-2xs text-text-muted uppercase">
            <span class="whitespace-nowrap">{{ AVERAGE_COST_LABEL }}:</span> <span class="whitespace-nowrap">{{ formatUnitCost(row.average_cost, row.unit) }}</span>
          </span>
        </span>
      </template>
      <template #cell-level="{ row }">
        <StockLevelBadge :level="row.stock_level" :muted="!row.is_active" />
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <ItemActionsMenu
            :item="row"
            :can-edit="canEdit"
            :disabled="actionsDisabled"
            @request="(action, item) => emit('request', action, item)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os insumos" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhum insumo encontrado" description="Ajuste a busca ou os filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="semiPreparedView"
          title="Nenhum insumo produzido"
          description="Os insumos produzidos são criados pelas produções das fichas técnicas."
          as="h3"
        />
        <BaseEmptyState
          v-else
          title="Nenhum insumo cadastrado"
          description="Os insumos cadastrados aparecem aqui com saldo, valor e nível de estoque."
          as="h3"
        >
          <template #actions>
            <slot name="empty-actions" />
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
    <BaseTable
      v-else
      :columns="cookColumns"
      :rows="cookRows"
      :row-key="(item: ItemCookEntry) => item.id"
      caption="Insumos"
      :loading="loading || busy"
      :row-muted="(item: ItemCookEntry) => !item.is_active"
    >
      <template #cell-name="{ row }">
        <p class="flex max-w-36 min-w-0 items-center gap-2">
          <RouterLink
            :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: row.id } }"
            class="truncate font-semibold hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :class="row.is_active ? 'text-text' : 'text-text-body'"
            :title="row.name"
          >
            {{ row.name }}
          </RouterLink>
          <BaseBadge v-if="row.is_resale" tone="info" size="sm" data-part="resale">Revenda</BaseBadge>
          <BaseBadge v-if="!row.is_active" size="sm">Inativo</BaseBadge>
        </p>
      </template>
      <template #cell-unit="{ row }">
        <span class="whitespace-nowrap text-text-body">{{ row.unit }}</span>
      </template>
      <template #cell-group="{ row }">
        <span class="block max-w-32 truncate text-sm text-text-body" :title="row.group.name">{{ row.group.name }}</span>
      </template>
      <template #cell-category="{ row }">
        <span v-if="row.kind === 'semi_prepared'" class="flex max-w-32 items-center gap-1.5 text-sm text-text-body">
          <Tag class="size-3.5 shrink-0" aria-hidden="true" />
          <span class="truncate">Produzido</span>
        </span>
        <span v-else class="flex max-w-32 items-center gap-1.5 text-sm" :class="row.category ? 'text-text-body' : 'text-text-muted'">
          <Tag class="size-3.5 shrink-0" aria-hidden="true" />
          <span class="truncate" :title="row.category?.name">{{ row.category?.name ?? 'Sem categoria' }}</span>
        </span>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar os insumos" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhum insumo encontrado" description="Ajuste a busca ou os filtros." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="semiPreparedView"
          title="Nenhum insumo produzido"
          description="Os insumos produzidos são criados pelas produções das fichas técnicas."
          as="h3"
        />
        <BaseEmptyState
          v-else
          title="Nenhum insumo cadastrado"
          description="Os insumos cadastrados aparecem aqui com saldo, valor e nível de estoque."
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
