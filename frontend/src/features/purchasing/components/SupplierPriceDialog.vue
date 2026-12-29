<script setup lang="ts">
import { ref, useId, watch } from 'vue'

import { BaseButton, BaseDecimalInput, BaseDialog, BaseField } from '@/shared/components'

import { priceFormSchema } from '../schemas/supplier-price.schema'
import type { SupplierItemRef } from '../types'
import { UNIT_LABELS } from '../constants'
import { itemMeta } from '../utils'

const { mode, item, price = null } = defineProps<{
  /** link: the item from the search (cancel does not link); edit: a row of the table. */
  mode: 'link' | 'edit'
  item: SupplierItemRef
  /** The current price (text of fixed point) or null. */
  price?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{ confirm: [price: string | null] }>()

const value = ref<string | null>(price)
const error = ref<string | undefined>()
const hintId = useId()

// Opening again starts from the current price, without the old error
watch(open, (isOpen) => {
  if (isOpen) {
    value.value = price
    error.value = undefined
  }
})

function confirm(): void {
  const result = priceFormSchema.safeParse({ price: value.value })
  if (!result.success) {
    error.value = result.error.issues[0]?.message
    return
  }
  // Emit first: the parent still holds what the dialog was opened for when it reads it
  emit('confirm', result.data.price)
  open.value = false
}

function clearPrice(): void {
  value.value = null
  error.value = undefined
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Editar preço" :description="`${item.name} · ${itemMeta(item)}`" size="sm">
    <form class="flex flex-col gap-3" novalidate @submit.prevent="confirm">
      <BaseField :label="`Preço por ${UNIT_LABELS[item.unit]}`" :error="error">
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
        Opcional. É o preço na unidade de exibição do insumo ({{ UNIT_LABELS[item.unit] }}). Só é gravado ao salvar o fornecedor.
      </p>
      <div v-if="value !== null" class="flex">
        <button
          type="button"
          class="rounded text-sm font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click="clearPrice"
        >
          Limpar preço
        </button>
      </div>
      <!-- Enter in the field submits the form -->
      <button type="submit" class="sr-only" tabindex="-1" aria-hidden="true">Confirmar</button>
    </form>
    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Cancelar</BaseButton>
      <BaseButton size="sm" @click="confirm">{{ mode === 'link' ? 'Vincular' : 'Aplicar' }}</BaseButton>
    </template>
  </BaseDialog>
</template>
