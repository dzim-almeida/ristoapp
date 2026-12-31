<script setup lang="ts">
import { LoaderCircle, RefreshCw } from '@lucide/vue'
import { computed, toRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDialog, BaseSkeleton } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import { useSingleDish } from '../composables/useSingleDish'
import type { Recipe, SingleDishMode } from '../types'
import { formatSavedQuantity } from '../utils'
import MissingCostIcon from './MissingCostIcon.vue'

const props = defineProps<{
  /** The dish as it is saved. */
  recipe: Recipe
  /** divide: the quantities are of N dishes; keep: they already are of 1. */
  mode: SingleDishMode
}>()
const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ applied: [recipe: Recipe]; changed: [message: string]; gone: [] }>()

const { preview, loading, applying, failure, ready, mergeFees, otherFees, load, start, stop, setMergeFees, apply } = useSingleDish(
  toRef(props, 'recipe'),
  toRef(props, 'mode'),
  (outcome) => {
    open.value = false
    if (outcome.kind === 'applied') emit('applied', outcome.recipe)
    else if (outcome.kind === 'changed') emit('changed', outcome.message)
    else emit('gone')
  },
)
watch(open, (isOpen) => (isOpen ? start() : stop()), { immediate: true })

const divide = computed(() => props.mode === 'divide')
const title = computed(() => (divide.value ? `Dividir a ficha por ${props.recipe.portions}?` : 'As quantidades já são de 1 prato?'))
const rounded = computed(
  () => preview.value !== null && compareDecimal(preview.value.before.cost_per_dish, preview.value.after.cost_per_dish) !== 0,
)
const description = computed(() => {
  if (!divide.value) {
    return `A ficha passa a ser de 1 prato, com as mesmas quantidades. O custo de cada prato deixa de ser dividido por ${props.recipe.portions}.`
  }
  return rounded.value
    ? 'A ficha passa a ser de 1 prato. O preço não muda, e o custo muda só por arredondamento.'
    : 'A ficha passa a ser de 1 prato. O custo e o preço de cada prato não mudam.'
})

interface Row {
  label: string
  before: string
  after: string
  /** Some ingredient has no cost: the values are lower than the real ones (review R1). */
  partial?: boolean
}
const rows = computed<Row[]>(() => {
  if (!preview.value) return []
  const { items, before, after } = preview.value
  const cost: Row = {
    label: 'Custo de 1 prato',
    before: formatMoney(before.cost_per_dish),
    after: formatMoney(after.cost_per_dish),
    partial: props.recipe.missing_cost,
  }
  if (!divide.value) return [cost]
  const money = (label: string, from: string, to: string): Row[] =>
    compareDecimal(from, '0') === 0 && compareDecimal(to, '0') === 0
      ? []
      : [{ label, before: formatMoney(from), after: formatMoney(to) }]
  return [
    ...items.map((item) => ({
      label: item.name,
      before: formatSavedQuantity(item.gross_before, item.unit_before),
      after: formatSavedQuantity(item.gross_after, item.unit_after),
    })),
    ...money('Mão de obra', before.labor_cost, after.labor_cost),
    ...money('Gastos adicionais', before.additional_costs, after.additional_costs),
    cost,
  ]
})
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="description" :dismissible="!applying">
    <div v-if="loading && !preview" class="flex flex-col gap-3" aria-busy="true">
      <span class="sr-only" role="status">Calculando como a ficha fica</span>
      <BaseSkeleton v-for="line in divide ? 4 : 1" :key="line" width="w-full" height="h-8" />
    </div>
    <div v-else-if="preview" class="overflow-hidden rounded-xl border border-border">
      <table :aria-busy="loading || undefined" :class="['w-full text-sm transition-opacity motion-reduce:transition-none', loading && 'opacity-60']">
        <caption class="sr-only">Como a ficha está hoje e como fica depois</caption>
        <thead class="bg-surface-muted text-2xs tracking-wider text-text-muted uppercase">
          <tr>
            <td class="px-4 py-3"></td>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Hoje</th>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Depois</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in rows" :key="index" class="border-t border-divider">
            <th scope="row" class="px-4 py-2.5 text-left font-normal break-words text-text">
              <span class="inline-flex items-center gap-1.5">{{ row.label }}<MissingCostIcon v-if="row.partial" /></span>
            </th>
            <td class="px-4 py-2.5 text-right whitespace-nowrap text-text-muted tabular-nums">{{ row.before }}</td>
            <td class="px-4 py-2.5 text-right font-semibold whitespace-nowrap text-text tabular-nums">{{ row.after }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseAlert v-if="failure" tone="danger" live>
      {{ failure.message }}
      <div v-if="failure.retry" class="mt-3">
        <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="load">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <BaseCheckbox v-if="otherFees" :model-value="mergeFees" :disabled="applying" @update:model-value="setMergeFees">
      Somar “Outros valores” ({{ formatMoney(otherFees) }}) aos gastos adicionais. O custo total continua o mesmo.
    </BaseCheckbox>
    <p class="text-xs text-text-muted">O consumo esperado das vendas já lançadas não é recalculado.</p>

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="applying" @click="open = false">Cancelar</BaseButton>
      <!-- The icon gives the spinner a place beside the text, which stays readable while it saves -->
      <BaseButton size="sm" :disabled="!ready || applying" :loading="applying" :leading-icon="applying ? LoaderCircle : undefined" @click="apply">
        {{ divide ? `Dividir por ${recipe.portions}` : 'Confirmar' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
