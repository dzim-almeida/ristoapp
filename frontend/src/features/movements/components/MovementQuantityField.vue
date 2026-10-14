<script setup lang="ts">
import { ArrowLeftRight } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton, BaseDecimalInput, BaseField, BaseSelect, type SelectOption } from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { DEFAULT_UNIT_MARK, NO_ACTIVE_PACKAGES_HINT, PACKAGE_VALUE_PREFIX, UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { MovementKind } from '../schemas/movement-form.schema'
import type { MovementItem, Unit } from '../types'
import { displayPerInput, inputToDisplay, type MovementInput } from '../utils'

const {
  item,
  kind,
  unit,
  packageId,
  quantity,
  label,
  outgoing,
  disabled = false,
  error,
  inputError,
} = defineProps<{
  /** The chosen item (display unit, base unit, balance and packages); null before the choice. */
  item: MovementItem | null
  /** Only an entry is offered the packages (decision 41). */
  kind: MovementKind
  unit: Unit | null
  packageId: string | null
  quantity: string | null
  /** "Entrada", "Saída", "Perda" or "Ajuste": the start of the preview. */
  label: string
  /** Saída, Perda and Ajuste "Retirar": the preview subtracts and "Tudo" shows. */
  outgoing: boolean
  disabled?: boolean
  error?: string
  /** Error of the unit or package choice. */
  inputError?: string
}>()

const emit = defineEmits<{
  'update:unit': [unit: Unit | null]
  'update:packageId': [packageId: string | null]
  'update:quantity': [quantity: string | null]
}>()

const isEntry = computed(() => kind === 'purchase')
const unitLabel = (value: Unit) => UNIT_LABELS[value] ?? value
const activePackages = computed(() => (isEntry.value && item ? item.packages.filter((option) => option.is_active) : []))
const chosen = computed(() => activePackages.value.find((option) => option.id === packageId) ?? null)
const input = computed<MovementInput | null>(() => (chosen.value ? { package: chosen.value } : unit ? { unit } : null))

/** What one typed unit or package is worth in the display unit, as the user reads it: "12 kg". */
function stockText(value: MovementInput): string {
  if (!item) return ''
  return `${formatDecimal(displayPerInput(value, item), { maxPlaces: 4 })} ${unitLabel(item.unit)}`
}

// The stock unit first and marked (as the Figma), then the active packages of an entry
const options = computed<SelectOption[]>(() => {
  if (!item) return []
  const units = UNITS_BY_BASE[item.base_unit].map((option) =>
    option.value === item.unit ? { ...option, label: `${option.label}${DEFAULT_UNIT_MARK}` } : option,
  )
  const packages = activePackages.value.map((option) => ({
    value: `${PACKAGE_VALUE_PREFIX}${option.id}`,
    label: `${option.name} (${stockText({ package: option })})`,
  }))
  return [...units, ...packages]
})
const selectValue = computed(() => (chosen.value ? `${PACKAGE_VALUE_PREFIX}${chosen.value.id}` : unit))
const noPackagesHint = computed(() =>
  isEntry.value && item && activePackages.value.length === 0 ? NO_ACTIVE_PACKAGES_HINT : undefined,
)

// g and ml take whole numbers only (decision 22, revision 1); packages too (decision 41)
const places = computed(() => (chosen.value || unit === 'g' || unit === 'ml' ? 0 : 3))

const moved = computed(() =>
  item && input.value && quantity !== null ? inputToDisplay(quantity, input.value, item) : null,
)
const newBalance = computed(() =>
  item && moved.value !== null ? addDecimal(item.stock, outgoing ? `-${moved.value}` : moved.value, 3) : null,
)
const insufficient = computed(() => outgoing && newBalance.value !== null && compareDecimal(newBalance.value, '0') < 0)

const preview = computed(() => {
  if (!item || quantity === null || compareDecimal(quantity, '0') <= 0 || newBalance.value === null) return null
  if (insufficient.value) return `Saldo insuficiente: disponível ${formatDecimal(item.stock)} ${unitLabel(item.unit)}`
  const sign = outgoing ? '-' : '+'
  const typed = chosen.value
    ? `${formatDecimal(quantity)} ${chosen.value.name} (${formatDecimal(moved.value)} ${unitLabel(item.unit)})`
    : `${formatDecimal(quantity)} ${unitLabel(unit as Unit)}`
  return `${label}: ${sign}${typed} · Novo saldo: ${formatDecimal(newBalance.value)} ${unitLabel(item.unit)}`
})

// A new unit or package clears the quantity: a mask of 0 places over "1,500" would round it silently
function choose(value: string | null): void {
  if (!value || value === selectValue.value) return
  if (value.startsWith(PACKAGE_VALUE_PREFIX)) {
    emit('update:packageId', value.slice(PACKAGE_VALUE_PREFIX.length))
    emit('update:unit', null)
  } else {
    emit('update:unit', value as Unit)
    emit('update:packageId', null)
  }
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
  <div class="flex flex-col gap-3">
    <BaseField :label="isEntry ? 'Tipo de embalagem / unidade' : 'Unidade'" :hint="noPackagesHint" :error="inputError">
      <BaseSelect :model-value="selectValue" :options="options" :disabled="disabled || !item" @update:model-value="choose" />
    </BaseField>
    <div
      v-if="chosen && item"
      data-part="equivalence"
      class="flex items-center gap-2 rounded-xl border border-border/70 bg-surface-muted p-3 text-2xs text-text-body"
    >
      <!-- Figma 317:1079: 11 px text on slate-50; the strong part in slate-800 has no token: text-text -->
      <ArrowLeftRight class="size-4 shrink-0" aria-hidden="true" />
      <p>
        Equivalência:
        <strong class="font-semibold text-text">1 {{ chosen.name }} = {{ stockText({ package: chosen }) }}</strong>
        no estoque
      </p>
    </div>
    <BaseField :label="chosen ? 'Quantidade de embalagens' : 'Quantidade'" :error="error" required>
      <!-- Remounted with the unit or package: the input takes its places only when mounted -->
      <BaseDecimalInput
        :key="chosen?.id ?? unit ?? 'none'"
        :model-value="quantity"
        :places="places"
        :suffix="!chosen && unit ? unitLabel(unit) : undefined"
        name="quantity"
        placeholder="0"
        :disabled="disabled"
        @update:model-value="emit('update:quantity', $event)"
      />
    </BaseField>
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
