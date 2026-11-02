<script setup lang="ts">
import { ArrowDownLeft, ArrowLeftRight, Check, CircleAlert, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDecimalInput, BaseField, BaseSelect, type SelectOption } from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { DEFAULT_UNIT_MARK, NO_ACTIVE_PACKAGES_HINT, PACKAGE_VALUE_PREFIX, UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { MovementKind } from '../schemas/movement-form.schema'
import type { MovementItem, Unit } from '../types'
import { applyShortcut, displayPerInput, inputToDisplay, type MovementInput } from '../utils'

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

/**
 * Perda and Ajuste "Retirar" may take the balance under the production reservations: they record
 * physical facts, so a warning, never a block (decision 5, Transactions 12 D3).
 */
const belowReserved = computed(() => {
  if (!item || !outgoing || kind === 'production_use' || insufficient.value || newBalance.value === null) return null
  if (compareDecimal(item.reserved_quantity, '0') <= 0 || compareDecimal(newBalance.value, item.reserved_quantity) >= 0) return null
  return `O saldo ficará abaixo do reservado para produção (${formatDecimal(item.reserved_quantity)} ${unitLabel(item.unit)}). As ordens pendentes podem não conseguir concluir.`
})

/** The unit or package the quantity is in, beside its label (Figma 317:1089). */
const selectedLabel = computed(() => chosen.value?.name ?? (unit ? unitLabel(unit) : ''))

// The preview box of the Figma (317:1104 and 317:506, Transactions 10 §9.4): green for entries,
// red for outgoing ones and for a balance too small
const preview = computed(() => {
  if (!item || quantity === null || compareDecimal(quantity, '0') <= 0 || newBalance.value === null) return null
  if (insufficient.value) {
    return {
      tone: 'danger',
      icon: CircleAlert,
      lead: `Saldo insuficiente: disponível ${formatDecimal(item.stock)} ${unitLabel(item.unit)}`,
      value: null,
      balance: null,
    }
  }
  const typed = chosen.value
    ? `${formatDecimal(quantity)} ${chosen.value.name} (${formatDecimal(moved.value)} ${unitLabel(item.unit)})`
    : `${formatDecimal(quantity)} ${unitLabel(unit as Unit)}`
  return {
    tone: outgoing ? 'danger' : 'success',
    icon: outgoing ? ArrowDownLeft : Check,
    lead: `${label} ${label === 'Ajuste' ? 'calculado' : 'calculada'}:`,
    value: `${outgoing ? '-' : '+'}${typed}`,
    balance: `${formatDecimal(newBalance.value)} ${unitLabel(item.unit)}`,
  }
})

// --- shortcuts (Figma 317:1112 and 317:516): each one adds to the typed quantity (D1) -----------
const steps = computed(() => (outgoing ? ['1', '5', '10'] : ['1', '5', '10', '25']))
const CHIP =
  'h-6 rounded-lg bg-surface-subtle px-2 text-2xs font-medium text-text-body transition-colors outline-none ' +
  'hover:bg-surface-strong hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring ' +
  'disabled:cursor-not-allowed disabled:opacity-60 motion-reduce:transition-none'
function addStep(step: string): void {
  emit('update:quantity', applyShortcut(quantity, step, places.value))
}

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

// The whole balance, exact: the engine only records whole grams and milliliters (§9.4). A Saída
// takes the free stock: the reserved part cannot leave by it (Transactions 12 D2)
function takeAll(): void {
  if (!item) return
  emit('update:unit', item.unit)
  emit('update:quantity', kind === 'production_use' ? item.free_quantity : item.stock)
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
    <BaseField :label="chosen ? 'Quantidade de embalagens' : 'Quantidade da movimentação'" :error="error" required>
      <template v-if="selectedLabel" #action>
        <span class="flex min-w-0 items-center gap-1.5 text-2xs text-text-muted">
          Unidade selecionada:
          <span
            data-part="selected-unit"
            :title="selectedLabel"
            class="max-w-32 truncate rounded bg-surface-subtle px-1.5 py-0.5 font-semibold text-text-body uppercase"
          >{{ selectedLabel }}</span>
        </span>
      </template>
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
    <div data-part="preview" aria-live="polite">
      <div
        v-if="preview"
        data-part="preview-box"
        :class="[
          'flex flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-xl border px-3 py-2.5 text-xs',
          preview.tone === 'success'
            ? 'border-success-border/60 bg-success-soft/70 text-success-text'
            : 'border-danger-border/60 bg-danger-soft text-danger-text',
        ]"
      >
        <p class="flex items-center gap-1.5 font-medium">
          <component :is="preview.icon" class="size-3.5 shrink-0" aria-hidden="true" />
          <span>{{ preview.lead }} <strong v-if="preview.value" class="font-bold">{{ preview.value }}</strong></span>
        </p>
        <!-- The hidden period makes the box one sentence for screen readers -->
        <p v-if="preview.balance" :class="preview.tone === 'success' ? undefined : 'text-text-body'">
          <span class="sr-only">. </span>Novo saldo: <strong class="font-bold text-text">{{ preview.balance }}</strong>
        </p>
      </div>
    </div>
    <div
      v-if="belowReserved"
      data-part="below-reserved"
      class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-3 text-2xs leading-relaxed text-amber"
    >
      <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <p>{{ belowReserved }}</p>
    </div>
    <!-- Small grey chips, as the Figma (317:1112 and 317:516): 24 px, the AA minimum target -->
    <div v-if="item" data-part="shortcuts" class="flex flex-wrap items-center gap-1.5">
      <span class="pr-1 text-2xs text-text-muted">Atalhos:</span>
      <button
        v-for="step in steps"
        :key="step"
        type="button"
        :class="CHIP"
        :aria-label="`Somar ${step} ${selectedLabel}`"
        :disabled="disabled"
        @click="addStep(step)"
      >
        {{ outgoing ? '-' : '+' }}{{ step }}
      </button>
      <button v-if="outgoing" type="button" :class="CHIP" :disabled="disabled" @click="takeAll">Tudo</button>
      <button type="button" :class="CHIP" aria-label="Zerar a quantidade" :disabled="disabled" @click="emit('update:quantity', null)">
        Zerar
      </button>
    </div>
  </div>
</template>
