<script setup lang="ts">
import { ClipboardList } from '@lucide/vue'
import { computed, useId } from 'vue'

import { BaseField, BaseInput, BaseSectionHeader, BaseSelect, BaseTextarea, type SelectOption } from '@/shared/components'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { ITEM_LIMITS, UNIT_OPTIONS } from '../constants'
import type { SimilarItem, Unit } from '../types'
import CategoryField from './CategoryField.vue'
import SimilarItemsNotice from './SimilarItemsNotice.vue'

const {
  form,
  serverErrors,
  submitted,
  exact = null,
  similar = [],
  canManageCategories,
  units = UNIT_OPTIONS.map((option) => option.value),
} = defineProps<{
  form: ItemForm
  serverErrors: ItemFieldErrors
  /** A submit was tried: client errors show without the blur. */
  submitted: boolean
  /** Item with the same normalized name (blocks the save, plan §3). */
  exact?: SimilarItem | null
  similar?: SimilarItem[]
  canManageCategories: boolean
  /** Units offered (the edition restricts them to the same quantity, Inventory 08). */
  units?: Unit[]
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const similarId = useId()

const unitOptions = computed<SelectOption[]>(() => UNIT_OPTIONS.filter((option) => units.includes(option.value)))

const exactMessage = computed(() => {
  if (!exact) return undefined
  return exact.is_active
    ? 'Já existe um insumo com este nome.'
    : 'Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro.'
})

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="item-details-title">
    <BaseSectionHeader
      id="item-details-title"
      title="Dados do Insumo"
      description="Identificação, categoria e unidade de medida do insumo."
      :icon="ClipboardList"
    />

    <div class="grid grid-cols-1 gap-5 md:grid-cols-[2fr_1.4fr]">
      <form.Field name="name">
        <template #default="{ field }">
          <div class="flex flex-col gap-2" data-field="name">
            <!-- The identical name is an error of the field; similar names only a warning -->
            <BaseField label="Nome do insumo" :error="message(field.state.meta, 'name') ?? exactMessage" required>
              <BaseInput
                :model-value="field.state.value"
                name="name"
                autocomplete="off"
                :maxlength="ITEM_LIMITS.nameMax"
                placeholder="Ex: Filé Mignon Grill"
                :aria-describedby="similar.length ? similarId : undefined"
                @update:model-value="
                  (value) => {
                    field.handleChange(value ?? '')
                    emit('edited', 'name')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
            <SimilarItemsNotice :id="similarId" :similar="similar" />
          </div>
        </template>
      </form.Field>

      <form.Field name="sku">
        <template #default="{ field }">
          <div data-field="sku">
            <BaseField label="SKU / código interno" :error="message(field.state.meta, 'sku')">
              <BaseInput
                :model-value="field.state.value"
                name="sku"
                autocomplete="off"
                monospace
                :maxlength="ITEM_LIMITS.skuMax"
                placeholder="Ex: PRD-00124"
                @update:model-value="
                  (value) => {
                    field.handleChange(value ?? '')
                    emit('edited', 'sku')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
    </div>

    <form.Field name="description">
      <template #default="{ field }">
        <div data-field="description">
          <BaseField label="Descrição (opcional)" :error="message(field.state.meta, 'description')">
            <BaseTextarea
              :model-value="field.state.value"
              name="description"
              counter
              :maxlength="ITEM_LIMITS.descriptionMax"
              placeholder="Detalhes adicionais, marca preferencial ou especificações técnicas..."
              @update:model-value="
                (value) => {
                  field.handleChange(value ?? '')
                  emit('edited', 'description')
                }
              "
              @blur="field.handleBlur"
            />
          </BaseField>
        </div>
      </template>
    </form.Field>

    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <form.Field name="categoryId">
        <template #default="{ field }">
          <CategoryField
            :model-value="field.state.value"
            :error="message(field.state.meta, 'categoryId')"
            :can-manage="canManageCategories"
            @update:model-value="
              (value) => {
                field.handleChange(value)
                field.handleBlur()
                emit('edited', 'categoryId')
              }
            "
          />
        </template>
      </form.Field>

      <form.Field name="unit">
        <template #default="{ field }">
          <div data-field="unit">
            <BaseField label="Unidade de medida" :error="message(field.state.meta, 'unit')" required>
              <BaseSelect
                :model-value="field.state.value"
                :options="unitOptions"
                placeholder="Escolha a unidade"
                :invalid="Boolean(message(field.state.meta, 'unit'))"
                @update:model-value="
                  (value) => {
                    field.handleChange(value as Unit | null)
                    field.handleBlur()
                    emit('edited', 'unit')
                  }
                "
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
    </div>
  </section>
</template>
