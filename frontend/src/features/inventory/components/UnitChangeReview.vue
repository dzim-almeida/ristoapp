<script setup lang="ts">
import { ArrowLeftRight } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import { BaseActionBar, BaseButton, BaseCard, BaseField, BasePasswordInput } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { recipeError, type RecipeCorrections, type UnitChangePreview } from '../schemas/unit-change.schema'
import type { Unit } from '../types'
import { formatQuantity, formatSupplierPrice, formatUnitCost } from '../utils'
import UnitChangeRecipesTable from './UnitChangeRecipesTable.vue'

const { preview, passwordError, busy = false } = defineProps<{
  preview: UnitChangePreview
  /** Message of the API about the password. */
  passwordError?: string
  busy?: boolean
}>()

const corrections = defineModel<RecipeCorrections>('corrections', { required: true })
const password = defineModel<string>('password', { required: true })
const emit = defineEmits<{ back: []; confirm: [] }>()

const root = useTemplateRef<HTMLElement>('root')
const tried = ref(false)

const summary = computed(() => {
  const { item, new_item: created, conversion } = preview
  const hasStock = compareDecimal(item.stock, '0') > 0
  const quantities = hasStock
    ? `${formatQuantity(item.stock, item.unit)} → ${formatQuantity(created.stock, created.unit)}`
    : `1 ${UNIT_LABELS[conversion.new_unit]} = ${conversion.is_exact ? '' : 'cerca de '}${formatDecimal(conversion.equivalent_quantity)} ${UNIT_LABELS[conversion.equivalent_unit]}`
  const costs = [formatUnitCost(item.average_cost, item.unit), formatUnitCost(created.average_cost, created.unit)]
  return [quantities, costs[0] && costs[1] && costs.join(' → '), hasStock && formatMoney(created.stock_value)].filter(Boolean).join(' · ')
})

const NOUNS: [keyof UnitChangePreview['moved'], string, string][] = [
  ['purchases', 'compra em aberto', 'compras em aberto'],
  ['purchase_lists', 'lista de compra', 'listas de compra'],
  ['count_groups', 'grupo de contagem', 'grupos de contagem'],
  ['open_counts', 'contagem aberta', 'contagens abertas'],
  ['production_orders', 'ordem de produção', 'ordens de produção'],
]
const LIST = new Intl.ListFormat('pt-BR', { type: 'conjunction' })

/** What else happens: only the lines that apply to this item. */
const effects = computed(() => {
  const lines = [`O insumo atual vira ${preview.old_item_name}, sem SKU.`]
  const moved = NOUNS.filter(([key]) => preview.moved[key] > 0)
  const total = moved.reduce((sum, [key]) => sum + preview.moved[key], 0)
  if (total > 0) {
    const counted = moved.map(([key, one, many]) => `${preview.moved[key]} ${preview.moved[key] === 1 ? one : many}`)
    lines.push(`${LIST.format(counted)} ${total === 1 ? 'passa' : 'passam'} para o novo.`)
  }
  const price = (value: string, unit: Unit): string => formatSupplierPrice(value, unit)
  const prices = preview.suppliers
    .filter((supplier) => supplier.old_price !== null && supplier.new_price !== null)
    .map((supplier) => `${supplier.name}, de ${price(supplier.old_price!, preview.item.unit)} para ${price(supplier.new_price!, preview.new_item.unit)}`)
  if (prices.length > 0) lines.push(`Preços: ${prices.join('; ')}.`)
  if (preview.lost_packages.length > 0) {
    lines.push(`Os fardos não passam: ${LIST.format(preview.lost_packages)}. Cadastre de novo no insumo novo.`)
  }
  return lines
})

const missingPassword = computed(() => (tried.value && password.value === '' ? 'Informe a sua senha.' : undefined))

async function focus(selector: string): Promise<void> {
  await nextTick()
  root.value?.querySelector<HTMLElement>(selector)?.focus()
}
/** The first recipe that holds the confirmation back, else the first one of the table. */
async function focusRecipe(): Promise<void> {
  const failing = preview.recipes.find((recipe) => recipeError(recipe, corrections.value)) ?? preview.recipes[0]
  if (failing) await focus(`[data-recipe="${failing.recipe_id}"]`)
}
const focusPassword = (): Promise<void> => focus('[data-field="password"] input')

function confirm(): void {
  if (busy) return
  tried.value = true
  if (preview.recipes.some((recipe) => recipeError(recipe, corrections.value))) void focusRecipe()
  else if (password.value === '') void focusPassword()
  else emit('confirm')
}

defineExpose({ focusRecipe, focusPassword })
</script>

<template>
  <form ref="root" class="flex flex-col gap-6" novalidate aria-label="Conferência da troca" @submit.prevent="confirm">
    <p data-part="summary" class="rounded-xl border border-border bg-surface-muted p-4 text-sm font-semibold text-text tabular-nums">{{ summary }}</p>

    <UnitChangeRecipesTable v-model="corrections" :recipes="preview.recipes" :disabled="busy" />

    <section class="flex flex-col gap-3" aria-labelledby="unit-change-effects">
      <h2 id="unit-change-effects" class="font-heading text-lg font-bold text-text">O que mais acontece</h2>
      <ul data-part="effects" class="flex list-disc flex-col gap-1 pl-5 text-sm text-text-body">
        <li v-for="line in effects" :key="line">{{ line }}</li>
      </ul>
    </section>

    <BaseCard size="lg" as="div">
      <div data-field="password" class="md:w-1/2">
        <BaseField label="Sua senha" :error="passwordError ?? missingPassword" required>
          <BasePasswordInput v-model="password" name="password" autocomplete="current-password" :disabled="busy" />
        </BaseField>
      </div>
    </BaseCard>

    <BaseActionBar label="Ações da troca">
      <template #start>
        <BaseButton variant="secondary" :disabled="busy" @click="emit('back')">Voltar</BaseButton>
      </template>
      <template #end>
        <BaseButton type="submit" :leading-icon="ArrowLeftRight" :loading="busy">Trocar unidade</BaseButton>
      </template>
    </BaseActionBar>
  </form>
</template>
