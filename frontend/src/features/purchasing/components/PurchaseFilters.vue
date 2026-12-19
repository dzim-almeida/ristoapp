<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSegmentedControl, BaseSelect, type SelectOption } from '@/shared/components'

import { PURCHASE_STATUS_FILTER_OPTIONS, PURCHASE_TAB_OPTIONS } from '../constants'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchaseStatusFilter, PurchaseTab } from '../types'

const { tab = 'purchases', status = 'all' } = defineProps<{
  tab?: PurchaseTab
  /** The "situação" filter, only in the Compras tab. */
  status?: PurchaseStatusFilter
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:tab': [tab: PurchaseTab]
  'update:status': [status: PurchaseStatusFilter]
}>()

const statusOptions: SelectOption[] = PURCHASE_STATUS_FILTER_OPTIONS.map((option) => ({ ...option }))
const tabOptions = PURCHASE_TAB_OPTIONS.map((option) => ({ ...option }))
</script>

<template>
  <div class="flex flex-col gap-4">
    <div data-part="tabs" class="max-w-full overflow-x-auto">
      <BaseSegmentedControl
        :model-value="tab"
        :options="tabOptions"
        legend="Tipo de lista"
        tone="brand"
        @update:model-value="emit('update:tab', $event as PurchaseTab)"
      />
    </div>
    <BaseFilterBar>
      <template #search>
        <BaseInput
          v-model="searchText"
          type="search"
          :leading-icon="Search"
          :maxlength="PURCHASE_SEARCH_MAX"
          placeholder="Buscar por nome ou código (CP-0042)"
          aria-label="Buscar compra"
          clearable
          clear-label="Limpar busca"
          @keydown.enter.prevent="emit('applySearch')"
          @clear="emit('applySearch')"
        />
      </template>
      <BaseSelect
        v-if="tab === 'purchases'"
        :model-value="status"
        :options="statusOptions"
        label="Filtrar por situação"
        :highlighted="status !== 'all'"
        class="md:w-52"
        @update:model-value="emit('update:status', $event as PurchaseStatusFilter)"
      />
    </BaseFilterBar>
  </div>
</template>
