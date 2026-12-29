<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { SUPPLIER_NAME_MAX } from '../schemas/supplier.schema'
import type { SupplierStatusFilter } from '../types'

const { status = 'all' } = defineProps<{
  /** The "situação" filter. */
  status?: SupplierStatusFilter
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: SupplierStatusFilter]
}>()

const STATUS_OPTIONS: SelectOption[] = [
  { value: 'all', label: 'Todas as situações' },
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
        :maxlength="SUPPLIER_NAME_MAX"
        placeholder="Buscar por fornecedor ou vendedor"
        aria-label="Buscar fornecedor"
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
      :highlighted="status !== 'all'"
      class="md:w-52"
      @update:model-value="emit('update:status', $event as SupplierStatusFilter)"
    />
  </BaseFilterBar>
</template>
