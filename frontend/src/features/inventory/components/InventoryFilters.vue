<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseCheckbox, BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RESALE_OPTIONS, SEARCH_MAX, SEMI_PREPARED_CATEGORY_NAME } from '../constants'
import type { CategoryOption, ItemKind, ItemStatusFilter, ResaleFilter, StockLevelFilter } from '../types'
import { LEVEL_OPTIONS, STATUS_OPTIONS } from './stock-level-presentation'

const { categoryId, status, level, resale = null, kind = null, withoutCost = false, categories, showLevel = true } = defineProps<{
  categoryId: string | null
  status: ItemStatusFilter
  level: StockLevelFilter | null
  /** null = resale and the others (Inventory 25). */
  resale?: ResaleFilter | null
  /** The view of the page: the semi-prepared items live in one category (review R2). */
  kind?: ItemKind | null
  /** "Saldo sem custo": only items with a balance and no average cost (Inventory 41). */
  withoutCost?: boolean
  /** Active categories by name (GET /categories/options). */
  categories: CategoryOption[]
  /** The cook sees no level, so no level filter (Inventory 41 §10.1). */
  showLevel?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:status': [status: ItemStatusFilter]
  'update:level': [level: StockLevelFilter | null]
  'update:resale': [resale: ResaleFilter | null]
  'update:withoutCost': [withoutCost: boolean]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories
    .filter((category) => kind !== 'semi_prepared' || category.name === SEMI_PREPARED_CATEGORY_NAME)
    .map((category) => ({ value: category.id, label: category.name })),
])
</script>

<template>
  <BaseFilterBar>
    <!-- Same toolbar as the team list (decision 26): search with its X, selects that apply at
         once and stand out while in use (revision 3); the count is in the table footer (UI 15) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar por nome ou SKU..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="categoryId"
      :options="categoryOptions"
      label="Filtrar por categoria"
      :highlighted="categoryId !== null"
      class="md:w-48"
      @update:model-value="emit('update:categoryId', $event)"
    />
    <!-- The level before the status (review R2): it is what the stock is read by -->
    <BaseSelect
      v-if="showLevel"
      :model-value="level"
      :options="LEVEL_OPTIONS"
      label="Filtrar por nível"
      :highlighted="level !== null"
      class="md:w-48"
      @update:model-value="emit('update:level', $event as StockLevelFilter | null)"
    />
    <!-- After the level; a semi-prepared item is never resale (Inventory 25 §3) -->
    <BaseSelect
      v-if="kind !== 'semi_prepared'"
      :model-value="resale"
      :options="RESALE_OPTIONS"
      label="Filtrar por revenda"
      :highlighted="resale !== null"
      class="md:w-48"
      @update:model-value="emit('update:resale', $event as ResaleFilter | null)"
    />
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por status"
      :highlighted="status !== 'all'"
      class="md:w-44"
      @update:model-value="emit('update:status', ($event ?? 'all') as ItemStatusFilter)"
    />
    <!-- A boolean independent of the level (Inventory 41 D2 and D3): a switch, not a select -->
    <BaseCheckbox
      data-part="without-cost"
      class="shrink-0"
      :model-value="withoutCost"
      @update:model-value="emit('update:withoutCost', $event)"
    >
      Saldo sem custo
    </BaseCheckbox>
  </BaseFilterBar>
</template>
