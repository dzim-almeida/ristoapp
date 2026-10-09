<script setup lang="ts">
import { computed } from 'vue'

import { BaseDecimalInput, BaseField } from '@/shared/components'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { UNIT_LABELS } from '../constants'
import StockLevelScale from './StockLevelScale.vue'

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
const minStock = form.useStore((state) => state.values.minStock)
const maxStock = form.useStore((state) => state.values.maxStock)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const unitLabel = computed(() => (unit.value ? UNIT_LABELS[unit.value] : null))
const rangeLabel = (text: string) => (unitLabel.value ? `${text} (${unitLabel.value})` : text)
// Without the unit of measure the range means nothing yet: the registration blocks it
// (Inventory 07 revision 4); the detail and the base unit change always have one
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
                :disabled="!unit"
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
                :disabled="!unit"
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

    <!-- The levels with this item's numbers, not a fixed note (Inventory 07 revision 5) -->
    <StockLevelScale :min="minStock" :max="maxStock" :unit="unit" />
  </div>
</template>
