<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDateRangePicker, BaseInput, BaseSelect, type DateRange, type SelectOption } from '@/shared/components'

import { ORDER_SEARCH_MAX, PERIOD_OPTIONS } from '../constants'
import type { CategoryOption, OrderStatus, PeriodPreset } from '../types'
import { STATUS_OPTIONS } from './order-status-presentation'

const { status, categoryId, period, range, maxDay, categories, total } = defineProps<{
  status: OrderStatus | null
  categoryId: string | null
  /** Period of the opening; "todos" by default. */
  period: PeriodPreset
  /** Days of "Personalizado" (YYYY-MM-DD). */
  range: DateRange
  /** Last day of the calendar: today. */
  maxDay: string
  categories: CategoryOption[]
  /** meta.total_items; null while the first page loads or after an error. */
  total: number | null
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
  <!-- The movements toolbar: search with its X, selects applied at once and highlighted while in
       use, the calendar of "Personalizado" and the count at the right -->
  <div data-part="toolbar" class="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
    <div class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center xl:flex-1">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="ORDER_SEARCH_MAX"
        placeholder="Pesquisar preparo ou código..."
        aria-label="Pesquisar preparo ou código"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-64 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="status"
        :options="statusOptions"
        label="Filtrar por status"
        :highlighted="status !== null"
        class="md:w-44"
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
    </div>
    <!-- Screen readers hear how many orders the filters found -->
    <p data-part="count" class="shrink-0 text-xs text-text-muted xl:text-right" aria-live="polite">
      <template v-if="total !== null">
        Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ total === 1 ? 'ordem' : 'ordens' }}
      </template>
    </p>
  </div>
</template>
