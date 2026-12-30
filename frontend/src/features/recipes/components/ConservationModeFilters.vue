<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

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
  { value: null, label: 'Todas as situações' },
  { value: 'active', label: 'Ativos' },
  { value: 'inactive', label: 'Inativos' },
]
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="CONSERVATION_MODE_TEXT_MAX"
        placeholder="Buscar modo..."
        aria-label="Buscar modo"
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
      @update:model-value="emit('update:status', $event as ConservationModeFilters['status'])"
    />
    <template #end>
      <!-- The limit of active modes (decision 52) -->
      <p data-part="active-count" class="text-xs text-text-muted" aria-live="polite">
        <template v-if="activeCount !== null">
          <strong class="font-bold text-text">{{ activeCount }}</strong> de
          <strong class="font-bold text-text">{{ CONSERVATION_MODES_ACTIVE_MAX }}</strong> modos ativos
        </template>
      </p>
    </template>
  </BaseFilterBar>
</template>
