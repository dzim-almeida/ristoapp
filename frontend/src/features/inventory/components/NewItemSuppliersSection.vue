<script setup lang="ts">
import { Store, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseBadge, BaseCombobox, BaseDecimalInput, BaseField, BaseIconButton, BaseSectionHeader, type ComboboxOption } from '@/shared/components'

import type { ItemFieldErrors } from '../composables/useItemForm'
import { useSupplierSearch } from '../composables/useSupplierSearch'
import {
  NEW_ITEM_PRICE_NEEDS_UNIT,
  NEW_ITEM_SUPPLIERS_EMPTY,
  NEW_ITEM_SUPPLIERS_HINT,
  NEW_ITEM_UNIT_CHANGED,
  SUPPLIER_SEARCH_MIN_LENGTH,
  SUPPLIERS_PER_ITEM_MAX,
  UNIT_LABELS,
} from '../constants'
import { supplierPriceMessage } from '../schemas/item-form.schema'
import type { NewItemSupplier, SupplierOption, Unit } from '../types'
import { supplierCountText } from '../utils'

const { rows, unit, errors, atLimit, unitChanged = false } = defineProps<{
  rows: NewItemSupplier[]
  /** The unit of the item: the price is per this unit; null until it is chosen. */
  unit: Unit | null
  /** The errors of the server for this section (keys "suppliers", "suppliers[i].supplierId", "suppliers[i].price"). */
  errors: ItemFieldErrors
  atLimit: boolean
  /** The unit changed and the typed prices were cleared. */
  unitChanged?: boolean
}>()

const emit = defineEmits<{
  add: [option: SupplierOption]
  remove: [supplierId: string]
  price: [supplierId: string, price: string | null]
  edited: [field: string]
}>()

const search = ref('')
const results = useSupplierSearch(search)
const found = computed<SupplierOption[]>(() => results.data.value ?? [])
const searching = computed(() => search.value.trim().length >= SUPPLIER_SEARCH_MIN_LENGTH)
const chosenIds = computed(() => rows.map((row) => row.supplierId))

const options = computed<ComboboxOption[]>(() =>
  found.value.map((option) => {
    const added = chosenIds.value.includes(option.id)
    const vendor = option.primary_vendor?.name ?? ''
    return {
      value: option.id,
      label: option.name,
      description: added ? `${vendor}${vendor ? ' · ' : ''}Já adicionado` : vendor || undefined,
      disabled: added,
    }
  }),
)

const emptyText = computed(() => {
  if (!searching.value) return 'Digite ao menos 2 letras.'
  return results.isError.value ? 'Não foi possível buscar os fornecedores.' : 'Nenhum fornecedor encontrado.'
})

const unitLabel = computed(() => (unit ? UNIT_LABELS[unit] : null))
const priceLabel = computed(() => (unitLabel.value ? `Preço por ${unitLabel.value}` : 'Preço por unidade do insumo'))

function choose(option: ComboboxOption | null): void {
  const picked = option ? found.value.find((each) => each.id === option.value) : undefined
  if (!picked || option?.disabled) return
  emit('add', picked)
  emit('edited', 'suppliers')
  search.value = ''
}

const rowError = (index: number) => errors[`suppliers[${index}].supplierId`]
const priceError = (row: NewItemSupplier, index: number) => errors[`suppliers[${index}].price`] ?? supplierPriceMessage(row.price) ?? undefined
const listError = computed(() => errors.suppliers)
</script>

<template>
  <section class="flex flex-col gap-5" data-field="suppliers" aria-labelledby="new-item-suppliers-title">
    <BaseSectionHeader id="new-item-suppliers-title" title="Fornecedores" :description="NEW_ITEM_SUPPLIERS_HINT" :icon="Store" />

    <div class="flex items-center justify-between">
      <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Fornecedores do insumo</p>
      <p data-part="suppliers-count" class="text-xs text-text-muted">{{ supplierCountText(rows.length) }}</p>
    </div>

    <BaseAlert v-if="listError" tone="danger" live>{{ listError }}</BaseAlert>

    <BaseField label="Buscar fornecedor" class="[&>div:first-child>label]:sr-only">
      <BaseCombobox
        :model-value="null"
        :options="searching ? options : []"
        :search="search"
        search-only
        :loading="searching && results.isFetching.value && !results.data.value"
        :disabled="atLimit"
        placeholder="Buscar fornecedor por nome"
        hint="Digite ao menos 2 letras."
        :empty-text="emptyText"
        aria-label="Buscar fornecedor"
        @update:model-value="choose"
        @update:search="search = $event"
      />
    </BaseField>
    <p v-if="atLimit" data-part="suppliers-limit" class="text-xs text-text-muted">Limite de {{ SUPPLIERS_PER_ITEM_MAX }} fornecedores por insumo atingido.</p>

    <p v-if="unitChanged" data-part="unit-changed" role="status" class="text-xs font-medium text-text-body">{{ NEW_ITEM_UNIT_CHANGED }}</p>
    <p v-if="rows.length === 0" data-part="suppliers-empty" class="text-sm text-text-muted">{{ NEW_ITEM_SUPPLIERS_EMPTY }}</p>
    <ul v-else class="flex flex-col gap-3">
      <li
        v-for="(row, index) in rows"
        :key="row.supplierId"
        data-part="new-supplier-line"
        class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-start"
      >
        <div class="flex min-w-0 items-start justify-between gap-2 md:flex-1" :data-field="`suppliers[${index}].supplierId`">
          <div class="min-w-0">
            <p class="flex min-w-0 items-center gap-2">
              <span class="truncate font-semibold text-text" :title="row.name">{{ row.name }}</span>
              <BaseBadge v-if="rowError(index)" tone="danger" size="sm">Corrigir</BaseBadge>
            </p>
            <p v-if="row.vendorName" class="truncate text-xs text-text-muted">Vendedor: {{ row.vendorName }}</p>
            <p v-if="rowError(index)" role="alert" data-part="supplier-row-error" class="mt-1 text-xs text-danger-text">{{ rowError(index) }}</p>
          </div>
          <!-- Inside the row field: the focus of a server error lands here, on the way to remove it -->
          <BaseIconButton :icon="Trash2" :label="`Remover ${row.name}`" @click="emit('remove', row.supplierId)" />
        </div>
        <div class="md:w-56" :data-field="`suppliers[${index}].price`">
          <BaseField :label="priceLabel" :error="priceError(row, index)">
            <BaseDecimalInput
              :model-value="row.price"
              :name="`suppliers[${index}].price`"
              :places="4"
              suffix="R$"
              align-end
              placeholder="0,00"
              :disabled="!unit"
              @update:model-value="(value) => { emit('price', row.supplierId, value); emit('edited', `suppliers[${index}].price`) }"
            />
          </BaseField>
          <p v-if="!unit" class="mt-1 text-2xs text-text-muted">{{ NEW_ITEM_PRICE_NEEDS_UNIT }}</p>
        </div>
      </li>
    </ul>
  </section>
</template>
