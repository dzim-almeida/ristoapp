<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDateRangePicker, BaseFilterBar, BaseInput, BaseSelect, type DateRange, type SelectOption } from '@/shared/components'

import { ORDER_SEARCH_MAX, PERIOD_OPTIONS } from '../constants'
import type { CategoryOption, OrderStatus, PeriodPreset } from '../types'
import { STATUS_OPTIONS } from './order-status-presentation'

const { status, categoryId, period, range, maxDay, categories } = defineProps<{
  status: OrderStatus | null
  categoryId: string | null
  /** Period of the opening; "todos" by default. */
  period: PeriodPreset
  /** Days of "Personalizado" (YYYY-MM-DD). */
  range: DateRange
  /** Last day of the calendar: today. */
  maxDay: string
  categories: CategoryOption[]
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: OrderStatus | null]
  'update:categoryId': [categoryId: string | null]
  'update:period': [period: PeriodPreset]
  'update:range': [range: DateRange]
}>()

const statusOptions: SelectOption[] = STATUS_OPTIONS
const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])
const periodOptions: SelectOption[] = PERIOD_OPTIONS
</script>

<template>
  <BaseFilterBar data-part="toolbar">
    <!-- The movements toolbar: search with its X, selects applied at once and highlighted while in
         use, the calendar of "Personalizado" (the count is in the table footer, UI 15) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="ORDER_SEARCH_MAX"
        placeholder="Pesquisar preparo ou código..."
        aria-label="Pesquisar preparo ou código"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="status"
      :options="statusOptions"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-48"
      @update:model-value="emit('update:status', $event as OrderStatus | null)"
    />
    <BaseSelect
      :model-value="categoryId"
      :options="categoryOptions"
      label="Filtrar por categoria"
      :highlighted="categoryId !== null"
      class="md:w-48"
      @update:model-value="emit('update:categoryId', $event)"
    />
    <BaseSelect
      :model-value="period"
      :options="periodOptions"
      label="Filtrar por período"
      :highlighted="period !== 'todos'"
      class="md:w-44"
      @update:model-value="emit('update:period', ($event ?? 'todos') as PeriodPreset)"
    />
    <BaseDateRangePicker
      v-if="period === 'personalizado'"
      :model-value="range"
      :max="maxDay"
      label="Período personalizado"
      class="md:w-64"
      @update:model-value="emit('update:range', $event)"
    />
  </BaseFilterBar>
</template>
