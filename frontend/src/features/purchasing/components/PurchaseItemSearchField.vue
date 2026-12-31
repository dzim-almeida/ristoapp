<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseCombobox, BaseField, type ComboboxOption } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { usePurchaseItemOptions } from '../composables/usePurchaseItemOptions'
import { PURCHASE_ITEM_OPTIONS_LIMIT, PURCHASE_ITEM_SEARCH_MIN_LENGTH, UNIT_LABELS } from '../constants'
import type { PurchaseItemOption } from '../types'

const {
  existingKeys = [],
  disabled = false,
  disabledHint = null,
  placeholder = 'Buscar insumo por nome para adicionar à compra',
  alreadyLabel = 'Já na compra',
} = defineProps<{
  /** Items already in the purchase (or the list): they show `alreadyLabel`. */
  existingKeys?: string[]
  disabled?: boolean
  disabledHint?: string | null
  /** The texts of the purchase by default; the purchase list form gives its own (Purchasing 16 D8). */
  placeholder?: string
  alreadyLabel?: string
}>()

const emit = defineEmits<{ select: [option: PurchaseItemOption] }>()

const search = ref('')
const results = usePurchaseItemOptions(search)

const items = computed<PurchaseItemOption[]>(() => results.data.value ?? [])
const byValue = computed(() => new Map(items.value.map((option) => [option.item.id, option])))

const options = computed<ComboboxOption[]>(() =>
  items.value.map((option) => {
    const already = existingKeys.includes(option.item.id)
    const meta = [option.item.sku, option.category, `estoque ${formatDecimal(option.balance)} ${UNIT_LABELS[option.item.unit]}`]
      .filter(Boolean)
      .join(' · ')
    return {
      value: option.item.id,
      label: option.item.name,
      description: `${meta}${already ? ` · ${alreadyLabel}` : ''}`,
      disabled: already,
    }
  }),
)

const searching = computed(() => search.value.trim().length >= PURCHASE_ITEM_SEARCH_MIN_LENGTH)
const emptyText = computed(() => {
  if (!searching.value) return 'Digite ao menos 2 letras.'
  return results.isError.value ? 'Não foi possível buscar os insumos.' : 'Nenhum insumo encontrado. Insumos produzidos não entram em compras.'
})
const refine = computed(() => searching.value && items.value.length >= PURCHASE_ITEM_OPTIONS_LIMIT)

function choose(option: ComboboxOption | null): void {
  const found = option ? byValue.value.get(option.value) : undefined
  if (!found || existingKeys.includes(found.item.id)) return
  search.value = ''
  emit('select', found)
}
</script>

<template>
  <div class="flex w-full flex-col gap-1.5">
    <BaseField label="Buscar insumo" class="[&>div:first-child>label]:sr-only">
      <BaseCombobox
        :model-value="null"
        :options="searching ? options : []"
        :search="search"
        :loading="searching && results.isFetching.value && !results.data.value"
        :disabled="disabled"
        :empty-text="emptyText"
        hint="Digite ao menos 2 letras."
        :placeholder="placeholder"
        search-only
        aria-label="Buscar insumo"
        @update:model-value="choose"
        @update:search="search = $event"
      />
    </BaseField>
    <p v-if="disabledHint" class="text-xs text-text-muted">{{ disabledHint }}</p>
    <p v-else-if="refine" class="text-xs text-text-muted">Refine a busca para ver outros insumos.</p>
  </div>
</template>
