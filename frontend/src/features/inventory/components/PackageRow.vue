<script setup lang="ts">
import { Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDecimalInput, BaseField, BaseIconButton, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'
import { multiplyDecimal } from '@/shared/utils/decimal'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { ITEM_LIMITS, UNIT_LABELS, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import { sameQuantity } from '../schemas/item-form.schema'
import type { Unit } from '../types'
import { basePreview } from '../utils'

const { form, index, serverErrors, submitted } = defineProps<{
  form: ItemForm
  index: number
  serverErrors: ItemFieldErrors
  submitted: boolean
}>()

const emit = defineEmits<{ remove: []; edited: [field: string] }>()

const unit = form.useStore((state) => state.values.unit)
const row = form.useStore((state) => state.values.packages[index])

const unitOptions = computed<SelectOption[]>(() => {
  const current = unit.value
  if (!current) return []
  return UNIT_OPTIONS.filter((option) => sameQuantity(option.value, current)).map((option) => ({
    value: option.value,
    label: UNIT_LABELS[option.value],
  }))
})

/** "= 1.200 g no estoque" (Figma), with the API rounding. */
const preview = computed(() => {
  const current = row.value
  if (!unit.value || !current?.factorQuantity || !current.factorUnit) return null
  const factor = multiplyDecimal(current.factorQuantity, UNIT_TO_BASE[current.factorUnit].factor, 4)
  return `= ${basePreview('1', factor, UNIT_TO_BASE[unit.value].base)} no estoque`
})

const label = computed(() => row.value?.name.trim() || String(index + 1))

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)
</script>

<template>
  <li class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-start" data-part="package-row">
    <!-- From 768 px the fields share the row 3:2:2 with the preview (2), instead of fixed
         widths that left the row half empty (Inventory 07 revision 6) -->
    <form.Field :name="`packages[${index}].name`">
      <template #default="{ field }">
        <div class="min-w-0 md:flex-3" :data-field="`packages[${index}].name`">
          <BaseField label="Nome da embalagem" :error="message(field.state.meta, `packages[${index}].name`)" required>
            <BaseInput
              :model-value="field.state.value as string"
              :name="`packages[${index}].name`"
              autocomplete="off"
              :maxlength="ITEM_LIMITS.packageNameMax"
              placeholder="Ex: Lata"
              @update:model-value="
                (value) => {
                  field.handleChange(value ?? '')
                  emit('edited', `packages[${index}].name`)
                }
              "
              @blur="field.handleBlur"
            />
          </BaseField>
        </div>
      </template>
    </form.Field>
    <span class="text-sm text-text-muted md:pt-9">contém</span>
    <form.Field :name="`packages[${index}].factorQuantity`">
      <template #default="{ field }">
        <div class="min-w-0 md:flex-2" :data-field="`packages[${index}].factorQuantity`">
          <BaseField label="Quantidade" :error="message(field.state.meta, `packages[${index}].factorQuantity`)" required>
            <BaseDecimalInput
              :model-value="field.state.value as string | null"
              :name="`packages[${index}].factorQuantity`"
              :places="3"
              align-end
              placeholder="0"
              @update:model-value="
                (value) => {
                  field.handleChange(value)
                  emit('edited', `packages[${index}].factorQuantity`)
                }
              "
              @blur="field.handleBlur"
            />
          </BaseField>
        </div>
      </template>
    </form.Field>
    <form.Field :name="`packages[${index}].factorUnit`">
      <template #default="{ field }">
        <div class="min-w-0 md:flex-2" :data-field="`packages[${index}].factorUnit`">
          <BaseField label="Unidade" :error="message(field.state.meta, `packages[${index}].factorUnit`)" required>
            <BaseSelect
              :model-value="field.state.value as string | null"
              :options="unitOptions"
              placeholder="—"
              :disabled="!unit"
              :invalid="Boolean(message(field.state.meta, `packages[${index}].factorUnit`))"
              @update:model-value="
                (value) => {
                  field.handleChange(value as Unit | null)
                  field.handleBlur()
                  emit('edited', `packages[${index}].factorUnit`)
                }
              "
            />
          </BaseField>
        </div>
      </template>
    </form.Field>
    <p data-part="package-preview" class="min-w-0 text-sm text-text-body md:flex-2 md:pt-9">
      <strong v-if="preview" class="font-semibold text-text">{{ preview }}</strong>
    </p>
    <div class="md:pt-6">
      <BaseIconButton :icon="Trash2" :label="`Remover embalagem ${label}`" @click="emit('remove')" />
    </div>
  </li>
</template>
