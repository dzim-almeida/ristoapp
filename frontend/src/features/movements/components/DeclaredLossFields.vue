<script setup lang="ts">
// The fields of a declared loss (B03, B07, H03): the item, the quantity, when and the cause. Shared
// by the dialog of the app and the one of the device (Operational 10 §11.6); they only ask.
import { CalendarDays } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseChipGroup,
  BaseCombobox,
  BaseDecimalInput,
  BaseField,
  BaseInput,
  type ChipOption,
  type ComboboxOption,
} from '@/shared/components'

import { LOSS_CAUSE_LABELS, UNIT_LABELS } from '../constants'
import type { LossFormErrors, LossFormValues } from '../schemas/loss-form.schema'
import type { LossCause } from '../types'

const {
  values,
  locked = false,
  itemName = '',
  selected = null,
  options,
  loading = false,
  errors = {},
} = defineProps<{
  values: LossFormValues
  /** Correcting: the item cannot change. */
  locked?: boolean
  itemName?: string
  selected?: ComboboxOption | null
  options: ComboboxOption[]
  loading?: boolean
  /** The message to show under each field (the server's or the client's). */
  errors?: Partial<Record<keyof LossFormErrors, string | undefined>>
}>()

const search = defineModel<string>('search', { default: '' })
// A patch, not the whole values: two fields changed in a row must not read stale props
const emit = defineEmits<{ choose: [option: ComboboxOption | null]; patch: [patch: Partial<LossFormValues>] }>()

const causeOptions: ChipOption[] = (Object.entries(LOSS_CAUSE_LABELS) as [LossCause, string][]).map(([value, label]) => ({
  value,
  label,
}))
// One cause: the chip group is multiple, the last one checked wins
const causeModel = computed<string[]>({
  get: () => (values.cause ? [values.cause] : []),
  set: (checked) => {
    const next = checked.find((value) => value !== values.cause) ?? (checked.length > 0 ? values.cause : null)
    emit('patch', { cause: (next as LossCause | null) ?? null })
  },
})
// "03/12/2026 14:20": one field, as the frame
const when = computed<string>({
  get: () => `${values.date} ${values.time}`.trim(),
  set: (text) => {
    const [date = '', time = ''] = (text ?? '').split(' ')
    emit('patch', { date, time })
  },
})
const places = computed(() => (values.unit === 'g' || values.unit === 'ml' ? 0 : 3))
const unitSuffix = computed(() => (values.unit ? UNIT_LABELS[values.unit] : undefined))
</script>

<template>
  <BaseField label="Insumo" :error="errors.itemId" required>
    <BaseInput v-if="locked" :model-value="itemName" name="item" readonly />
    <BaseCombobox
      v-else
      :model-value="selected"
      :options="options"
      :search="search"
      :loading="loading"
      placeholder="Buscar insumo"
      hint="Digite ao menos 2 letras."
      empty-text="Nenhum insumo bruto ativo encontrado."
      @update:model-value="emit('choose', $event)"
      @update:search="search = $event"
    />
  </BaseField>

  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
    <BaseField label="Quantidade perdida" :error="errors.quantity ?? errors.unit" required>
      <BaseDecimalInput
        :model-value="values.quantity"
        :places="places"
        :suffix="unitSuffix"
        :disabled="!values.itemId"
        @update:model-value="(value) => emit('patch', { quantity: value })"
      />
    </BaseField>
    <BaseField label="Quando" :error="errors.when" required>
      <BaseInput
        v-model="when"
        name="when"
        :leading-icon="CalendarDays"
        mask="##/##/#### ##:##"
        inputmode="numeric"
        placeholder="DD/MM/AAAA HH:MM"
      />
    </BaseField>
  </div>

  <BaseField label="Causa" :error="errors.cause" required>
    <BaseChipGroup v-model="causeModel" :options="causeOptions" legend="Causa" :invalid="Boolean(errors.cause)" />
  </BaseField>
</template>
