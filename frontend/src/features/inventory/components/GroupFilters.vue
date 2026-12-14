<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { GROUP_NAME_MAX } from '../schemas/group.schema'
import type { GroupCmvFilter } from '../types'

const { cmv = 'all' } = defineProps<{
  /** The "CMV" filter (Inventory 51 §8.1). */
  cmv?: GroupCmvFilter
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:cmv': [cmv: GroupCmvFilter]
}>()

const CMV_OPTIONS: SelectOption[] = [
  { value: 'all', label: 'Todos' },
  { value: 'yes', label: 'Conta no CMV' },
  { value: 'no', label: 'Fora do CMV' },
]
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="GROUP_NAME_MAX"
        placeholder="Buscar grupo..."
        aria-label="Buscar grupo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="cmv"
      :options="CMV_OPTIONS"
      label="Filtrar por CMV"
      :highlighted="cmv !== 'all'"
      class="md:w-44"
      @update:model-value="emit('update:cmv', $event as GroupCmvFilter)"
    />
  </BaseFilterBar>
</template>
