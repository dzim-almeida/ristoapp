<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseInput, BaseSelect } from '@/shared/components'

import { PERIOD_OPTIONS, SEARCH_MAX, SOURCE_OPTIONS, STATUS_OPTIONS } from '../constants'
import type { PeriodPreset, PostingSource, PostingStatus } from '../types'

const { status, source, period, total } = defineProps<{
  status: PostingStatus | null
  source: PostingSource | null
  period: PeriodPreset | null
  /** meta.total_items; null while the first page loads. */
  total: number | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: PostingStatus | null]
  'update:source': [source: PostingSource | null]
  'update:period': [period: PeriodPreset | null]
}>()
</script>

<template>
  <div class="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
    <!-- The toolbar of the stock and the movements: selects that apply at once and stand out
         while in use, and the count at the right -->
    <div class="flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar lançamento..."
        aria-label="Buscar lançamento"
        clearable
        clear-label="Limpar busca"
        class="md:w-64"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por situação"
        :highlighted="status !== null"
        class="md:w-48"
        @update:model-value="emit('update:status', $event as PostingStatus | null)"
      />
      <BaseSelect
        :model-value="source"
        :options="SOURCE_OPTIONS"
        label="Filtrar por origem"
        :highlighted="source !== null"
        class="md:w-48"
        @update:model-value="emit('update:source', $event as PostingSource | null)"
      />
      <BaseSelect
        :model-value="period"
        :options="PERIOD_OPTIONS"
        label="Filtrar por período"
        :highlighted="period !== null"
        class="md:w-44"
        @update:model-value="emit('update:period', $event as PeriodPreset | null)"
      />
    </div>
    <p v-if="total !== null" data-part="count" class="text-xs whitespace-nowrap text-text-muted">
      Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ total === 1 ? 'lançamento' : 'lançamentos' }}
    </p>
  </div>
</template>
