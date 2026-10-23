<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RECIPE_SEARCH_MAX } from '../constants'
import type { Health, RecipeCategoryOption, RecipesFilters, RecipeType } from '../types'
import { HEALTH_OPTIONS } from './health-presentation'

const { categoryId, type, status, health, categories, showHealth } = defineProps<{
  categoryId: string | null
  type: RecipeType | null
  status: RecipesFilters['status']
  health: Health | null
  /** Active categories by name (GET /categories/options). */
  categories: RecipeCategoryOption[]
  /** The API refuses the health filter to the cook (D3). */
  showHealth: boolean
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
  <!-- The search of the Figma (398:1614) with its X, and the selects of decision 27 in place of
       "Filtros Avançados" and the calendar: they apply at once and stand out while in use. Four
       selects and the search do not fit one line of 960 px: the search keeps the whole line, as
       wide as in the Figma, and the selects share the next one. No count here: it sits in the
       header of the table card (D1) -->
  <div class="flex flex-col gap-3">
    <BaseInput
      v-model="searchText"
      type="search"
      :leading-icon="Search"
      :maxlength="RECIPE_SEARCH_MAX"
      placeholder="Pesquisar receita, categoria ou ingrediente..."
      aria-label="Pesquisar receita, categoria ou ingrediente"
      clearable
      clear-label="Limpar busca"
      @keydown.enter.prevent="emit('applySearch')"
      @clear="emit('applySearch')"
    />
    <div data-part="selects" :class="['grid grid-cols-1 gap-3 sm:grid-cols-2', showHealth ? 'lg:grid-cols-4' : 'lg:grid-cols-3']">
      <BaseSelect
        :model-value="categoryId"
        :options="categoryOptions"
        label="Filtrar por categoria"
        :highlighted="categoryId !== null"
        @update:model-value="emit('update:categoryId', $event)"
      />
      <BaseSelect
        :model-value="type"
        :options="TYPE_OPTIONS"
        label="Filtrar por tipo"
        :highlighted="type !== null"
        @update:model-value="emit('update:type', $event as RecipeType | null)"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por status"
        :highlighted="status !== null"
        @update:model-value="emit('update:status', $event as RecipesFilters['status'])"
      />
      <BaseSelect
        v-if="showHealth"
        :model-value="health"
        :options="HEALTH_OPTIONS"
        label="Filtrar por saúde financeira"
        :highlighted="health !== null"
        @update:model-value="emit('update:health', $event as Health | null)"
      />
    </div>
  </div>
</template>
