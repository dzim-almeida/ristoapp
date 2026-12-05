<script setup lang="ts">
import { computed } from 'vue'

import { BaseDecimalInput, BaseField, BaseInput, BaseSegmentedControl, BaseSelect, type SelectOption } from '@/shared/components'

import { UNIT_LABELS } from '../constants'
import type { Unit } from '../types'
import { portionUnits } from '../utils'

const { unit, errors = {} } = defineProps<{
  /** Unit of the order: the portion takes it or a smaller one of the same dimension. */
  unit: Unit
  errors?: Partial<Record<'kind' | 'quantity' | 'unit' | 'count', string>>
}>()

/** '' = nothing chosen yet (F5): the completion has no default. */
const kind = defineModel<'whole' | 'portions' | ''>('kind', { required: true })
const quantity = defineModel<string | null>('quantity', { required: true })
const portionUnit = defineModel<Unit>('portionUnit', { required: true })
const count = defineModel<string>('count', { required: true })

const KINDS = [
  { value: 'whole', label: 'Lote inteiro' },
  { value: 'portions', label: 'Porcionar' },
]
// Another dimension never shows (case 4)
const units = computed<SelectOption[]>(() => portionUnits(unit).map((value) => ({ value, label: UNIT_LABELS[value] })))
</script>

<template>
  <section aria-labelledby="portioning-title" class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h3 id="portioning-title" class="text-sm font-semibold text-text">Porcionamento</h3>
        <p class="text-xs text-text-muted">Uma etiqueta por porção.</p>
      </div>
      <BaseSegmentedControl v-model="kind" :options="KINDS" legend="Porcionamento" />
    </div>
    <p v-if="errors.kind" data-part="portioning-error" class="text-sm text-danger-text" role="alert">{{ errors.kind }}</p>
    <div v-if="kind === 'portions'" class="grid gap-4 sm:grid-cols-3">
      <BaseField label="Quantidade por porção" :error="errors.quantity">
        <BaseDecimalInput v-model="quantity" :places="3" name="portionQuantity" />
      </BaseField>
      <BaseField label="Medida" :error="errors.unit">
        <BaseSelect :model-value="portionUnit" :options="units" @update:model-value="(value) => (portionUnit = (value ?? unit) as Unit)" />
      </BaseField>
      <BaseField label="Número de porções" :error="errors.count">
        <BaseInput v-model="count" name="portionCount" inputmode="numeric" mask="##" autocomplete="off" />
      </BaseField>
    </div>
  </section>
</template>
