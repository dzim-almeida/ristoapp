<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RECIPE_SEARCH_MAX } from '../constants'
import type { Health, RecipeCategoryOption, RecipesFilters, RecipeType } from '../types'
import { recipesNoun } from '../utils'
import { HEALTH_OPTIONS } from './health-presentation'

const { categoryId, type, status, health, categories, showHealth, total } = defineProps<{
  categoryId: string | null
  type: RecipeType | null
  status: RecipesFilters['status']
  health: Health | null
  /** Active categories by name (GET /categories/options). */
  categories: RecipeCategoryOption[]
  /** The API refuses the health filter to the cook (D3). */
  showHealth: boolean
  /** meta.total_items; null while the first page loads or after an error. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:type': [type: RecipeType | null]
  'update:status': [status: RecipesFilters['status']]
  'update:health': [health: Health | null]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])

const TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'final_dish', label: 'Prato Final' },
  { value: 'sub_recipe', label: 'Sub-receita' },
]

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os status' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
]
</script>

<template>
  <!-- The toolbar of the stock overview (manual test 2026-10-26): search with its X, the selects of
       decision 27 (they apply at once and stand out while in use) and the count at the right, on
       one line. The four selects of the admin leave the search too narrow even at 1440 px: there
       the search takes the first line and the selects and the count the second -->
  <div data-part="toolbar" class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center">
    <BaseInput
      v-model="searchText"
      type="search"
      :leading-icon="Search"
      :maxlength="RECIPE_SEARCH_MAX"
      placeholder="Pesquisar receita, categoria ou ingrediente..."
      aria-label="Pesquisar receita, categoria ou ingrediente"
      clearable
      clear-label="Limpar busca"
      :class="['md:min-w-64 md:flex-1', showHealth && 'md:basis-full']"
      @keydown.enter.prevent="emit('applySearch')"
      @clear="emit('applySearch')"
    />
    <BaseSelect
      :model-value="categoryId"
      :options="categoryOptions"
      label="Filtrar por categoria"
      :highlighted="categoryId !== null"
      class="md:w-48 md:shrink-0"
      @update:model-value="emit('update:categoryId', $event)"
    />
    <BaseSelect
      :model-value="type"
      :options="TYPE_OPTIONS"
      label="Filtrar por tipo"
      :highlighted="type !== null"
      class="md:w-40 md:shrink-0"
      @update:model-value="emit('update:type', $event as RecipeType | null)"
    />
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por status"
      :highlighted="status !== null"
      class="md:w-44 md:shrink-0"
      @update:model-value="emit('update:status', $event as RecipesFilters['status'])"
    />
    <BaseSelect
      v-if="showHealth"
      :model-value="health"
      :options="HEALTH_OPTIONS"
      label="Filtrar por saúde financeira"
      :highlighted="health !== null"
      class="md:w-52 md:shrink-0"
      @update:model-value="emit('update:health', $event as Health | null)"
    />
    <!-- Screen readers hear how many recipes the filters found -->
    <p data-part="count" class="shrink-0 text-xs text-text-muted md:ml-auto" aria-live="polite">
      <template v-if="total !== null">Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ recipesNoun(total) }}</template>
    </p>
  </div>
</template>
