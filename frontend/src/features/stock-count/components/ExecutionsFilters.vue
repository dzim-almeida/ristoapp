<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { EXECUTION_STATUS_OPTIONS, ORIGIN_OPTIONS, PERIOD_OPTIONS, SEARCH_MAX } from '../constants'
import type { ExecutionOriginFilter, ExecutionsFilters, ExecutionStatusFilter, PeriodPreset, Responsible } from '../types'
import FiltersPanel from './FiltersPanel.vue'

const {
  filters,
  responsibles = null,
  disabled = false,
} = defineProps<{
  filters: ExecutionsFilters
  /** null: no "Responsável" select (the stockist, D8). */
  responsibles?: Responsible[] | null
  disabled?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })
const emit = defineEmits<{ applySearch: []; change: [change: Partial<ExecutionsFilters>]; clear: [] }>()

const responsibleOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Responsável' },
  ...(responsibles ?? []).map((person) => ({ value: person.id, label: person.name })),
])

// Off their default: the count on the "Filtros" button of the phone (Stock-Count 13)
const activeCount = computed(() => [filters.origin, filters.responsibleId, filters.status, filters.period].filter((value) => value !== null).length)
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
        placeholder="Buscar por código, rotina, grupo ou insumo..."
        aria-label="Buscar por código, rotina, grupo ou insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="filters.origin"
      :options="ORIGIN_OPTIONS"
      label="Filtrar por origem"
      :highlighted="filters.origin !== null"
      :disabled="disabled"
      class="md:w-40"
      @update:model-value="emit('change', { origin: $event as ExecutionOriginFilter | null })"
    />
    <BaseSelect
      v-if="responsibles"
      data-part="responsible-filter"
      :model-value="filters.responsibleId"
      :options="responsibleOptions"
      label="Filtrar por responsável"
      :highlighted="filters.responsibleId !== null"
      :disabled="disabled"
      class="md:w-44"
      @update:model-value="emit('change', { responsibleId: $event as string | null })"
    />
    <BaseSelect
      :model-value="filters.status"
      :options="EXECUTION_STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="filters.status !== null"
      :disabled="disabled"
      class="md:w-44"
      @update:model-value="emit('change', { status: $event as ExecutionStatusFilter | null })"
    />
    <BaseSelect
      :model-value="filters.period"
      :options="PERIOD_OPTIONS"
      label="Filtrar por período"
      :highlighted="filters.period !== null"
      :disabled="disabled"
      class="md:w-44"
      @update:model-value="emit('change', { period: $event as PeriodPreset | null })"
    />
  </FiltersPanel>
</template>
