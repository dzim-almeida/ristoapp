<script setup lang="ts">
import { computed } from 'vue'

import { BaseButton, BaseDecimalInput, BaseField, BaseSelect, type SelectOption } from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { MovementItem, Unit } from '../types'
import { toUnit } from '../utils'

const {
  item,
  unit,
  quantity,
  label,
  outgoing,
  disabled = false,
  error,
} = defineProps<{
  /** The chosen item (display unit, base unit and balance); null before the choice. */
  item: MovementItem | null
  unit: Unit | null
  quantity: string | null
  /** "Entrada", "Saída", "Perda" or "Ajuste": the start of the preview. */
  label: string
  /** Saída, Perda and Ajuste "Retirar": the preview subtracts and "Tudo" shows. */
  outgoing: boolean
  disabled?: boolean
  error?: string
}>()

const emit = defineEmits<{
  'update:unit': [unit: Unit]
  'update:quantity': [quantity: string | null]
}>()

const unitOptions = computed<SelectOption[]>(() => (item ? UNITS_BY_BASE[item.base_unit] : []))
// g and ml take whole numbers only (decision 22, revision 1)
const places = computed(() => (unit === 'g' || unit === 'ml' ? 0 : 3))
const unitLabel = (value: Unit) => UNIT_LABELS[value] ?? value

const moved = computed(() => (item && unit && quantity !== null ? toUnit(quantity, unit, item.unit) : null))
const newBalance = computed(() =>
  item && moved.value !== null ? addDecimal(item.stock, outgoing ? `-${moved.value}` : moved.value, 3) : null,
)
const insufficient = computed(() => outgoing && newBalance.value !== null && compareDecimal(newBalance.value, '0') < 0)

const preview = computed(() => {
  if (!item || !unit || quantity === null || compareDecimal(quantity, '0') <= 0 || newBalance.value === null) return null
  if (insufficient.value) return `Saldo insuficiente: disponível ${formatDecimal(item.stock)} ${unitLabel(item.unit)}`
  const sign = outgoing ? '-' : '+'
  return `${label}: ${sign}${formatDecimal(quantity)} ${unitLabel(unit)} · Novo saldo: ${formatDecimal(newBalance.value)} ${unitLabel(item.unit)}`
})

// A new unit clears the quantity: a mask of 0 places over "1,500" would round it silently
function changeUnit(value: string | null): void {
  if (!value || value === unit) return
  emit('update:unit', value as Unit)
  emit('update:quantity', null)
}

// The whole balance, exact: the engine only records whole grams and milliliters (§9.4)
function takeAll(): void {
  if (!item) return
  emit('update:unit', item.unit)
  emit('update:quantity', item.stock)
}
</script>

<template>
  <div class="flex flex-col gap-2">
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,11rem)_minmax(0,1fr)]">
      <BaseField label="Unidade">
        <BaseSelect :model-value="unit" :options="unitOptions" :disabled="disabled || !item" @update:model-value="changeUnit" />
      </BaseField>
      <BaseField label="Quantidade" :error="error" required>
        <!-- Remounted with the unit: the input takes its places only when mounted -->
        <BaseDecimalInput
          :key="unit ?? 'none'"
          :model-value="quantity"
          :places="places"
          :suffix="unit ? unitLabel(unit) : undefined"
          name="quantity"
          placeholder="0"
          :disabled="disabled"
          @update:model-value="emit('update:quantity', $event)"
        />
      </BaseField>
    </div>
    <div class="flex min-h-6 flex-wrap items-center justify-between gap-2">
      <p
        data-part="preview"
        aria-live="polite"
        :class="['text-sm font-medium', insufficient || outgoing ? 'text-danger-text' : 'text-success-text']"
      >
        {{ preview ?? '' }}
      </p>
      <BaseButton v-if="outgoing && item" variant="ghost" size="sm" :disabled="disabled" @click="takeAll">Tudo</BaseButton>
    </div>
  </div>
</template>
