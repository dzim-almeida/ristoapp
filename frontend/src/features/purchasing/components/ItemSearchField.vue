<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseCombobox, BaseField, type ComboboxOption } from '@/shared/components'

import { useItemOptions } from '../composables/useItemOptions'
import { ITEM_OPTIONS_LIMIT, ITEM_SEARCH_MIN_LENGTH, SUPPLIERS_PER_ITEM_MAX } from '../constants'
import type { ItemOption } from '../types'
import { itemMeta } from '../utils'

const { supplierId, supplierActive, atOperationLimit = false, pendingLinkIds = [] } = defineProps<{
  supplierId: string
  /** The Situação of the form (not the saved one): reactivating in the same save frees the search (D6). */
  supplierActive: boolean
  /** 100 operations pending: the search waits for a save (§9.3). */
  atOperationLimit?: boolean
  /** Items already waiting to be linked: they show "Já vinculado" too. */
  pendingLinkIds?: string[]
}>()

const emit = defineEmits<{ select: [option: ItemOption] }>()

const search = ref('')
const supplier = computed(() => supplierId)
const results = useItemOptions(supplier, search)

const blockedHint = computed(() => {
  if (!supplierActive) return 'Reative o fornecedor para vincular novos insumos.'
  if (atOperationLimit) return 'Limite de 100 alterações de insumos por salvamento. Salve para continuar.'
  return null
})

const items = computed<ItemOption[]>(() => results.data.value ?? [])
const byValue = computed(() => new Map(items.value.map((option) => [option.item.id, option])))

const options = computed<ComboboxOption[]>(() =>
  items.value.map((option) => {
    const linked = option.is_linked || pendingLinkIds.includes(option.item.id)
    const note = linked ? ' · Já vinculado' : option.at_supplier_limit ? ` · Limite de ${SUPPLIERS_PER_ITEM_MAX} fornecedores` : ''
    return {
      value: option.item.id,
      label: option.item.name,
      description: `${itemMeta(option.item)}${note}`,
      disabled: linked || option.at_supplier_limit,
    }
  }),
)

const searching = computed(() => search.value.trim().length >= ITEM_SEARCH_MIN_LENGTH)
const failed = computed(() => results.isError.value)
const emptyText = computed(() => {
  if (!searching.value) return 'Digite ao menos 2 letras.'
  return failed.value ? 'Não foi possível buscar os insumos.' : 'Nenhum insumo encontrado.'
})
const refine = computed(() => searching.value && items.value.length >= ITEM_OPTIONS_LIMIT)

function choose(option: ComboboxOption | null): void {
  const found = option ? byValue.value.get(option.value) : undefined
  if (!found || found.is_linked || found.at_supplier_limit) return
  search.value = ''
  emit('select', found)
}
</script>

<template>
  <div class="flex w-full flex-col gap-1.5">
    <BaseField label="Buscar insumo para vincular" class="[&>div:first-child>label]:sr-only">
      <BaseCombobox
        :model-value="null"
        :options="searching ? options : []"
        :search="search"
        :loading="searching && results.isFetching.value && !results.data.value"
        :disabled="blockedHint !== null"
        :empty-text="emptyText"
        hint="Digite ao menos 2 letras."
        placeholder="Buscar insumo por nome ou SKU para vincular"
        search-only
        aria-label="Buscar insumo para vincular"
        @update:model-value="choose"
        @update:search="search = $event"
      />
    </BaseField>
    <p v-if="blockedHint" class="text-xs text-text-muted">{{ blockedHint }}</p>
    <p v-else-if="refine" class="text-xs text-text-muted">Refine a busca para ver outros insumos.</p>
  </div>
</template>
