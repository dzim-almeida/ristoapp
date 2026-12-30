<script setup lang="ts">
import { CircleDollarSign } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseBadge, BaseDecimalInput, BaseField, BaseSectionHeader, type BadgeTone } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'
import type { FinalDishFinancials, MarginBand } from '../types'
import { formatPercent } from '../utils'
import FinancialCard from './FinancialCard.vue'
import MarginBar from './MarginBar.vue'
import MissingCostsAlert from './MissingCostsAlert.vue'

const {
  form,
  financials,
  missingCosts = [],
  showOtherFees = false,
  stale = false,
  failed = false,
  serverErrors,
  submitted,
} = defineProps<{
  form: RecipeForm
  /** The preview, or the saved recipe until the first change; null before any cost. */
  financials: FinalDishFinancials | null
  /** Names of the ingredients without cost. */
  missingCosts?: string[]
  /** An old recipe with other fees: a part of the total to see and to zero (Tech-spec 37 §6.1). */
  showOtherFees?: boolean
  /** A new preview is on its way: the values shown are the previous ones. */
  stale?: boolean
  /** The last preview failed (network): the values shown are older. */
  failed?: boolean
  serverErrors: RecipeFieldErrors
  submitted: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const markup = form.useStore((state) => state.values.markup)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const money = (value: string | null | undefined) => formatMoney(value ?? null)
const markupBadge = computed(() => (markup.value ? `Markup ${formatDecimal(markup.value, { maxPlaces: 2 })}x` : undefined))

const profitNegative = computed(() => financials?.profit != null && compareDecimal(financials.profit, '0') < 0)
const MARGIN_BADGE_TONES: Record<MarginBand, BadgeTone> = { target: 'success', regular: 'amber', critical: 'danger' }

type MoneyField = 'laborCost' | 'additionalCosts' | 'otherFees'
const inputCards = computed<{ name: MoneyField; label: string; hint: string }[]>(() => [
  { name: 'laborCost', label: 'Mão de obra (opcional)', hint: 'Custo estimado de preparo' },
  { name: 'additionalCosts', label: 'Gastos adicionais (opcional)', hint: 'Embalagem, gás e energia' },
  ...(showOtherFees ? [{ name: 'otherFees' as const, label: 'Outros valores', hint: 'De um cadastro antigo. Zere se não usa mais.' }] : []),
])
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-financials-title">
    <BaseSectionHeader
      id="recipe-financials-title"
      title="Dados Financeiros da Ficha"
      description="Custos, markup, preço de venda e margem de lucro do prato."
      :icon="CircleDollarSign"
    />

    <BaseAlert v-if="failed" tone="danger" live>Não foi possível atualizar os custos.</BaseAlert>
    <MissingCostsAlert :names="missingCosts" dish />

    <!-- The parts of the total, then the total and the price: two rows of three, or a first row of four
         with the fees of an old recipe; the computed values dim while a new preview is on its way -->
    <div data-part="financial-cards" class="grid grid-cols-1 gap-4 sm:grid-cols-2" :class="[showOtherFees ? 'lg:grid-cols-4' : 'lg:grid-cols-3', stale && 'opacity-60']">
      <FinancialCard label="Custo dos insumos" badge="Auto" hint="Soma dos insumos listados">
        <p data-part="ingredients-cost" class="font-mono text-base font-semibold text-text">{{ money(financials?.ingredients_cost) }}</p>
      </FinancialCard>
      <form.Field v-for="card in inputCards" :key="card.name" :name="card.name">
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
              :invalid="Boolean(message(field.state.meta, card.name))"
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
      <FinancialCard label="Custo total" :hint="`Insumos + Mão de obra + Gastos${showOtherFees ? ' + Outros valores' : ''}`" look="total">
        <p data-part="consolidated-cost" class="font-mono text-base font-semibold text-danger">{{ money(financials?.consolidated_cost) }}</p>
      </FinancialCard>
      <form.Field name="markup">
        <template #default="{ field }">
          <FinancialCard label="Markup sugerido" hint="Multiplicador sobre custo" look="input" :error="message(field.state.meta, 'markup')" data-field="markup">
            <BaseDecimalInput
              :model-value="field.state.value"
              name="markup"
              aria-label="Markup sugerido"
              aria-required="true"
              :places="2"
              fixed
              suffix="x"
              placeholder="2,80"
              :invalid="Boolean(message(field.state.meta, 'markup'))"
              @update:model-value="
                (value) => {
                  field.handleChange(value)
                  emit('edited', 'markup')
                }
              "
              @blur="field.handleBlur"
            />
          </FinancialCard>
        </template>
      </form.Field>
      <FinancialCard label="Preço sugerido" :badge="markupBadge" hint="Preço ideal sugerido">
        <p data-part="suggested-price" class="font-mono text-base font-semibold text-text">{{ money(financials?.suggested_price) }}</p>
      </FinancialCard>
    </div>

    <!-- Price and profit (Figma 398:897) -->
    <div class="grid grid-cols-1 gap-4 rounded-xl border border-border bg-app-background p-4 md:grid-cols-12 md:items-center">
      <form.Field name="menuPrice">
        <template #default="{ field }">
          <div data-field="menuPrice" class="md:col-span-5">
            <BaseField label="Preço de venda" :error="message(field.state.meta, 'menuPrice')" required>
              <BaseDecimalInput
                :model-value="field.state.value"
                name="menuPrice"
                :places="2"
                fixed
                suffix="R$"
                placeholder="0,00"
                :invalid="Boolean(message(field.state.meta, 'menuPrice'))"
                @update:model-value="
                  (value) => {
                    field.handleChange(value)
                    emit('edited', 'menuPrice')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
      <div
        data-part="profit"
        class="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-border bg-surface p-4 md:col-span-7"
        :class="stale && 'opacity-60'"
      >
        <div class="flex min-w-0 flex-col gap-0.5">
          <p class="text-2xs font-bold tracking-wide text-text-muted uppercase">Lucro líquido unitário</p>
          <p class="flex flex-wrap items-baseline gap-2">
            <span class="font-mono text-lg font-semibold" :class="financials?.profit == null ? 'text-text-muted' : profitNegative ? 'text-danger' : 'text-success-text'">
              {{ money(financials?.profit) }}
            </span>
            <span class="text-2xs font-medium text-text-muted">/ prato vendido</span>
          </p>
        </div>
        <div class="flex flex-col items-end gap-1">
          <BaseBadge
            v-if="financials?.margin_percent != null && financials.margin_band"
            :tone="MARGIN_BADGE_TONES[financials.margin_band]"
            shape="pill"
            class="font-bold"
          >
            {{ formatPercent(financials.margin_percent) }} de margem de lucro
          </BaseBadge>
          <p class="font-mono text-2xs text-text-muted">Custo Total: {{ money(financials?.consolidated_cost_per_portion) }}</p>
        </div>
      </div>
    </div>

    <MarginBar :financials="financials" :incomplete="missingCosts.length > 0" />
  </section>
</template>
