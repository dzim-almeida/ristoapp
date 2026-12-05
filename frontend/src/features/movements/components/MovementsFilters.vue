<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDateRangePicker, BaseFilterBar, BaseInput, BaseSelect, type DateRange, type SelectOption } from '@/shared/components'

import { DEFAULT_PERIOD, ORIGIN_OPTIONS, PANEL_PERIOD_OPTION, PERIOD_OPTIONS, SEARCH_MAX, TYPE_OPTIONS } from '../constants'
import type { CategoryOption, MovementOrigin, MovementTypeFilter, PeriodPreset } from '../types'
import PanelPeriodNotice from './PanelPeriodNotice.vue'

const { type, origin, categoryId, period, range, maxDay, categories } = defineProps<{
  type: MovementTypeFilter | null
  /** "Produção": lines of production orders only (production decision 27). */
  origin: MovementOrigin | null
  categoryId: string | null
  period: PeriodPreset
  /** Days of "Personalizado" (YYYY-MM-DD), or the instants of "painel" (ISO 8601). */
  range: DateRange
  /** Last day of the calendar: today. */
  maxDay: string
  categories: CategoryOption[]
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
// "Período do painel" only while the URL holds it (Transactions 21 D2)
const periodOptions = computed<SelectOption[]>(() => (period === 'painel' ? [...PERIOD_OPTIONS, PANEL_PERIOD_OPTION] : PERIOD_OPTIONS))
</script>

<template>
  <div class="flex flex-col gap-4">
    <BaseFilterBar>
      <!-- Same toolbar as the stock overview (decision 31): search with its X, selects that apply
           at once and stand out while in use (the count is in the table footer, UI 15) -->
      <template #search>
        <BaseInput
          v-model="searchText"
          type="search"
          :leading-icon="Search"
          :maxlength="SEARCH_MAX"
          placeholder="Buscar por insumo, código ou usuário…"
          aria-label="Pesquisar movimentações"
          clearable
          clear-label="Limpar busca"
          @keydown.enter.prevent="emit('applySearch')"
          @clear="emit('applySearch')"
        />
      </template>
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
        label="Período (data do fato)"
        :highlighted="period !== DEFAULT_PERIOD"
        class="md:w-44"
        @update:model-value="emit('update:period', ($event ?? DEFAULT_PERIOD) as PeriodPreset)"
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
    <PanelPeriodNotice
      v-if="period === 'painel' && range.start && range.end"
      :from="range.start"
      :to="range.end"
      @clear="emit('update:period', DEFAULT_PERIOD)"
    />
  </div>
</template>
