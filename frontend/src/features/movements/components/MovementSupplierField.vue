<script setup lang="ts">
import { computed, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseField, BaseSelect, type SelectOption } from '@/shared/components'

import { ITEM_DETAIL_ROUTE_NAME, LINK_SUPPLIER_LABEL, NO_LINKED_SUPPLIER, NO_SUPPLIER_LABEL, SUPPLIER_LOADING_LABEL, SUPPLIERS_LOAD_ERROR } from '../constants'
import type { EntrySupplier } from '../types'
import { supplierOptionLabel } from '../utils'

const { itemId, suppliers, loading = false, failed = false, modelValue, disabled = false, error } = defineProps<{
  itemId: string
  /** Only the active suppliers linked to the item. */
  suppliers: EntrySupplier[]
  loading?: boolean
  failed?: boolean
  modelValue: string | null
  disabled?: boolean
  /** The error of the server for the field. */
  error?: string
}>()

const emit = defineEmits<{ 'update:modelValue': [id: string | null]; retry: [] }>()

const options = computed<SelectOption[]>(() => [
  { value: null, label: NO_SUPPLIER_LABEL },
  ...suppliers.map((row) => ({ value: row.supplier.id, label: supplierOptionLabel(row) })),
])

const empty = computed(() => !loading && !failed && suppliers.length === 0)
const off = computed(() => disabled || loading || failed || empty.value)

// The chosen supplier is gone from the list (read again): back to "Sem fornecedor"
watch(
  () => suppliers,
  (list) => {
    if (modelValue !== null && !loading && !failed && !list.some((row) => row.supplier.id === modelValue)) emit('update:modelValue', null)
  },
)
</script>

<template>
  <div data-part="supplier-field" class="flex flex-col gap-1.5">
    <BaseField label="Fornecedor (opcional)" :error="error">
      <BaseSelect
        :model-value="modelValue"
        :options="options"
        :placeholder="loading ? SUPPLIER_LOADING_LABEL : NO_SUPPLIER_LABEL"
        :disabled="off"
        :invalid="Boolean(error)"
        @update:model-value="emit('update:modelValue', $event)"
      />
    </BaseField>
    <p v-if="failed" data-part="supplier-load-error" class="flex flex-wrap items-center gap-x-3 text-xs text-text-muted">
      <span>{{ SUPPLIERS_LOAD_ERROR }}</span>
      <button
        type="button"
        class="rounded font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        @click="emit('retry')"
      >
        Tentar novamente
      </button>
    </p>
    <p v-else-if="empty" data-part="supplier-empty" class="flex flex-wrap items-center gap-x-3 text-xs text-text-muted">
      <span>{{ NO_LINKED_SUPPLIER }}</span>
      <RouterLink :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId } }" class="font-semibold text-primary hover:underline">
        {{ LINK_SUPPLIER_LABEL }}
      </RouterLink>
    </p>
  </div>
</template>
