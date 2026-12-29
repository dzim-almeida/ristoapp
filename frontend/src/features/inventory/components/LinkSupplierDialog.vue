<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCombobox, BaseDecimalInput, BaseDialog, BaseField, type ComboboxOption } from '@/shared/components'

import { SUPPLIER_SEARCH_MIN_LENGTH, UNIT_LABELS } from '../constants'
import { useSupplierSearch } from '../composables/useSupplierSearch'
import type { SupplierResult } from '../composables/useItemSupplierActions'
import { linkSupplierFormSchema } from '../schemas/item-supplier-form.schema'
import type { Item, SupplierOption } from '../types'

const { item, linkedIds, submit, busy = false } = defineProps<{
  item: Item
  /** Suppliers already linked: they show "Já vinculado" and cannot be chosen. */
  linkedIds: string[]
  /** Links the supplier: the dialog stays open on an error (Inventory 56 §9.3). */
  submit: (supplierId: string, price: string | null) => Promise<SupplierResult>
  busy?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ done: [result: Extract<SupplierResult, { outcome: unknown }>] }>()

const search = ref('')
const chosen = ref<ComboboxOption | null>(null)
const price = ref<string | null>(null)
const supplierError = ref<string | undefined>()
const priceError = ref<string | undefined>()
const alert = ref<string | null>(null)
const hintId = useId()

const results = useSupplierSearch(search)
const found = computed<SupplierOption[]>(() => results.data.value ?? [])
const searching = computed(() => search.value.trim().length >= SUPPLIER_SEARCH_MIN_LENGTH)

const options = computed<ComboboxOption[]>(() =>
  found.value.map((option) => {
    const linked = linkedIds.includes(option.id)
    const vendor = option.primary_vendor?.name ?? ''
    return {
      value: option.id,
      label: option.name,
      description: linked ? `${vendor}${vendor ? ' · ' : ''}Já vinculado` : vendor || undefined,
      disabled: linked,
    }
  }),
)

const emptyText = computed(() => {
  if (!searching.value) return 'Digite ao menos 2 letras.'
  return results.isError.value ? 'Não foi possível buscar os fornecedores.' : 'Nenhum fornecedor encontrado.'
})

function reset(): void {
  search.value = ''
  chosen.value = null
  price.value = null
  supplierError.value = undefined
  priceError.value = undefined
  alert.value = null
}
// Opening again starts empty, without the old error
watch(open, (isOpen) => {
  if (isOpen) reset()
})

function choose(option: ComboboxOption | null): void {
  if (option?.disabled) return
  chosen.value = option
  supplierError.value = undefined
  if (option) search.value = option.label
}

async function confirm(): Promise<void> {
  if (busy) return
  const parsed = linkSupplierFormSchema.safeParse({ supplierId: chosen.value?.value ?? '', price: price.value })
  if (!parsed.success) {
    for (const issue of parsed.error.issues) {
      if (issue.path[0] === 'supplierId') supplierError.value = issue.message
      else priceError.value = issue.message
    }
    return
  }
  const result = await submit(parsed.data.supplierId, parsed.data.price)
  if ('outcome' in result) {
    emit('done', result)
    open.value = false
  } else if ('fields' in result) {
    priceError.value = result.fields.price
  } else {
    alert.value = result.error
    if (result.dropSupplier) {
      chosen.value = null
      search.value = ''
    }
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Vincular fornecedor" :description="item.name" size="sm">
    <form class="flex flex-col gap-3" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <BaseField label="Fornecedor" :error="supplierError" required>
        <BaseCombobox
          :model-value="chosen"
          :options="options"
          :search="search"
          :loading="searching && results.isFetching.value && !results.data.value"
          :disabled="busy"
          placeholder="Buscar fornecedor por nome"
          hint="Digite ao menos 2 letras."
          :empty-text="emptyText"
          @update:model-value="choose"
          @update:search="search = $event"
        />
      </BaseField>
      <BaseField :label="`Preço por ${UNIT_LABELS[item.unit]}`" :error="priceError">
        <BaseDecimalInput
          v-model="price"
          name="price"
          :places="4"
          suffix="R$"
          align-end
          placeholder="0,00"
          :disabled="busy"
          :aria-describedby="hintId"
          @update:model-value="priceError = undefined"
        />
      </BaseField>
      <p :id="hintId" class="text-2xs text-text-muted">
        Opcional. É o preço na unidade de exibição do insumo ({{ UNIT_LABELS[item.unit] }}).
      </p>
      <div v-if="price !== null" class="flex">
        <button
          type="button"
          class="rounded text-sm font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click="price = null"
        >
          Limpar preço
        </button>
      </div>
      <button type="submit" class="sr-only" tabindex="-1" aria-hidden="true">Vincular</button>
    </form>
    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="busy" @click="open = false">Cancelar</BaseButton>
      <BaseButton size="sm" :loading="busy" @click="confirm">Vincular</BaseButton>
    </template>
  </BaseDialog>
</template>
