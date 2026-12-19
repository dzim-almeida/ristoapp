<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { Info } from '@lucide/vue'
import { BaseDecimalInput, BaseField, BaseSegmentedControl, type SegmentedOption } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { CostMode, Direction, MovementKind } from '../schemas/movement-form.schema'
import type { EntrySupplier, MovementItem, MovementPackage, Unit } from '../types'
import { displayPerInput, formatUnitCost, priceDeviation, supplierPriceChange, toUnit } from '../utils'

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
  supplier = null,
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
  /** The supplier chosen for the Entrada: the cost may change its price (Transactions 23). */
  supplier?: EntrySupplier | null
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

// --- the price of the supplier of the Entrada (Transactions 23 §3.3): a notice, never a block -------
/** The cost per display unit of the item, the conversion of "Equivale a" (display only, D3 of Transactions 10). */
const perDisplay = computed(() => {
  if (price.value === null || displayPerTyped.value === null) return null
  return (Number(price.value) / Number(displayPerTyped.value)).toFixed(4)
})
const supplierNotice = computed(() => {
  if (!isPurchase.value || !supplier) return null
  const change = supplierPriceChange(perDisplay.value, supplier.price)
  if (!change) return null
  const to = formatUnitCost(change.to, itemUnitLabel.value)
  const from = change.from === null ? null : formatUnitCost(change.from, itemUnitLabel.value)
  return from === null
    ? `Esta entrada define o preço de ${supplier.supplier.name}: ${to}.`
    : `O preço de ${supplier.supplier.name} passa de ${from} para ${to}.`
})

// --- outgoing movements: read-only, by the average cost (decision 23) ----------------------------
const outgoingTitle = computed(() =>
  kind === 'waste' ? 'Valor total da perda' : kind === 'stock_adjustment' ? 'Valor do ajuste' : 'Valor total da saída',
)
const outgoingValue = computed(() => {
  if (!hasQuantity.value || !item || !unit || item.average_cost === null) return null
  return multiplyDecimal(toUnit(quantity as string, unit, item.unit), item.average_cost, 2)
})

const money4 = (value: string) => `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 4 })}`

// One value box for the three cases, as the Figma (317:1142 and 317:529, Transactions 10 §9.5):
// the R$ tile, the title with the breakdown under it, the amount and its caption at the right
const box = computed(() => {
  if (isPurchase.value) {
    const breakdown =
      costMode === 'total'
        ? `Preço por ${inputLabel.value || 'unidade'} · ${price.value !== null ? money4(price.value) : '—'}`
        : hasQuantity.value && cost !== null
          ? `${formatDecimal(quantity)} ${inputLabel.value} × ${money4(cost)}`
          : null
    return {
      outgoing: false,
      title: 'Valor total da entrada',
      breakdown,
      amount: formatMoney(costMode === 'total' ? cost : total.value),
      caption: 'Custo atualizado',
    }
  }
  if (isIncrease.value) {
    return {
      outgoing: false,
      title: 'Valor do ajuste',
      breakdown: hasQuantity.value && cost !== null ? `${formatDecimal(quantity)} ${unitLabel.value} × ${money4(cost)}` : null,
      amount: formatMoney(total.value),
      caption: 'Custo atualizado',
    }
  }
  return {
    outgoing: true,
    title: outgoingTitle.value,
    breakdown:
      hasQuantity.value && averageTyped.value !== null
        ? `${formatDecimal(quantity)} ${unitLabel.value} × ${money4(averageTyped.value)}`
        : null,
    amount: formatMoney(outgoingValue.value),
    caption: 'Baixa pelo custo médio',
  }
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
          wrap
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
    </template>

    <!-- A package name never pushes the amount out: the title and the breakdown are two lines -->
    <div
      data-part="cost-box"
      class="flex items-center justify-between gap-3 rounded-xl border border-border/80 bg-surface-muted p-3.5"
    >
      <div class="flex min-w-0 items-center gap-3">
        <span
          data-part="cost-tile"
          aria-hidden="true"
          :class="[
            'flex size-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold',
            box.outgoing ? 'bg-danger-soft text-danger-text' : 'bg-success-soft text-success-text',
          ]"
        >
          R$
        </span>
        <div class="flex min-w-0 flex-col">
          <span class="text-xs font-semibold text-text">{{ box.title }}</span>
          <!-- text-body: text-muted on surface-muted falls below 4.5:1 in 11 px -->
          <span v-if="box.breakdown" data-part="cost-breakdown" class="text-2xs text-text-body">{{ box.breakdown }}</span>
        </div>
      </div>
      <div class="flex shrink-0 flex-col items-end">
        <strong data-part="cost-total" class="text-sm font-bold text-text tabular-nums">{{ box.amount }}</strong>
        <span :class="['text-2xs font-medium', box.outgoing ? 'text-danger-text' : 'text-success-text']">{{ box.caption }}</span>
      </div>
    </div>

    <p v-if="warning" data-part="price-warning" role="status" class="text-sm font-medium text-danger-text">{{ warning }}</p>
    <p v-if="supplierNotice" data-part="supplier-price-notice" role="status" class="flex items-start gap-1.5 text-xs text-text-muted">
      <Info class="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
      <span>{{ supplierNotice }}</span>
    </p>
  </div>
</template>
