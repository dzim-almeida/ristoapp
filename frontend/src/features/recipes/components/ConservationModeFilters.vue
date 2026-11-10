<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { CONSERVATION_MODE_TEXT_MAX, CONSERVATION_MODES_ACTIVE_MAX } from '../schemas/conservation-mode.schema'
import type { ConservationModeFilters } from '../types'

const { status, activeCount } = defineProps<{
  status: ConservationModeFilters['status']
  /** Active modes of the company; null while they load. */
  activeCount: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: ConservationModeFilters['status']]
}>()

const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os status' },
  { value: 'active', label: 'Ativos' },
  { value: 'inactive', label: 'Inativos' },
]
</script>

<template>
  <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
    <div class="flex flex-col gap-3 md:max-w-[640px] md:flex-1 md:flex-row md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="CONSERVATION_MODE_TEXT_MAX"
        placeholder="Buscar modo..."
        aria-label="Buscar modo"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-0 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por status"
        :highlighted="status !== null"
        class="md:w-44"
        @update:model-value="emit('update:status', $event as ConservationModeFilters['status'])"
      />
    </div>
    <!-- The limit of active modes (decision 52) -->
    <p data-part="active-count" class="text-xs text-text-muted md:text-right" aria-live="polite">
      <template v-if="activeCount !== null">
        <strong class="font-bold text-text">{{ activeCount }}</strong> de
        <strong class="font-bold text-text">{{ CONSERVATION_MODES_ACTIVE_MAX }}</strong> modos ativos
      </template>
    </p>
  </div>
</template>
