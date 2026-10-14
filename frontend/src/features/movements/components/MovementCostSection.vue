<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseDecimalInput, BaseField, BaseSegmentedControl, type SegmentedOption } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { CostMode, Direction, MovementKind } from '../schemas/movement-form.schema'
import type { MovementItem, MovementPackage, Unit } from '../types'
import { displayPerInput, formatUnitCost, priceDeviation, toUnit } from '../utils'

const {
  kind,
  direction,
  item,
  unit,
  package: chosen = null,
  quantity,
  costMode,
  cost,
  disabled = false,
  error,
} = defineProps<{
  kind: MovementKind
  direction: Direction
  item: MovementItem | null
  /** The typed unit: prices are per this unit... */
  unit: Unit | null
  /** ...or per this package of an entry (decision 41). */
  package?: MovementPackage | null
  quantity: string | null
  costMode: CostMode
  cost: string | null
  disabled?: boolean
  error?: string
}>()

const emit = defineEmits<{
  'update:cost': [cost: string | null]
  'update:costMode': [mode: CostMode]
}>()

const unitLabel = computed(() => (unit ? (UNIT_LABELS[unit] ?? unit) : ''))
/** What a price is per: the package name or the unit label. */
const inputLabel = computed(() => chosen?.name ?? unitLabel.value)
const itemUnitLabel = computed(() => (item ? (UNIT_LABELS[item.unit] ?? item.unit) : ''))
const isPurchase = computed(() => kind === 'purchase')
const isIncrease = computed(() => kind === 'stock_adjustment' && direction === 'increase')
const hasQuantity = computed(() => quantity !== null && compareDecimal(quantity, '0') > 0)

/** How many display units one typed unit or package is worth. */
const displayPerTyped = computed(() => {
  if (!item) return null
  if (chosen) return displayPerInput({ package: chosen }, item)
  return unit ? displayPerInput({ unit }, item) : null
})

/** A cost per display unit of the item, brought to the typed unit or package (4 places). */
function perTypedUnit(value: string | null): string | null {
  if (value === null || displayPerTyped.value === null) return null
  return multiplyDecimal(value, displayPerTyped.value, 4)
}

const averageTyped = computed(() => perTypedUnit(item?.average_cost ?? null))
const lastTyped = computed(() => perTypedUnit(item?.last_purchase_cost ?? null))

// --- increase adjustment: the price starts at the average cost (decision 21) -------------------
// Filled again when the unit changes, until the user types a price of their own
const autoFilled = ref(false)
watch(
  [isIncrease, averageTyped],
  ([increase, average]) => {
    if (!increase || average === null) return
    if (cost === null || autoFilled.value) {
      autoFilled.value = true
      emit('update:cost', average)
    }
  },
  { immediate: true },
)

function typeCost(value: string | null): void {
  autoFilled.value = false
  emit('update:cost', value)
}

const totalLabel = computed(() => (chosen ? 'Valor total das embalagens' : 'Valor total'))

// A total is not a unit price: switching clears the typed cost (as the item registration)
const modes = computed<SegmentedOption[]>(() => [
  { value: 'unit_price', label: `Preço por ${inputLabel.value || 'unidade'}` },
  { value: 'total', label: totalLabel.value },
])
function changeMode(mode: string): void {
  if (mode === costMode) return
  emit('update:costMode', mode as CostMode)
  emit('update:cost', null)
}

const total = computed(() => {
  if (!hasQuantity.value || cost === null) return null
  if (isPurchase.value && costMode === 'total') return cost
  return multiplyDecimal(quantity as string, cost, 2)
})

/** Price per typed unit: typed, or total ÷ quantity in the "Valor total" mode (display only, D3). */
const price = computed(() => {
  if (cost === null || compareDecimal(cost, '0') <= 0) return null
  if (isPurchase.value && costMode === 'total') {
    if (!hasQuantity.value) return null
    return (Number(cost) / Number(quantity)).toFixed(4)
  }
  return cost
})

/** A package price per display unit: "Equivale a R$ 90,00 / kg" (display only, D3). */
const equivalent = computed(() => {
  if (!chosen || price.value === null || displayPerTyped.value === null) return null
  return formatUnitCost((Number(price.value) / Number(displayPerTyped.value)).toFixed(4), itemUnitLabel.value)
})

// --- price far from the last purchase (decision 35): a warning, never a block -----------------
const warning = computed(() => {
  if (!(isPurchase.value || isIncrease.value) || price.value === null || lastTyped.value === null) return null
  if (compareDecimal(lastTyped.value, '0') <= 0) return null
  const percent = priceDeviation(price.value, lastTyped.value)
  if (Math.abs(percent) <= 50) return null
  const way = percent > 0 ? 'acima' : 'abaixo'
  return `Preço ${Math.abs(percent)}% ${way} da última compra (${formatUnitCost(lastTyped.value, inputLabel.value)}). Confira antes de confirmar.`
})

// --- outgoing movements: read-only, by the average cost (decision 23) ----------------------------
const outgoingTitle = computed(() =>
  kind === 'waste' ? 'Valor da perda' : kind === 'stock_adjustment' ? 'Valor do ajuste' : 'Valor da saída',
)
const outgoingValue = computed(() => {
  if (!hasQuantity.value || !item || !unit || item.average_cost === null) return null
  return multiplyDecimal(toUnit(quantity as string, unit, item.unit), item.average_cost, 2)
})
</script>

<template>
  <div class="flex flex-col gap-3">
    <template v-if="isPurchase">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Custo de aquisição</p>
        <BaseSegmentedControl
          :model-value="costMode"
          :options="modes"
          legend="Forma do custo"
          :disabled="disabled"
          @update:model-value="changeMode"
        />
      </div>
      <BaseField :label="costMode === 'total' ? totalLabel : `Preço por ${inputLabel || 'unidade'}`" :error="error" required>
        <BaseDecimalInput
          :key="costMode"
          :model-value="cost"
          :places="costMode === 'total' ? 2 : 4"
          suffix="R$"
          name="cost"
          placeholder="0,00"
          :disabled="disabled"
          @update:model-value="typeCost"
        />
      </BaseField>
      <p v-if="equivalent" data-part="equivalent" class="text-xs text-text-muted">Equivale a {{ equivalent }}</p>
      <p v-if="lastTyped !== null" class="text-xs text-text-muted">
        Última compra: {{ formatUnitCost(lastTyped, inputLabel) }}
      </p>
      <!-- Two lines, as the Figma (317:1142): a package name never pushes the amount out -->
      <div data-part="cost-box" class="flex items-center justify-between gap-3 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
        <span v-if="costMode === 'total'" class="text-text-body">
          Preço por {{ inputLabel || 'unidade' }} ·
          {{ price !== null ? `R$ ${formatDecimal(price, { minPlaces: 2, maxPlaces: 4 })}` : '—' }}
        </span>
        <span v-else class="flex min-w-0 flex-col">
          <span class="text-text-body">Valor total da entrada</span>
          <!-- text-body: text-muted on surface-subtle is 4.34:1, below AA -->
          <span v-if="hasQuantity && cost !== null" data-part="cost-breakdown" class="text-xs text-text-body">
            {{ formatDecimal(quantity) }} {{ inputLabel }} × R$ {{ formatDecimal(cost, { minPlaces: 2, maxPlaces: 4 }) }}
          </span>
        </span>
        <strong v-if="costMode === 'unit_price'" data-part="cost-total" class="shrink-0 text-text tabular-nums">{{
          formatMoney(total)
        }}</strong>
      </div>
    </template>

    <template v-else-if="isIncrease">
      <BaseField :label="`Preço por ${unitLabel || 'unidade'}`" :error="error" required>
        <BaseDecimalInput
          :key="unit ?? 'none'"
          :model-value="cost"
          :places="4"
          suffix="R$"
          name="cost"
          placeholder="0,00"
          :disabled="disabled"
          @update:model-value="typeCost"
        />
      </BaseField>
      <div data-part="cost-box" class="flex items-center justify-between gap-3 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
        <span class="text-text-body">Valor do ajuste</span>
        <strong data-part="cost-total" class="text-text tabular-nums">{{ formatMoney(total) }}</strong>
      </div>
    </template>

    <div v-else data-part="cost-box" class="flex flex-col gap-1 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
      <div class="flex items-center justify-between gap-3">
        <span class="text-text-body">
          {{ outgoingTitle }}<template v-if="hasQuantity && averageTyped !== null">
            · {{ formatDecimal(quantity) }} {{ unitLabel }} × R$ {{ formatDecimal(averageTyped, { minPlaces: 2, maxPlaces: 4 }) }}</template
          >
        </span>
        <strong data-part="cost-total" class="text-text tabular-nums">{{ formatMoney(outgoingValue) }}</strong>
      </div>
      <!-- text-body: text-muted on surface-subtle is 4.34:1, below AA -->
      <p class="text-xs text-text-body">Baixa pelo custo médio</p>
    </div>

    <p v-if="warning" data-part="price-warning" role="status" class="text-sm font-medium text-danger-text">{{ warning }}</p>
  </div>
</template>
