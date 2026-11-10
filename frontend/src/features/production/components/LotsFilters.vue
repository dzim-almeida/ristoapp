<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { LOT_SEARCH_MAX } from '../constants'
import type { ItemCategoryOption, LotsFilters, LotStatus } from '../types'
import { LOT_STATUS_OPTIONS } from './lot-presentation'

const { status, categoryId, categories, total } = defineProps<{
  status: LotsFilters['status']
  categoryId: string | null
  categories: ItemCategoryOption[]
  /** meta.total_items; null while the first page loads. */
  total: number | null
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
  <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
    <div class="flex flex-col gap-3 md:flex-row md:items-center lg:max-w-[760px] lg:flex-1">
      <!-- Decision 85: "Buscar por insumo ou lote" in place of the Figma's "nome ou e-mail" -->
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="LOT_SEARCH_MAX"
        placeholder="Buscar por insumo ou lote..."
        aria-label="Buscar por insumo ou lote"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-0 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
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
    </div>
    <p data-part="count" class="text-xs text-text-muted lg:text-right" aria-live="polite">
      <template v-if="total !== null">
        Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ total === 1 ? 'lote' : 'lotes' }}
      </template>
    </p>
  </div>
</template>
