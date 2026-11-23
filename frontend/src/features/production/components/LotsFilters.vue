<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { LOT_SEARCH_MAX } from '../constants'
import type { ItemCategoryOption, LotsFilters, LotStatus } from '../types'
import { LOT_STATUS_OPTIONS } from './lot-presentation'

const { status, categoryId, categories } = defineProps<{
  status: LotsFilters['status']
  categoryId: string | null
  categories: ItemCategoryOption[]
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: LotStatus | null]
  'update:categoryId': [categoryId: string | null]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])
</script>

<template>
  <BaseFilterBar>
    <!-- Decision 85: "Buscar por insumo ou lote" in place of the Figma's "nome ou e-mail" -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="LOT_SEARCH_MAX"
        placeholder="Buscar por insumo ou lote..."
        aria-label="Buscar por insumo ou lote"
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
      class="md:w-52"
      @update:model-value="emit('update:categoryId', $event)"
    />
    <BaseSelect
      :model-value="status"
      :options="LOT_STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-48"
      @update:model-value="emit('update:status', $event as LotStatus | null)"
    />
  </BaseFilterBar>
</template>
