<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseDecimalInput, BaseField } from '@/shared/components'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { STOCK_LEVELS_HINT, UNIT_LABELS } from '../constants'

// Minimum, maximum and the levels note: the registration, the edition and the base unit
// change show the same block (Inventory 08 §9.3)
const { form, serverErrors, submitted, readonly = false } = defineProps<{
  form: ItemForm
  serverErrors: ItemFieldErrors
  submitted: boolean
  /** The cook reads the detail only (decision 16). */
  readonly?: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const unit = form.useStore((state) => state.values.unit)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const unitLabel = computed(() => (unit.value ? UNIT_LABELS[unit.value] : null))
const rangeLabel = (text: string) => (unitLabel.value ? `${text} (${unitLabel.value})` : text)
</script>

<template>
  <div class="flex flex-col gap-5">
    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <form.Field name="minStock">
        <template #default="{ field }">
          <div data-field="minStock">
            <BaseField :label="rangeLabel('Estoque mínimo')" :error="message(field.state.meta, 'minStock')" required>
              <BaseDecimalInput
                :model-value="field.state.value"
                name="minStock"
                :places="3"
                :suffix="unitLabel ?? undefined"
                placeholder="0"
                :readonly="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange(value)
                    emit('edited', 'minStock')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
      <form.Field name="maxStock">
        <template #default="{ field }">
          <div data-field="maxStock">
            <BaseField :label="rangeLabel('Estoque máximo')" :error="message(field.state.meta, 'maxStock')" required>
              <BaseDecimalInput
                :model-value="field.state.value"
                name="maxStock"
                :places="3"
                :suffix="unitLabel ?? undefined"
                placeholder="0"
                :readonly="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange(value)
                    emit('edited', 'maxStock')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
    </div>

    <BaseAlert tone="neutral" title="Níveis de estoque" :icon="CircleAlert">{{ STOCK_LEVELS_HINT }}</BaseAlert>
  </div>
</template>
