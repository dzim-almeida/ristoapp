<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { LOT_SEARCH_MAX } from '../constants'
import type { SeparationStatus } from '../types'

const { status, total } = defineProps<{
  status: SeparationStatus | null
  /** Separated entries shown; null while loading. */
  total: number | null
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
  <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
    <div class="flex flex-col gap-3 md:max-w-[640px] md:flex-1 md:flex-row md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="LOT_SEARCH_MAX"
        placeholder="Buscar por insumo ou lote..."
        aria-label="Buscar por insumo ou lote"
        clearable
        clear-label="Limpar busca"
        class="md:min-w-0 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por situação"
        :highlighted="status !== null"
        class="md:w-48"
        @update:model-value="emit('update:status', $event as SeparationStatus | null)"
      />
    </div>
    <p data-part="count" class="text-xs text-text-muted md:text-right" aria-live="polite">
      <template v-if="total !== null">
        Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ total === 1 ? 'separação' : 'separações' }}
      </template>
    </p>
  </div>
</template>
