<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RECIPE_CATEGORY_NAME_MAX } from '../schemas/category.schema'
import type { RecipeCategoryFilters } from '../types'

const { status } = defineProps<{
  status: RecipeCategoryFilters['status']
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: RecipeCategoryFilters['status']]
}>()

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
]
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="RECIPE_CATEGORY_NAME_MAX"
        placeholder="Buscar categoria..."
        aria-label="Buscar categoria"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-48"
      @update:model-value="emit('update:status', $event as RecipeCategoryFilters['status'])"
    />
  </BaseFilterBar>
</template>
