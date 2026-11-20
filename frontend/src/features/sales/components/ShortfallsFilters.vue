<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseInput, BaseSelect } from '@/shared/components'

import { REASON_OPTIONS, SEARCH_MAX } from '../constants'
import type { ShortfallReasonFilter } from '../types'

const { reason, total } = defineProps<{
  reason: ShortfallReasonFilter | null
  /** meta.total_items; null while the first page loads. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:reason': [reason: ShortfallReasonFilter | null]
}>()
</script>

<template>
  <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
    <div class="flex flex-col gap-3 md:flex-row md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar insumo..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
        class="md:w-56"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="reason"
        :options="REASON_OPTIONS"
        label="Filtrar por motivo"
        :highlighted="reason !== null"
        class="md:w-48"
        @update:model-value="emit('update:reason', $event as ShortfallReasonFilter | null)"
      />
    </div>
    <p v-if="total !== null" data-part="count" class="text-xs whitespace-nowrap text-text-muted">
      Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ total === 1 ? 'insumo' : 'insumos' }}
    </p>
  </div>
</template>
