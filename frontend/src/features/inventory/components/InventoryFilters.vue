<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { SEARCH_MAX } from '../constants'
import type { CategoryOption, ItemStatusFilter, StockLevelFilter } from '../types'
import { itemsNoun } from '../utils'
import { LEVEL_OPTIONS, STATUS_OPTIONS } from './stock-level-presentation'

const { categoryId, status, level, categories, total, active } = defineProps<{
  categoryId: string | null
  status: ItemStatusFilter
  level: StockLevelFilter | null
  /** Active categories by name (GET /categories/options). */
  categories: CategoryOption[]
  /** meta.total_items; null while the first page loads. */
  total: number | null
  /** Some filter is on. */
  active: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:status': [status: ItemStatusFilter]
  'update:level': [level: StockLevelFilter | null]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])
</script>

<template>
  <div class="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
    <!-- Same toolbar as the team list (decision 26): search with the "Filtro ativo" badge,
         selects that apply at once and the count at the right -->
    <div class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center xl:max-w-[900px] xl:flex-1 xl:flex-nowrap">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar por nome ou SKU..."
        aria-label="Buscar insumo"
        trailing-space="wide"
        class="md:min-w-64 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
      >
        <template v-if="active" #trailing>
          <BaseBadge tone="brand" size="sm" class="mr-2.5">Filtro ativo</BaseBadge>
        </template>
      </BaseInput>
      <BaseSelect
        :model-value="categoryId"
        :options="categoryOptions"
        label="Filtrar por categoria"
        class="md:w-48"
        @update:model-value="emit('update:categoryId', $event)"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por status"
        class="md:w-32"
        @update:model-value="emit('update:status', ($event ?? 'active') as ItemStatusFilter)"
      />
      <BaseSelect
        :model-value="level"
        :options="LEVEL_OPTIONS"
        label="Filtrar por nível"
        class="md:w-48"
        @update:model-value="emit('update:level', $event as StockLevelFilter | null)"
      />
    </div>
    <!-- Screen readers hear how many items the filters found -->
    <p data-part="count" class="text-xs text-text-muted xl:text-right" aria-live="polite">
      <template v-if="total !== null">Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ itemsNoun(total) }}</template>
    </p>
  </div>
</template>
