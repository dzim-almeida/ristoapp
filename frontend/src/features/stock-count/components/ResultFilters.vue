<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { DIVERGENCE_OPTIONS, SEARCH_MAX } from '../constants'
import type { Divergence, GroupProgress, ResultFilters } from '../types'
import FiltersPanel from './FiltersPanel.vue'

const { filters, groups, isAdmin, byCard = false } = defineProps<{
  filters: ResultFilters
  /** The frozen groups of the execution. */
  groups: Pick<GroupProgress, 'id' | 'name'>[]
  /** "Sem custo" is a filter of the admin only (§8). */
  isAdmin: boolean
  /** The count has cards (Stock-Count 49 on): the groups are its cards, filtered as such (Stock-Count 58 §8.2). */
  byCard?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })
const emit = defineEmits<{ change: [change: Partial<ResultFilters>]; clear: [] }>()

const groupOptions = computed<SelectOption[]>(() => [{ value: null, label: byCard ? 'Todos os cartões' : 'Todos os grupos' }, ...groups.map((group) => ({ value: group.id, label: group.name }))])
const divergenceOptions = computed<SelectOption[]>(() =>
  DIVERGENCE_OPTIONS.filter((option) => isAdmin || !option.adminOnly).map((option) => ({ value: option.value, label: option.label })),
)

// Off their default: the count on the "Filtros" button of the phone (Stock-Count 13)
const activeCount = computed(() => (filters.groupId !== null ? 1 : 0) + (filters.divergence !== 'all' ? 1 : 0))
</script>

<template>
  <FiltersPanel :active-count="activeCount" @clear="emit('clear')">
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar por nome ou código..."
        aria-label="Buscar insumos do resultado"
        clearable
        clear-label="Limpar busca"
      />
    </template>
    <BaseSelect
      v-if="groups.length > 0"
      :model-value="filters.groupId"
      :options="groupOptions"
      :label="byCard ? 'Filtrar por cartão' : 'Filtrar por grupo'"
      :highlighted="filters.groupId !== null"
      class="md:w-48"
      @update:model-value="emit('change', { groupId: $event as string | null })"
    />
    <BaseSelect
      :model-value="filters.divergence"
      :options="divergenceOptions"
      label="Filtrar por divergência"
      :highlighted="filters.divergence !== 'all'"
      class="md:w-52"
      @update:model-value="emit('change', { divergence: ($event ?? 'all') as Divergence })"
    />
  </FiltersPanel>
</template>
