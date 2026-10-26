<script setup lang="ts">
import { BaseField, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { CONTROL_UNIT_LABELS } from '../constants'
import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'
import type { ControlUnit } from '../types'

const { form, serverErrors, submitted, editing = false, readonly = false } = defineProps<{
  form: RecipeForm
  serverErrors: RecipeFieldErrors
  submitted: boolean
  /** The unit does not change after the creation: read-only text (decision 9, D3). */
  editing?: boolean
  readonly?: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const OPTIONS: SelectOption[] = (Object.keys(CONTROL_UNIT_LABELS) as ControlUnit[]).map((unit) => ({
  value: unit,
  label: CONTROL_UNIT_LABELS[unit],
}))

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)
</script>

<template>
  <!-- "UNIDADE DE CONTROLE DE ESTOQUE" beside the category (Figma 401:2334) -->
  <form.Field name="controlUnit">
    <template #default="{ field }">
      <div data-field="controlUnit">
        <BaseField label="Unidade de controle de estoque" :error="message(field.state.meta, 'controlUnit')" required>
          <BaseInput
            v-if="editing || readonly"
            :model-value="field.state.value ? CONTROL_UNIT_LABELS[field.state.value] : ''"
            name="controlUnit"
            readonly
          />
          <BaseSelect
            v-else
            :model-value="field.state.value"
            :options="OPTIONS"
            placeholder="Escolha a unidade"
            :invalid="Boolean(message(field.state.meta, 'controlUnit'))"
            @update:model-value="
              (value) => {
                field.handleChange(value as ControlUnit | null)
                field.handleBlur()
                emit('edited', 'controlUnit')
              }
            "
          />
        </BaseField>
      </div>
    </template>
  </form.Field>
</template>
