<script setup lang="ts">
import { ref, useId, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseDialog, BaseField } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { supplierPriceFormSchema } from '../schemas/item-supplier-form.schema'
import type { ItemSupplier } from '../types'
import type { SupplierResult } from '../composables/useItemSupplierActions'

const { row, itemName, submit, busy = false } = defineProps<{
  row: ItemSupplier | null
  itemName: string
  /** Saves the price: the dialog stays open on an error (Inventory 56 §9.4). */
  submit: (price: string | null) => Promise<SupplierResult>
  busy?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ done: [result: Extract<SupplierResult, { outcome: unknown }>] }>()

const value = ref<string | null>(null)
const error = ref<string | undefined>()
const alert = ref<string | null>(null)
const hintId = useId()

// Opening again starts from the current price, without the old error
watch(open, (isOpen) => {
  if (!isOpen) return
  value.value = row?.price ?? null
  error.value = undefined
  alert.value = null
}, { immediate: true })

const same = (): boolean => {
  const current = row?.price ?? null
  if (current === null || value.value === null) return current === value.value
  return compareDecimal(current, value.value) === 0
}

async function confirm(): Promise<void> {
  if (!row || busy) return
  const parsed = supplierPriceFormSchema.safeParse({ price: value.value })
  if (!parsed.success) {
    error.value = parsed.error.issues[0]?.message
    return
  }
  if (same()) {
    open.value = false
    return
  }
  const result = await submit(parsed.data.price)
  if ('outcome' in result) {
    emit('done', result)
    open.value = false
  } else if ('fields' in result) {
    error.value = result.fields.price
  } else {
    alert.value = result.error
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Editar preço" :description="row ? `${row.supplier.name} · ${itemName}` : undefined" size="sm">
    <form v-if="row" class="flex flex-col gap-3" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <BaseField :label="`Preço por ${UNIT_LABELS[row.unit]}`" :error="error">
        <BaseDecimalInput
          v-model="value"
          name="price"
          :places="4"
          suffix="R$"
          align-end
          placeholder="0,00"
          :aria-describedby="hintId"
          @update:model-value="error = undefined"
        />
      </BaseField>
      <p :id="hintId" class="text-2xs text-text-muted">
        Opcional. É o preço na unidade de exibição do insumo ({{ UNIT_LABELS[row.unit] }}).
      </p>
      <div v-if="value !== null" class="flex">
        <button
          type="button"
          class="rounded text-sm font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click="value = null"
        >
          Limpar preço
        </button>
      </div>
      <!-- Enter in the field submits the form -->
      <button type="submit" class="sr-only" tabindex="-1" aria-hidden="true">Salvar</button>
    </form>
    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="busy" @click="open = false">Cancelar</BaseButton>
      <BaseButton size="sm" :loading="busy" @click="confirm">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
