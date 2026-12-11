<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { GROUP_STATUS_OPTIONS, SEARCH_MAX } from '../constants'
import type { CategoryOption, GroupsFilters, GroupStatusFilter } from '../types'
import FiltersPanel from './FiltersPanel.vue'

const { filters, categories, disabled = false } = defineProps<{
  filters: GroupsFilters
  categories: CategoryOption[]
  disabled?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })
const emit = defineEmits<{ applySearch: []; change: [change: Partial<GroupsFilters>]; clear: [] }>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])

// Off their default: the count on the "Filtros" button of the phone (Stock-Count 13)
const activeCount = computed(() => [filters.categoryId, filters.status].filter((value) => value !== null).length)
</script>

<template>
  <FiltersPanel :active-count="activeCount" @clear="emit('clear')">
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        :disabled="disabled"
        placeholder="Buscar por nome, descrição ou insumo..."
        aria-label="Buscar por nome, descrição ou insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="filters.categoryId"
      :options="categoryOptions"
      label="Filtrar por categoria"
      :highlighted="filters.categoryId !== null"
      :disabled="disabled"
      class="md:w-52"
      @update:model-value="emit('change', { categoryId: $event as string | null })"
    />
    <BaseSelect
      :model-value="filters.status"
      :options="GROUP_STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="filters.status !== null"
      :disabled="disabled"
      class="md:w-48"
      @update:model-value="emit('change', { status: $event as GroupStatusFilter | null })"
    />
  </FiltersPanel>
</template>
