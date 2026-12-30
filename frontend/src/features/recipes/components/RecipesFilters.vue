<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RECIPE_SEARCH_MAX } from '../constants'
import type { HealthFilter, RecipeCategoryOption, RecipesFilters, RecipeType } from '../types'
import { HEALTH_OPTIONS } from './health-presentation'

const { categoryId, type, status, health, categories, showHealth, showType = false } = defineProps<{
  categoryId: string | null
  type: RecipeType | null
  status: RecipesFilters['status']
  health: HealthFilter | null
  /** Active categories by name (GET /categories/options). */
  categories: RecipeCategoryOption[]
  /** The API refuses the health filter to the cook (D3). */
  showHealth: boolean
  /** Only the shared device: in the app the type is the tab (Tech-spec 21 D1, D7). */
  showType?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:type': [type: RecipeType | null]
  'update:status': [status: RecipesFilters['status']]
  'update:health': [health: HealthFilter | null]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])

const TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'final_dish', label: 'Prato' },
  { value: 'sub_recipe', label: 'Preparo' },
]

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
]
</script>

<template>
  <BaseFilterBar data-part="toolbar">
    <!-- The toolbar of the stock overview (manual test 2026-10-26): search with its X, the selects of
         decision 27 (they apply at once and stand out while in use).
         When they do not fit on one line, the search takes the first and the selects the second; the
         count is in the table footer (UI 15) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="RECIPE_SEARCH_MAX"
        placeholder="Pesquisar ficha, categoria ou insumo..."
        aria-label="Pesquisar ficha, categoria ou insumo"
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
    <BaseSelect
      v-if="showType"
      :model-value="type"
      :options="TYPE_OPTIONS"
      label="Filtrar por tipo"
      :highlighted="type !== null"
      class="md:w-40"
      @update:model-value="emit('update:type', $event as RecipeType | null)"
    />
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-48"
      @update:model-value="emit('update:status', $event as RecipesFilters['status'])"
    />
    <BaseSelect
      v-if="showHealth"
      :model-value="health"
      :options="HEALTH_OPTIONS"
      label="Filtrar por saúde financeira"
      :highlighted="health !== null"
      class="md:w-52"
      @update:model-value="emit('update:health', $event as HealthFilter | null)"
    />
  </BaseFilterBar>
</template>
