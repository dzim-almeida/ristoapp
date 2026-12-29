<script setup lang="ts">
import { ArrowLeftRight } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseDecimalInput, BaseField, BaseSelect } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { UnitChangeProblem } from '../composables/useUnitChange'
import { HOW_MANY_UNITS, UNIT_LABELS, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import { quantityPlaces, type UnitChangePreview, type UnitChangeValues } from '../schemas/unit-change.schema'
import type { Item, Unit } from '../types'
import { displayUnitCost, formatQuantity } from '../utils'

const { item, hasStock, typedError = null, preview = null, problem = null, loading = false } = defineProps<{
  item: Item
  hasStock: boolean
  /** Message about the quantity as typed. */
  typedError?: string | null
  /** What the API answered for what is typed; null while it does not know. */
  preview?: UnitChangePreview | null
  problem?: UnitChangeProblem | null
  loading?: boolean
}>()

const values = defineModel<UnitChangeValues>({ required: true })
const emit = defineEmits<{ retry: [] }>()

const otherUnits = computed(() => UNIT_OPTIONS.filter((option) => UNIT_TO_BASE[option.value].base !== item.base_unit))
const currentUnits = computed(() => UNIT_OPTIONS.filter((option) => UNIT_TO_BASE[option.value].base === item.base_unit))

const question = computed(() => {
  const { unit } = values.value
  if (!unit) return ''
  if (!hasStock) return `1 ${UNIT_LABELS[unit]} de ${item.name} equivale a quanto?`
  const verb = compareDecimal(item.stock, '2') < 0 ? 'equivale' : 'equivalem'
  return `${formatQuantity(item.stock, item.unit)} de ${item.name} ${verb} a ${HOW_MANY_UNITS[unit]}?`
})
const typedUnit = computed<Unit>(() => (hasStock ? values.value.unit! : values.value.equivalentUnit))

const unitError = computed(() => (problem?.field === 'unit' ? problem.message : undefined))
const quantityError = computed(() => typedError ?? (problem?.field === 'quantity' ? problem.message : undefined))

/** "1 un" and "200 g", or "cerca de 333 g" when the API rounded it. */
const one = computed(() => (preview ? `1 ${UNIT_LABELS[preview.conversion.new_unit]}` : ''))
const worth = computed(() => {
  if (!preview) return ''
  const { equivalent_quantity: quantity, equivalent_unit: unit, is_exact: exact } = preview.conversion
  return `${exact ? '' : 'cerca de '}${formatDecimal(quantity)} ${UNIT_LABELS[unit]}`
})
const effect = computed(() => {
  if (!preview) return ''
  const { average_cost: average, unit, stock_value: value } = preview.new_item
  const cost = average === null ? null : displayUnitCost(average, unit)
  return [`${one.value} = ${worth.value}`, cost && `${cost.amount} por ${cost.unit}`, hasStock && `Valor do estoque: ${formatMoney(value)} (não muda)`]
    .filter(Boolean)
    .join(' · ')
})

// Another unit asks another question: the number typed answered the older one
function chooseUnit(unit: Unit): void {
  if (unit !== values.value.unit) values.value = { ...values.value, unit, quantity: null }
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <!-- The effect, before anything is typed -->
    <BaseAlert tone="neutral" :icon="ArrowLeftRight">
      <strong class="font-semibold text-text">A troca cria um insumo novo e trava o atual.</strong>
      O estoque, as fichas e as compras em aberto passam para o novo. O atual fica só para consulta, e
      <strong class="font-semibold text-text">não dá para desfazer</strong>. Lançamentos e contagens feitos antes não
      poderão mais ser estornados.
    </BaseAlert>

    <BaseCard size="lg" as="div">
      <div class="flex flex-col gap-6">
        <div data-field="unit" class="flex flex-col gap-2 md:w-1/2">
          <BaseField label="Nova unidade de medida" :error="unitError" required>
            <BaseSelect
              :model-value="values.unit"
              :options="otherUnits"
              placeholder="Escolha a unidade"
              @update:model-value="(value) => chooseUnit(value as Unit)"
            />
          </BaseField>
          <p class="text-xs text-text-muted">Só compra por caixa ou pacote? Não troque a unidade: cadastre um fardo.</p>
        </div>

        <!-- The question is a sentence with the name of the item: read as it is, not in capitals -->
        <div v-if="values.unit" data-field="quantity" class="flex flex-col gap-2 [&_label]:text-sm [&_label]:normal-case [&_label]:tracking-normal">
          <BaseField :label="question" :error="quantityError" required>
            <div class="flex gap-3 md:w-1/2">
              <!-- One field per unit: the places it takes are fixed when it is created -->
              <BaseDecimalInput
                :key="`${hasStock}-${typedUnit}`"
                :model-value="values.quantity"
                name="quantity"
                class="flex-1"
                :places="quantityPlaces(typedUnit)"
                :suffix="hasStock || currentUnits.length === 1 ? UNIT_LABELS[typedUnit] : undefined"
                placeholder="0"
                @update:model-value="(quantity) => (values = { ...values, quantity: quantity ?? null })"
              />
            </div>
          </BaseField>
          <div v-if="!hasStock && currentUnits.length > 1" class="md:w-1/2">
            <BaseField label="Unidade da equivalência">
              <BaseSelect
                :model-value="values.equivalentUnit"
                :options="currentUnits"
                @update:model-value="(value) => (values = { ...values, equivalentUnit: value as Unit, quantity: null })"
              />
            </BaseField>
          </div>
        </div>

        <div aria-live="polite" class="flex flex-col gap-3 empty:hidden">
          <p v-if="loading" data-part="previewing" class="text-sm text-text-muted">Calculando…</p>
          <template v-else-if="preview">
            <p data-part="effect" class="rounded-xl border border-border bg-surface-muted p-3 text-sm text-text">{{ effect }}</p>
            <p v-if="hasStock" data-part="sanity" class="text-sm text-text-body">
              <strong class="font-semibold text-text">Confira: {{ one }} tem mesmo {{ worth }}?</strong>
              Se não, corrija a quantidade acima. Diferença entre o sistema e a prateleira se acerta na contagem.
            </p>
          </template>
        </div>

        <BaseAlert v-if="preview?.blocks.length" data-part="blocks" tone="danger" live>
          <ul class="flex flex-col gap-1">
            <li v-for="(block, index) in preview.blocks" :key="index">{{ block.message }}</li>
          </ul>
        </BaseAlert>
        <BaseAlert v-if="problem && !problem.field && !problem.itemId" data-part="problem" tone="danger" live>
          {{ problem.message }}
          <template #actions>
            <BaseButton v-if="values.quantity" variant="secondary" size="sm" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseAlert>
      </div>
    </BaseCard>
  </div>
</template>
