<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { LOT_SEARCH_MAX } from '../constants'
import type { SeparationStatus } from '../types'

const { status } = defineProps<{
  status: SeparationStatus | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{ applySearch: []; 'update:status': [status: SeparationStatus | null] }>()

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'valid', label: 'Válidos' },
  { value: 'expiring', label: 'Vencem em breve' },
  { value: 'expired', label: 'Vencidos' },
  { value: 'unlotted', label: 'Sem lote' },
]
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="LOT_SEARCH_MAX"
        placeholder="Buscar por insumo ou lote..."
        aria-label="Buscar por insumo ou lote"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-48"
      @update:model-value="emit('update:status', $event as SeparationStatus | null)"
    />
  </BaseFilterBar>
</template>
