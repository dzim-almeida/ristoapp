<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RECIPE_CATEGORY_NAME_MAX } from '../schemas/category.schema'
import type { RecipeCategoryFilters } from '../types'
import { categoriesNoun } from '../utils'

const { status, total } = defineProps<{
  status: RecipeCategoryFilters['status']
  /** meta.total_items; null while the first page loads. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: RecipeCategoryFilters['status']]
}>()

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os status' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
]
</script>

<template>
  <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
    <div class="flex flex-col gap-3 md:max-w-[640px] md:flex-1 md:flex-row md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="RECIPE_CATEGORY_NAME_MAX"
        placeholder="Buscar categoria..."
        aria-label="Buscar categoria"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-0 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por status"
        :highlighted="status !== null"
        class="md:w-44"
        @update:model-value="emit('update:status', $event as RecipeCategoryFilters['status'])"
      />
    </div>
    <!-- Screen readers hear how many categories the filters found -->
    <p data-part="count" class="text-xs text-text-muted md:text-right" aria-live="polite">
      <template v-if="total !== null">Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ categoriesNoun(total) }}</template>
    </p>
  </div>
</template>
