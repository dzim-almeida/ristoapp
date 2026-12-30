<script setup lang="ts">
import { CircleDollarSign } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseDecimalInput, BaseSectionHeader } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'
import type { SubRecipeFinancials } from '../types'
import FinancialCard from './FinancialCard.vue'
import MissingCostsAlert from './MissingCostsAlert.vue'

const { form, financials, portions, missingCosts = [], stale = false, failed = false, serverErrors, submitted } = defineProps<{
  form: RecipeForm
  /** The preview, or the saved recipe until the first change; null before any cost. */
  financials: SubRecipeFinancials | null
  /** Valid portions (doses) of the form, for the badge; null while invalid. */
  portions: number | null
  /** Names of the ingredients without cost. */
  missingCosts?: string[]
  stale?: boolean
  failed?: boolean
  serverErrors: RecipeFieldErrors
  submitted: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const controlUnit = form.useStore((state) => state.values.controlUnit)
const yieldQuantity = form.useStore((state) => state.values.yieldQuantity)
const unit = computed(() => (controlUnit.value ? UNIT_LABELS[controlUnit.value] : ''))

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const money = (value: string | null | undefined) => formatMoney(value ?? null)
const portionsBadge = computed(() => (portions === null ? undefined : portions === 1 ? '1 porção' : `${portions} porções`))

const batchHint = computed(() => (yieldQuantity.value ? `Lote de ${formatDecimal(yieldQuantity.value)} ${unit.value}` : 'Informe o rendimento'))
const portionHint = computed(() => `Insumos por porção: ${money(financials?.cost_per_portion)}`)

const INPUT_CARDS = [
  { name: 'laborCost', label: 'Mão de obra do lote (opcional)', hint: 'Preparo, cocção e resfriamento' },
  { name: 'lossesCost', label: 'Perdas (opcional)', hint: 'Evaporação já calculada no FC' },
] as const
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="sub-recipe-financials-title">
    <BaseSectionHeader
      id="sub-recipe-financials-title"
      title="Dados Financeiros do Preparo"
      description="Custo do lote, por unidade e por porção."
      :icon="CircleDollarSign"
    />

    <BaseAlert v-if="failed" tone="danger" live>Não foi possível atualizar os custos.</BaseAlert>
    <MissingCostsAlert :names="missingCosts" />

    <!-- The parts of the cost in a row, the results in the other (Tech-spec 37 §6.3); no price, markup
         nor margin (decision 22) -->
    <div data-part="financial-cards" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" :class="stale && 'opacity-60'">
      <FinancialCard label="Custo dos insumos" badge="Auto" hint="Soma dos insumos listados">
        <p data-part="ingredients-cost" class="font-mono text-base font-semibold text-text">{{ money(financials?.ingredients_cost) }}</p>
      </FinancialCard>
      <form.Field v-for="card in INPUT_CARDS" :key="card.name" :name="card.name">
        <template #default="{ field }">
          <FinancialCard :label="card.label" :hint="card.hint" look="input" :error="message(field.state.meta, card.name)" :data-field="card.name">
            <BaseDecimalInput
              :model-value="field.state.value"
              :name="card.name"
              :aria-label="card.label"
              :places="2"
              fixed
              suffix="R$"
              placeholder="0,00"
              @update:model-value="
                (value) => {
                  field.handleChange(value)
                  emit('edited', card.name)
                }
              "
              @blur="field.handleBlur"
            />
          </FinancialCard>
        </template>
      </form.Field>
      <FinancialCard label="Custo total" hint="Insumos + Mão de obra + Perdas" look="total">
        <p data-part="consolidated-cost" class="font-mono text-base font-semibold text-danger">{{ money(financials?.consolidated_cost) }}</p>
      </FinancialCard>
      <FinancialCard label="Custo por" :unit="unit" :hint="batchHint">
        <p data-part="cost-per-unit" class="font-mono text-base font-semibold text-text">{{ money(financials?.cost_per_unit) }}</p>
      </FinancialCard>
      <FinancialCard label="Custo por porção" :badge="portionsBadge" :hint="portionHint">
        <p data-part="cost-per-dose" class="font-mono text-base font-semibold text-text">{{ money(financials?.cost_per_dose) }}</p>
      </FinancialCard>
    </div>
  </section>
</template>
