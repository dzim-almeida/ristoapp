<script setup lang="ts">
// "Etiquetar sobra" (A09, Inventory 32 §11.12): smaller than the label, in the same lot.
import { Info } from '@lucide/vue'
import { ref } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseField } from '@/shared/components'

import type { ReadEntry } from '../composables/useLabelReading'
import type { LabelUse } from '../types'
import { UNIT_LABELS } from '../constants'
import { dayAndTime, quantityPlaces } from '../label-reading'
import { formatQuantity } from '../utils'

/** What the panel shows of the reading: a saved one, or one still in the list of the device. */
type LeftoverSource = Pick<ReadEntry, 'itemName'> & { use: Pick<LabelUse, 'unit' | 'quantity' | 'portion_label' | 'lot'> }

const {
  entry,
  error = null,
  disabled = false,
  device = false,
} = defineProps<{
  entry: LeftoverSource
  error?: string | null
  disabled?: boolean
  /** The shared device (Operational 10 §11.4): "Incluir a sobra" puts it in the list. */
  device?: boolean
}>()

const emit = defineEmits<{ save: [quantity: string | null]; back: [] }>()

const quantity = ref<string | null>(null)
const show = (value: string) => formatQuantity(value, entry.use.unit)
</script>

<template>
  <div data-part="leftover-panel" class="flex flex-col gap-4">
    <header>
      <h3 class="text-base font-semibold text-text">Etiquetar sobra</h3>
      <p class="text-sm text-text-body">{{ entry.itemName }} · {{ entry.use.portion_label }} · {{ show(entry.use.quantity) }}</p>
    </header>
    <BaseField label="Quanto sobrou?" :hint="`Menor que a etiqueta (${show(entry.use.quantity)})`" :error="error ?? undefined">
      <BaseDecimalInput
        v-model="quantity"
        :places="quantityPlaces(entry.use.unit)"
        :suffix="UNIT_LABELS[entry.use.unit]"
        :invalid="!!error"
        :disabled="disabled"
      />
    </BaseField>
    <BaseAlert :icon="Info">
      A etiqueta nova sai no mesmo lote e com a mesma validade ({{ dayAndTime(entry.use.lot.expires_at) }}), uma vez por leitura.
    </BaseAlert>
    <div class="flex flex-wrap justify-end gap-3">
      <BaseButton variant="secondary" :disabled="disabled" @click="emit('back')">Voltar à leitura</BaseButton>
      <BaseButton :disabled="disabled" @click="emit('save', quantity)">
        <template v-if="device">{{ quantity ? `Incluir a sobra de ${show(quantity)}` : 'Incluir a sobra' }}</template>
        <template v-else>{{ quantity ? `Etiquetar sobra de ${show(quantity)}` : 'Etiquetar sobra' }}</template>
      </BaseButton>
    </div>
  </div>
</template>
