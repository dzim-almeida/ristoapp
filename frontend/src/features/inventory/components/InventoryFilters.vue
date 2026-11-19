<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RESALE_OPTIONS, SEARCH_MAX, SEMI_PREPARED_CATEGORY_NAME } from '../constants'
import type { CategoryOption, ItemKind, ItemStatusFilter, ResaleFilter, StockLevelFilter } from '../types'
import { itemsNoun } from '../utils'
import { LEVEL_OPTIONS, STATUS_OPTIONS } from './stock-level-presentation'

const { categoryId, status, level, resale = null, kind = null, categories, total } = defineProps<{
  categoryId: string | null
  status: ItemStatusFilter
  level: StockLevelFilter | null
  /** null = resale and the others (Inventory 25). */
  resale?: ResaleFilter | null
  /** The view of the page: the semi-prepared items live in one category (review R2). */
  kind?: ItemKind | null
  /** Active categories by name (GET /categories/options). */
  categories: CategoryOption[]
  /** meta.total_items; null while the first page loads. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:status': [status: ItemStatusFilter]
  'update:level': [level: StockLevelFilter | null]
  'update:resale': [resale: ResaleFilter | null]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories
    .filter((category) => kind !== 'semi_prepared' || category.name === SEMI_PREPARED_CATEGORY_NAME)
    .map((category) => ({ value: category.id, label: category.name })),
])
</script>

<template>
  <div class="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
    <!-- Same toolbar as the team list (decision 26): search with its X, selects that apply at
         once and stand out while in use (revision 3), and the count at the right -->
    <div class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center xl:max-w-[900px] xl:flex-1">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar por nome ou SKU..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-64 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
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
    </div>
    <!-- Screen readers hear how many items the filters found -->
    <p data-part="count" class="text-xs text-text-muted xl:text-right" aria-live="polite">
      <template v-if="total !== null">Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ itemsNoun(total) }}</template>
    </p>
  </div>
</template>
