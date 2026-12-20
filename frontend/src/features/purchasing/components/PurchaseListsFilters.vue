<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { PURCHASE_LIST_STATUS_FILTER_OPTIONS } from '../constants'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchaseListStatusFilter } from '../types'

const { status = 'all' } = defineProps<{ status?: PurchaseListStatusFilter }>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: PurchaseListStatusFilter]
}>()

const statusOptions: SelectOption[] = PURCHASE_LIST_STATUS_FILTER_OPTIONS.map((option) => ({ ...option }))
</script>

<template>
  <BaseFilterBar>
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="PURCHASE_SEARCH_MAX"
        placeholder="Buscar lista por nome"
        aria-label="Buscar lista"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="status"
      :options="statusOptions"
      label="Filtrar por situação"
      :highlighted="status !== 'all'"
      class="md:w-52"
      @update:model-value="emit('update:status', $event as PurchaseListStatusFilter)"
    />
  </BaseFilterBar>
</template>
