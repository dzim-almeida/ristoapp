<script setup lang="ts">
import { Warehouse } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDecimalInput, BaseField, BaseSectionHeader } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { CONTROL_UNIT_SUFFIXES } from '../constants'
import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'

const { form, serverErrors, submitted, consolidatedCost = null } = defineProps<{
  form: RecipeForm
  serverErrors: RecipeFieldErrors
  submitted: boolean
  /** Consolidated cost of the preview: R$ 0,00 means the initial stock will be refused (D2). */
  consolidatedCost?: string | null
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const controlUnit = form.useStore((state) => state.values.controlUnit)
const initialStock = form.useStore((state) => state.values.initialStock)
const suffix = computed(() => (controlUnit.value ? CONTROL_UNIT_SUFFIXES[controlUnit.value] : undefined))

/** The API refuses an initial balance at R$ 0 (Tech-spec 03 D2): told before the round trip. */
const zeroCost = computed(
  () =>
    initialStock.value !== null &&
    compareDecimal(initialStock.value, '0') > 0 &&
    consolidatedCost !== null &&
    compareDecimal(consolidatedCost, '0') === 0,
)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const FIELDS = [
  { name: 'initialStock', label: 'Estoque inicial (opcional)', required: false },
  { name: 'minStock', label: 'Estoque mínimo', required: true },
  { name: 'maxStock', label: 'Estoque máximo', required: true },
] as const
</script>

<template>
  <!-- Proposed by Tech-spec 08 §9.2: there is no frame for it (agreement P3) -->
  <section class="flex flex-col gap-5" aria-labelledby="semi-prepared-stock-title">
    <BaseSectionHeader
      id="semi-prepared-stock-title"
      title="Estoque do insumo semi-preparado"
      description="O insumo semi-preparado é criado ao salvar. Depois, saldo, mínimo e máximo são geridos no estoque."
      :icon="Warehouse"
    />
    <div class="grid grid-cols-1 gap-5 md:grid-cols-3">
      <form.Field v-for="input in FIELDS" :key="input.name" :name="input.name">
        <template #default="{ field }">
          <div :data-field="input.name" class="flex flex-col gap-1.5">
            <BaseField :label="input.label" :error="message(field.state.meta, input.name)" :required="input.required">
              <BaseDecimalInput
                :model-value="field.state.value"
                :name="input.name"
                :places="3"
                :suffix="suffix"
                placeholder="0"
                :invalid="Boolean(message(field.state.meta, input.name))"
                @update:model-value="
                  (value) => {
                    field.handleChange(value)
                    emit('edited', input.name)
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
            <template v-if="input.name === 'initialStock'">
              <p v-if="zeroCost" data-part="zero-cost-hint" class="text-xs font-medium text-amber">
                Os ingredientes ainda não têm custo: o estoque inicial será recusado.
              </p>
              <p v-else class="text-xs text-text-muted">Lançado no estoque pelo custo teórico calculado nesta ficha.</p>
            </template>
          </div>
        </template>
      </form.Field>
    </div>
  </section>
</template>
