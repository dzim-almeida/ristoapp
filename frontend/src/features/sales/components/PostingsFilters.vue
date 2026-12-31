<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect } from '@/shared/components'

import { PERIOD_OPTIONS, SEARCH_MAX, SOURCE_OPTIONS, STATUS_OPTIONS } from '../constants'
import type { PeriodPreset, PostingSource, PostingStatus } from '../types'

const { status, source, period } = defineProps<{
  status: PostingStatus | null
  source: PostingSource | null
  period: PeriodPreset | null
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
  <BaseFilterBar>
    <!-- The toolbar of the stock and the movements: selects that apply at once and stand out
         while in use (the count is in the table footer, UI 15) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Código, arquivo, produto"
        aria-label="Buscar lançamento por código, arquivo, produto ou responsável"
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
      class="md:w-46"
      @update:model-value="emit('update:status', $event as PostingStatus | null)"
    />
    <BaseSelect
      :model-value="source"
      :options="SOURCE_OPTIONS"
      label="Filtrar por origem"
      :highlighted="source !== null"
      class="md:w-46"
      @update:model-value="emit('update:source', $event as PostingSource | null)"
    />
    <BaseSelect
      :model-value="period"
      :options="PERIOD_OPTIONS"
      label="Filtrar pela data das vendas"
      :highlighted="period !== null"
      class="md:w-58"
      @update:model-value="emit('update:period', $event as PeriodPreset | null)"
    />
  </BaseFilterBar>
</template>
