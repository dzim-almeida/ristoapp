<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDateRangePicker, BaseFilterBar, BaseInput, BaseSelect, type DateRange, type SelectOption } from '@/shared/components'

import { PURCHASE_PERIOD_OPTIONS, PURCHASE_STATUS_FILTER_OPTIONS, SUPPLIER_OPTIONS_ERROR_TEXT } from '../constants'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchasePeriodPreset, PurchaseStatusFilter, PurchaseTab, SupplierOption } from '../types'
import { localToday, supplierOptionText } from '../utils'

const {
  tab = 'purchases',
  status = 'all',
  preset = 'todo',
  range = { start: null, end: null },
  supplierId = null,
  suppliers = [],
  suppliersFailed = false,
} = defineProps<{
  tab?: PurchaseTab
  /** The "situação", the period and the supplier filters exist only in the Compras tab (Purchasing 18 D4). */
  status?: PurchaseStatusFilter
  /** What the period select shows: "personalizado" may be chosen before its days are. */
  preset?: PurchasePeriodPreset
  /** The days of "personalizado". */
  range?: DateRange
  supplierId?: string | null
  /** The options of the supplier filter; the inactive ones are marked. */
  suppliers?: SupplierOption[]
  suppliersFailed?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:status': [status: PurchaseStatusFilter]
  'update:preset': [preset: PurchasePeriodPreset]
  'update:range': [range: DateRange]
  'update:supplierId': [supplierId: string | null]
}>()

const statusOptions: SelectOption[] = PURCHASE_STATUS_FILTER_OPTIONS.map((option) => ({ ...option }))
const periodOptions: SelectOption[] = PURCHASE_PERIOD_OPTIONS.map((option) => ({ ...option }))

const ALL_SUPPLIERS = 'all'
/** A supplier of the URL that is not among the loaded ones stays selectable as "Fornecedor selecionado" (D5). */
const supplierOptions = computed<SelectOption[]>(() => {
  const loaded = suppliers.map((each) => ({ value: each.id, label: supplierOptionText(each) }))
  const missing = supplierId && !loaded.some((each) => each.value === supplierId) ? [{ value: supplierId, label: 'Fornecedor selecionado' }] : []
  return [{ value: ALL_SUPPLIERS, label: 'Todos os fornecedores' }, ...missing, ...loaded]
})
const today = computed(() => localToday(new Date()))
</script>

<template>
  <div>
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
      <template v-if="tab === 'purchases'">
        <BaseSelect
          :model-value="status"
          :options="statusOptions"
          label="Filtrar por situação"
          :highlighted="status !== 'all'"
          class="md:w-52"
          @update:model-value="emit('update:status', $event as PurchaseStatusFilter)"
        />
        <BaseSelect
          :model-value="preset"
          :options="periodOptions"
          label="Filtrar por período"
          :highlighted="preset !== 'todo'"
          class="md:w-48"
          @update:model-value="emit('update:preset', ($event ?? 'todo') as PurchasePeriodPreset)"
        />
        <BaseDateRangePicker
          v-if="preset === 'personalizado'"
          :model-value="range"
          :max="today"
          label="Período personalizado"
          class="md:w-64"
          @update:model-value="emit('update:range', $event)"
        />
        <BaseSelect
          :model-value="supplierId ?? ALL_SUPPLIERS"
          :options="supplierOptions"
          label="Filtrar por fornecedor"
          :highlighted="supplierId !== null"
          :disabled="suppliersFailed"
          :title="suppliersFailed ? SUPPLIER_OPTIONS_ERROR_TEXT : undefined"
          :aria-description="suppliersFailed ? SUPPLIER_OPTIONS_ERROR_TEXT : undefined"
          class="md:w-56"
          @update:model-value="emit('update:supplierId', $event === ALL_SUPPLIERS ? null : ($event as string))"
        />
      </template>
    </BaseFilterBar>
  </div>
</template>
