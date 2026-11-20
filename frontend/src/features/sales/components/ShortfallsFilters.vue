<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect } from '@/shared/components'

import { REASON_OPTIONS, SEARCH_MAX } from '../constants'
import type { ShortfallReasonFilter } from '../types'

const { reason } = defineProps<{
  reason: ShortfallReasonFilter | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:reason': [reason: ShortfallReasonFilter | null]
}>()
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar insumo..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="reason"
      :options="REASON_OPTIONS"
      label="Filtrar por motivo"
      :highlighted="reason !== null"
      class="md:w-48"
      @update:model-value="emit('update:reason', $event as ShortfallReasonFilter | null)"
    />
  </BaseFilterBar>
</template>
