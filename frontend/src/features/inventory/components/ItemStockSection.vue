<script setup lang="ts">
import { TrendingUp } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseDecimalInput,
  BaseField,
  BaseOptionCard,
  BaseOptionCardGroup,
  BaseSectionHeader,
  BaseSegmentedControl,
  BaseSelect,
  type SelectOption,
} from '@/shared/components'
import { compareDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { UNIT_LABELS, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import { sameQuantity } from '../schemas/item-form.schema'
import type { InitialUnitChoice, ValuationMethod } from '../types'
import { basePreview } from '../utils'
import StockRangeFields from './StockRangeFields.vue'

const { form, serverErrors, submitted, showValuation = true } = defineProps<{
  form: ItemForm
  serverErrors: ItemFieldErrors
  submitted: boolean
  /** The base unit change keeps the rule (Inventory 08 §9.7). */
  showValuation?: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const unit = form.useStore((state) => state.values.unit)
const packages = form.useStore((state) => state.values.packages)
const quantity = form.useStore((state) => state.values.initialQuantity)
const initialUnit = form.useStore((state) => state.values.initialUnit)
const costMode = form.useStore((state) => state.values.costMode)
const initialCost = form.useStore((state) => state.values.initialCost)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

// The cost hint repeats the error of the initial stock beside it: only one shows
const quantityMeta = form.useStore((state) => state.fieldMeta.initialQuantity)
const quantityError = computed(() => (quantityMeta.value ? message(quantityMeta.value, 'initialQuantity') : undefined))

// --- initial stock -----------------------------------------------------------------------

const encode = (choice: InitialUnitChoice | null): string | null =>
  choice === null ? null : choice.kind === 'unit' ? `unit:${choice.unit}` : `package:${choice.index}`

function decode(value: string | null): InitialUnitChoice | null {
  if (!value) return null
  const [kind, rest] = value.split(':')
  if (kind === 'package') return { kind: 'package', index: Number(rest) }
  const option = UNIT_OPTIONS.find((candidate) => candidate.value === rest)
  return option ? { kind: 'unit', unit: option.value } : null
}

/** Units of the same quantity and the named packages of the list ("Lata"). */
const initialUnitOptions = computed<SelectOption[]>(() => {
  if (!unit.value) return []
  const current = unit.value
  const units = UNIT_OPTIONS.filter((option) => sameQuantity(option.value, current)).map((option) => ({
    value: `unit:${option.value}`,
    label: UNIT_LABELS[option.value],
  }))
  const named = packages.value
    .map((row, index) => ({ value: `package:${index}`, label: row.name.trim() }))
    .filter((option) => option.label)
  return [...units, ...named]
})

/** Base factor of the chosen unit or package, as decimal text. */
const chosenFactor = computed<string | null>(() => {
  const choice = initialUnit.value
  if (!choice) return null
  if (choice.kind === 'unit') return UNIT_TO_BASE[choice.unit].factor
  const row = packages.value[choice.index]
  if (!row?.factorQuantity || !row.factorUnit) return null
  return multiplyDecimal(row.factorQuantity, UNIT_TO_BASE[row.factorUnit].factor, 4)
})

const stockPreview = computed(() => {
  if (!unit.value || quantity.value === null || !chosenFactor.value) return null
  return `= ${basePreview(quantity.value, chosenFactor.value, UNIT_TO_BASE[unit.value].base)} no estoque`
})

// --- cost --------------------------------------------------------------------------------

const hasStock = computed(() => quantity.value !== null && compareDecimal(quantity.value, '0') > 0)

/** "kg", "L" or the package name ("lata"); "unidade" without a choice. */
const priceUnit = computed(() => {
  const choice = initialUnit.value
  if (choice?.kind === 'unit') return UNIT_LABELS[choice.unit]
  if (choice?.kind === 'package') return packages.value[choice.index]?.name.trim().toLowerCase() || 'unidade'
  return 'unidade'
})

const costModes = computed(() => [
  { value: 'total', label: 'Valor total' },
  { value: 'unit_price', label: `Preço por ${priceUnit.value}` },
])

/** Same rounding as the API (Inventory 07 D7): what the screen shows is what is saved. */
const totalPreview = computed(() => {
  if (costMode.value !== 'unit_price' || !initialCost.value || !hasStock.value || quantity.value === null) return null
  return `Valor total: ${formatMoney(multiplyDecimal(initialCost.value, quantity.value, 2))}`
})

function setCostMode(mode: string): void {
  // A total is not a unit price: switching clears the typed cost (D5)
  form.setFieldValue('costMode', mode as 'total' | 'unit_price')
  form.setFieldValue('initialCost', null)
}

const VALUATION_OPTIONS: { value: ValuationMethod; title: string; description: string }[] = [
  { value: 'moving_average', title: 'Custo médio', description: 'Média do custo das entradas, ponderada pelo saldo' },
  { value: 'last_purchase', title: 'Última compra', description: 'Custo da entrada mais recente' },
]
</script>

<template>
  <section class="flex flex-col gap-5">
    <BaseSectionHeader
      title="Estoque & Valoração"
      description="Estoque inicial, custo e limites de reposição."
      :icon="TrendingUp"
    />

    <form.Field v-if="showValuation" name="valuationMethod">
      <template #default="{ field }">
        <div data-field="valuationMethod">
          <p id="valuation-legend" class="mb-2 text-xs font-semibold tracking-wider text-text-body uppercase">Método de valoração</p>
          <BaseOptionCardGroup
            :model-value="field.state.value"
            :columns="2"
            aria-labelledby="valuation-legend"
            @update:model-value="(value) => value && field.handleChange(value as ValuationMethod)"
          >
            <BaseOptionCard
              v-for="option in VALUATION_OPTIONS"
              :key="option.value"
              :value="option.value"
              :title="option.title"
              :description="option.description"
              tone="brand"
            />
          </BaseOptionCardGroup>
        </div>
      </template>
    </form.Field>

    <!-- Stock first: the cost beside it is enabled once the initial stock is filled. From
         1024 px the two halves share one line; below it, the cost goes under the stock -->
    <div data-part="stock-cost-row" class="grid grid-cols-1 items-start gap-5 lg:grid-cols-2">
      <!-- A narrow unit (120 px): kg, g, L, ml, un or a package name, truncated if long -->
      <div class="grid grid-cols-[minmax(0,1fr)_7.5rem] items-start gap-3">
        <form.Field name="initialQuantity">
          <template #default="{ field }">
            <div class="flex flex-col gap-1.5" data-field="initialQuantity">
              <BaseField label="Estoque inicial" :error="message(field.state.meta, 'initialQuantity')" required>
                <BaseDecimalInput
                  :model-value="field.state.value"
                  name="initialQuantity"
                  :places="3"
                  placeholder="0"
                  :disabled="!unit"
                  @update:model-value="
                    (value) => {
                      field.handleChange(value)
                      emit('edited', 'initialQuantity')
                      if (value === null || compareDecimal(value, '0') <= 0) form.setFieldValue('initialCost', null)
                    }
                  "
                  @blur="field.handleBlur"
                />
              </BaseField>
              <p v-if="!unit" class="text-xs text-text-muted">Escolha a unidade de medida para informar o estoque e o custo.</p>
              <p v-else-if="stockPreview" data-part="stock-preview" class="text-xs text-text-muted">{{ stockPreview }}</p>
            </div>
          </template>
        </form.Field>
        <form.Field name="initialUnit">
          <template #default="{ field }">
            <div data-field="initialUnit">
              <BaseField label="Unidade" :error="message(field.state.meta, 'initialUnit')" required>
                <BaseSelect
                  :model-value="encode(field.state.value)"
                  :options="initialUnitOptions"
                  placeholder="Unidade"
                  :disabled="!unit"
                  :invalid="Boolean(message(field.state.meta, 'initialUnit'))"
                  @update:model-value="
                    (value) => {
                      field.handleChange(decode(value))
                      field.handleBlur()
                      emit('edited', 'initialUnit')
                    }
                  "
                />
              </BaseField>
            </div>
          </template>
        </form.Field>
      </div>
      <form.Field name="initialCost">
        <template #default="{ field }">
          <div class="flex flex-col gap-1.5" data-field="initialCost">
            <!-- One line: the input, and beside it how the cost is given. The mode skips the
                 label height (16 px + gap 8 px) so it lines up with the input -->
            <div data-part="cost-line" class="grid grid-cols-1 items-start gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
              <BaseField label="Custo inicial" :error="message(field.state.meta, 'initialCost')" :required="hasStock">
                <BaseDecimalInput
                  :key="costMode"
                  :model-value="field.state.value"
                  name="initialCost"
                  :places="costMode === 'total' ? 2 : 4"
                  :fixed="costMode === 'total'"
                  suffix="R$"
                  placeholder="0,00"
                  :disabled="!hasStock"
                  @update:model-value="
                    (value) => {
                      field.handleChange(value)
                      emit('edited', 'initialCost')
                    }
                  "
                  @blur="field.handleBlur"
                />
              </BaseField>
              <BaseSegmentedControl
                :model-value="costMode"
                :options="costModes"
                legend="Forma do custo inicial"
                block
                :disabled="!unit"
                class="sm:mt-6"
                @update:model-value="setCostMode"
              />
            </div>
            <p v-if="unit && !hasStock && !quantityError" class="text-xs text-text-muted">Informe o estoque inicial para registrar o custo.</p>
            <p v-else-if="totalPreview" data-part="total-preview" class="text-xs text-text-muted">{{ totalPreview }}</p>
          </div>
        </template>
      </form.Field>
    </div>

    <StockRangeFields :form="form" :server-errors="serverErrors" :submitted="submitted" @edited="(field) => emit('edited', field)" />
  </section>
</template>
