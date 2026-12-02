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

const { form, financials, portions, stale = false, failed = false, serverErrors, submitted, markupPlaceholder = '2,80' } = defineProps<{
  form: RecipeForm
  /** The preview, or the saved recipe until the first change; null before any cost. */
  financials: FinalDishFinancials | null
  /** Valid portions of the form, for the badge; null while invalid. */
  portions: number | null
  /** A new preview is on its way: the values shown are the previous ones. */
  stale?: boolean
  /** The last preview failed (network): the values shown are older. */
  failed?: boolean
  serverErrors: RecipeFieldErrors
  submitted: boolean
  /** The restaurant markup, as the empty field's hint (Tech-spec 18): "2,80" by default. */
  markupPlaceholder?: string
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const markup = form.useStore((state) => state.values.markup)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const money = (value: string | null | undefined) => formatMoney(value ?? null)
const portionsBadge = computed(() => (portions === null ? undefined : portions === 1 ? '1 porção' : `${portions} porções`))
const markupBadge = computed(() => (markup.value ? `Markup ${formatDecimal(markup.value, { maxPlaces: 2 })}x` : undefined))

const profitNegative = computed(() => financials?.profit != null && compareDecimal(financials.profit, '0') < 0)
const MARGIN_BADGE_TONES: Record<MarginBand, BadgeTone> = { target: 'success', regular: 'amber', critical: 'danger' }

type MoneyField = 'laborCost' | 'additionalCosts'
const INPUT_CARDS: { name: MoneyField; label: string; hint: string }[] = [
  { name: 'laborCost', label: 'Mão de obra (opcional)', hint: 'Custo estimado de preparo' },
  { name: 'additionalCosts', label: 'Gastos adicionais (opcional)', hint: 'Embalagem, gás e energia' },
]
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-financials-title">
    <BaseSectionHeader
      id="recipe-financials-title"
      title="Dados Financeiros da Ficha"
      description="Controle de custos, formação de preços, markup e margem de contribuição da receita."
      :icon="CircleDollarSign"
    />

    <BaseAlert v-if="failed" tone="danger" live>Não foi possível atualizar os custos.</BaseAlert>

    <!-- Eight cards in two rows of four (Figma 398:821, 398:860); the computed values dim while a
         new preview is on its way -->
    <div data-part="financial-cards" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4" :class="stale && 'opacity-60'">
      <FinancialCard label="Custo dos insumos" badge="Auto" hint="Soma dos insumos listados">
        <p data-part="ingredients-cost" class="font-mono text-base font-semibold text-text">{{ money(financials?.ingredients_cost) }}</p>
      </FinancialCard>
      <FinancialCard label="Custo por porção" :badge="portionsBadge" hint="Dividido pelas porções">
        <p data-part="cost-per-portion" class="font-mono text-base font-semibold text-text">{{ money(financials?.cost_per_portion) }}</p>
      </FinancialCard>
      <form.Field v-for="card in INPUT_CARDS.slice(0, 2)" :key="card.name" :name="card.name">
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
      <!-- "Outras taxas" opens the second row, as the Figma -->
      <form.Field name="otherFees">
        <template #default="{ field }">
          <FinancialCard label="Outras taxas (opcional)" hint="Taxa de maquininha, perdas" look="input" :error="message(field.state.meta, 'otherFees')" data-field="otherFees">
            <BaseDecimalInput
              :model-value="field.state.value"
              name="otherFees"
              aria-label="Outras taxas (opcional)"
              :places="2"
              fixed
              suffix="R$"
              placeholder="0,00"
              @update:model-value="
                (value) => {
                  field.handleChange(value)
                  emit('edited', 'otherFees')
                }
              "
              @blur="field.handleBlur"
            />
          </FinancialCard>
        </template>
      </form.Field>
      <FinancialCard label="Custo total consolidado" hint="Insumos + Mão de obra + Gastos + Taxas" look="total">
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
              :placeholder="markupPlaceholder"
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
            <BaseField label="Preço no cardápio" :error="message(field.state.meta, 'menuPrice')" required>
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
            <span class="font-mono text-lg font-semibold" :class="profitNegative ? 'text-danger' : 'text-success-text'">
              {{ money(financials?.profit) }}
            </span>
            <span class="text-2xs font-medium text-text-muted">/ porção vendida</span>
          </p>
        </div>
        <div class="flex flex-col items-end gap-1">
          <BaseBadge
            v-if="financials?.margin_percent != null && financials.margin_band"
            :tone="MARGIN_BADGE_TONES[financials.margin_band]"
            shape="pill"
            class="font-bold"
          >
            {{ formatPercent(financials.margin_percent) }} de Margem Real
          </BaseBadge>
          <p class="font-mono text-2xs text-text-muted">Custo Total: {{ money(financials?.consolidated_cost_per_portion) }}</p>
        </div>
      </div>
    </div>

    <MarginBar :financials="financials" />
  </section>
</template>
