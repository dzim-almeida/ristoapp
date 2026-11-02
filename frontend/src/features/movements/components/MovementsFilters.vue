<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDateRangePicker, BaseInput, BaseSelect, type DateRange, type SelectOption } from '@/shared/components'

import { ORIGIN_OPTIONS, PERIOD_OPTIONS, SEARCH_MAX, TYPE_OPTIONS } from '../constants'
import type { CategoryOption, MovementOrigin, MovementTypeFilter, PeriodPreset } from '../types'
import { movementsNoun } from '../utils'

const { type, origin, categoryId, period, range, maxDay, categories, total } = defineProps<{
  type: MovementTypeFilter | null
  /** "Produção": lines of production orders only (production decision 27). */
  origin: MovementOrigin | null
  categoryId: string | null
  period: PeriodPreset
  /** Days of "Personalizado" (YYYY-MM-DD). */
  range: DateRange
  /** Last day of the calendar: today. */
  maxDay: string
  categories: CategoryOption[]
  /** meta.total_items; null while the first page loads. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:type': [type: MovementTypeFilter | null]
  'update:origin': [origin: MovementOrigin | null]
  'update:categoryId': [categoryId: string | null]
  'update:period': [period: PeriodPreset]
  'update:range': [range: DateRange]
}>()

const categoryOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as categorias' },
  ...categories.map((category) => ({ value: category.id, label: category.name })),
])
const periodOptions: SelectOption[] = PERIOD_OPTIONS
</script>

<template>
  <div class="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
    <!-- Same toolbar as the stock overview (decision 31): search with its X, selects that apply
         at once and stand out while in use, and the count at the right -->
    <div class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center xl:flex-1">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Pesquisar por item, código ou usuário..."
        aria-label="Pesquisar movimentações"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-64 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="type"
        :options="TYPE_OPTIONS"
        label="Filtrar por tipo"
        :highlighted="type !== null"
        class="md:w-44"
        @update:model-value="emit('update:type', $event as MovementTypeFilter | null)"
      />
      <BaseSelect
        :model-value="origin"
        :options="ORIGIN_OPTIONS"
        label="Filtrar por origem"
        :highlighted="origin !== null"
        class="md:w-44"
        @update:model-value="emit('update:origin', $event as MovementOrigin | null)"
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
        :highlighted="period !== 'hoje'"
        class="md:w-44"
        @update:model-value="emit('update:period', ($event ?? 'hoje') as PeriodPreset)"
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
    <!-- Screen readers hear how many movements the filters found -->
    <p data-part="count" class="text-xs text-text-muted xl:text-right" aria-live="polite">
      <template v-if="total !== null">
        Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ movementsNoun(total) }}
      </template>
    </p>
  </div>
</template>
