<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { FREQUENCY_OPTIONS, ROUTINE_SITUATION_OPTIONS, SEARCH_MAX } from '../constants'
import type { Frequency, GroupOption, Responsible, RoutinesFilters, RoutineSituation } from '../types'
import FiltersPanel from './FiltersPanel.vue'

const {
  filters,
  groups,
  responsibles = null,
  disabled = false,
} = defineProps<{
  filters: RoutinesFilters
  groups: GroupOption[]
  /** null: no "Responsável" select (the stockist, D8). */
  responsibles?: Responsible[] | null
  /** While the first load runs (frame 9). */
  disabled?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })
const emit = defineEmits<{ applySearch: []; change: [change: Partial<RoutinesFilters>]; clear: [] }>()

const groupOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todos os grupos' },
  ...groups.map((group) => ({ value: group.id, label: group.name })),
])
const responsibleOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Responsável' },
  ...(responsibles ?? []).map((person) => ({ value: person.id, label: person.name })),
])

// Off their default: the count on the "Filtros" button of the phone (Stock-Count 13)
const activeCount = computed(() => [filters.groupId, filters.frequency, filters.responsibleId, filters.situation].filter((value) => value !== null).length)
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
        placeholder="Buscar por rotina, grupo ou insumo..."
        aria-label="Buscar por rotina, grupo ou insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="filters.groupId"
      :options="groupOptions"
      label="Filtrar por grupo"
      :highlighted="filters.groupId !== null"
      :disabled="disabled"
      class="md:w-48"
      @update:model-value="emit('change', { groupId: $event as string | null })"
    />
    <BaseSelect
      :model-value="filters.frequency"
      :options="FREQUENCY_OPTIONS"
      label="Filtrar por frequência"
      :highlighted="filters.frequency !== null"
      :disabled="disabled"
      class="md:w-40"
      @update:model-value="emit('change', { frequency: $event as Frequency | null })"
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
      :model-value="filters.situation"
      :options="ROUTINE_SITUATION_OPTIONS"
      label="Filtrar por situação"
      :highlighted="filters.situation !== null"
      :disabled="disabled"
      class="md:w-44"
      @update:model-value="emit('change', { situation: $event as RoutineSituation | null })"
    />
  </FiltersPanel>
</template>
