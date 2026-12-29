<script setup lang="ts">
import { ClipboardList } from '@lucide/vue'
import { computed, useId } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import {
  BaseCheckbox,
  BaseDecimalInput,
  BaseField,
  BaseInput,
  BaseSectionHeader,
  BaseSelect,
  BaseTextarea,
  type SelectOption,
} from '@/shared/components'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { ITEM_LIMITS, RESALE_HINT, UNIT_OPTIONS } from '../constants'
import type { CategoryRef, SimilarItem, Unit } from '../types'
import ItemGroupFields from './ItemGroupFields.vue'
import SimilarItemsNotice from './SimilarItemsNotice.vue'

const {
  form,
  serverErrors,
  submitted,
  exact = null,
  similar = [],
  canManageGroups,
  units = UNIT_OPTIONS.map((option) => option.value),
  readonly = false,
  currentCategory = null,
  unitHint,
  nameLocked = false,
  recipeLink = null,
  resaleAllowed = true,
} = defineProps<{
  form: ItemForm
  serverErrors: ItemFieldErrors
  /** A submit was tried: client errors show without the blur. */
  submitted: boolean
  /** Item with the same normalized name (blocks the save, plan §3). */
  exact?: SimilarItem | null
  similar?: SimilarItem[]
  /** The admin gets the link to the group when it has no category (Inventory 49 §8.1). */
  canManageGroups: boolean
  /** Units offered (the edition restricts them to the same quantity, Inventory 08). */
  units?: Unit[]
  /** The cook reads the detail only: fields read-only, selects disabled (Inventory 08 §9.3). */
  readonly?: boolean
  /** Category of the saved item: still shown while chosen, even inactive (Inventory 08 §9.3). */
  currentCategory?: CategoryRef | null
  /** Help under the unit (the edition points to the base unit change). */
  unitHint?: string
  /** The name, group and category of a semi-prepared item belong to its recipe (Inventory 13 §6.3, 47 decision 10). */
  nameLocked?: boolean
  /** "Ver ficha técnica" by the locked name; null when the recipe is not known. */
  recipeLink?: RouteLocationRaw | null
  /** Only a raw item may be sold as it comes: the box is hidden for a semi-prepared one (Inventory 25 D1). */
  resaleAllowed?: boolean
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
      description="Identificação, grupo, categoria e unidade de medida do insumo."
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
                :readonly="readonly"
                :disabled="nameLocked"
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
            <p v-if="nameLocked" data-part="name-locked" class="flex flex-wrap gap-x-2 text-xs text-text-muted">
              Nome definido pela ficha técnica.
              <RouterLink
                v-if="recipeLink"
                :to="recipeLink"
                class="font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
              >
                Ver ficha técnica
              </RouterLink>
            </p>
            <!-- Overlays the fields below instead of pushing them when a similar name shows up (audit ENH-004) -->
            <div class="relative">
              <div class="absolute inset-x-0 top-0 z-10">
                <SimilarItemsNotice :id="similarId" :similar="similar" />
              </div>
            </div>
          </div>
        </template>
      </form.Field>

      <form.Field name="sku">
        <template #default="{ field }">
          <div data-field="sku">
            <BaseField label="SKU / código interno (opcional)" :error="message(field.state.meta, 'sku')">
              <BaseInput
                :model-value="field.state.value"
                name="sku"
                autocomplete="off"
                monospace
                :maxlength="ITEM_LIMITS.skuMax"
                placeholder="Ex: PRD-00124"
                :readonly="readonly"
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
              :readonly="readonly"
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

    <div class="grid grid-cols-1 gap-5 md:grid-cols-3">
      <form.Field name="groupId">
        <template #default="{ field: groupField }">
          <form.Field name="categoryId">
            <template #default="{ field: categoryField }">
              <ItemGroupFields
                :group-id="groupField.state.value"
                :category-id="categoryField.state.value"
                :group-error="message(groupField.state.meta, 'groupId')"
                :category-error="message(categoryField.state.meta, 'categoryId')"
                :can-manage-groups="canManageGroups"
                :disabled="readonly"
                :locked="nameLocked"
                :current-category="currentCategory"
                @update:group-id="groupField.handleChange"
                @update:category-id="categoryField.handleChange"
                @edited="
                  (name) => {
                    ;(name === 'groupId' ? groupField : categoryField).handleBlur()
                    emit('edited', name)
                  }
                "
              />
            </template>
          </form.Field>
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
                :disabled="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange(value as Unit | null)
                    field.handleBlur()
                    emit('edited', 'unit')
                  }
                "
              />
            </BaseField>
            <p v-if="unitHint" data-part="unit-hint" class="mt-1.5 text-xs text-text-muted">{{ unitHint }}</p>
          </div>
        </template>
      </form.Field>

      <form.Field name="correctionFactor">
        <template #default="{ field }">
          <div data-field="correctionFactor">
            <!-- The hint under the field: at the right of the label it pushed the field below its
                 neighbours (manual test 2026-10-26, item 5) -->
            <BaseField label="Fator de correção padrão (FC)" :error="message(field.state.meta, 'correctionFactor')" required>
              <BaseDecimalInput
                :model-value="field.state.value"
                name="correctionFactor"
                :places="2"
                fixed
                placeholder="1,00"
                :invalid="Boolean(message(field.state.meta, 'correctionFactor'))"
                :readonly="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange(value)
                    emit('edited', 'correctionFactor')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
            <p data-part="correction-factor-hint" class="mt-1.5 text-xs text-text-muted">
              Bruto ÷ líquido. Usado ao incluir o insumo numa ficha técnica.
            </p>
          </div>
        </template>
      </form.Field>

      <form.Field v-if="resaleAllowed" name="isResale">
        <template #default="{ field }">
          <div data-field="isResale" class="md:col-span-2">
            <BaseCheckbox
              :model-value="field.state.value"
              name="isResale"
              :error="message(field.state.meta, 'isResale')"
              :hint="RESALE_HINT"
              :disabled="readonly"
              @update:model-value="
                (value: boolean) => {
                  field.handleChange(value)
                  field.handleBlur()
                  emit('edited', 'isResale')
                }
              "
            >
              Item de revenda
            </BaseCheckbox>
          </div>
        </template>
      </form.Field>
    </div>
  </section>
</template>
