<script setup lang="ts">
import { CookingPot, FileText, UtensilsCrossed } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseCombobox,
  BaseDecimalInput,
  BaseField,
  BaseInput,
  BaseOptionCard,
  BaseOptionCardGroup,
  BaseSectionHeader,
  BaseSelect,
  BaseTextarea,
  type ComboboxOption,
  type SelectOption,
} from '@/shared/components'

import { UNIT_LABELS } from '../constants'
import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'
import { RECIPE_LIMITS } from '../schemas/recipe-form.schema'
import type { RecipeType, Unit } from '../types'
import RecipeCategoryField from './RecipeCategoryField.vue'

const {
  form,
  serverErrors,
  submitted,
  showType = false,
  readonly = false,
  canManageCategories,
  currentCategory = null,
  servingContainers = [],
} = defineProps<{
  form: RecipeForm
  serverErrors: RecipeFieldErrors
  /** A submit was tried: client errors show without the blur. */
  submitted: boolean
  /** The type cards: only on the registration, the type never changes (decision 6, D2). */
  showType?: boolean
  /** The cook reads only (decision 31). */
  readonly?: boolean
  canManageCategories: boolean
  /** Category of the saved recipe: kept while chosen, even inactive. */
  currentCategory?: { id: string; name: string; is_active: boolean } | null
  /** Serving containers already used, as suggestions (decision 24). */
  servingContainers?: string[]
}>()

const emit = defineEmits<{ edited: [field: string]; 'update:type': [type: RecipeType] }>()

defineSlots<{
  /** Fields of the sub-recipe (Tech-spec 08) in place of the final dish ones. */
  'sub-recipe'?(): unknown
}>()

const recipeType = form.useStore((state) => state.values.recipeType)
const isFinalDish = computed(() => recipeType.value === 'final_dish')

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

const YIELD_UNITS: SelectOption[] = (['kg', 'g', 'l', 'ml', 'un'] as const).map((unit) => ({
  value: unit,
  label: UNIT_LABELS[unit],
}))

// --- serving container: free text with suggestions (D4) ------------------------------------
const servingContainer = form.useStore((state) => state.values.servingContainer)
const containerSearch = ref(servingContainer.value)
const containerChoice = ref<ComboboxOption | null>(servingContainer.value ? { value: servingContainer.value, label: servingContainer.value } : null)

// A form reset (edition loaded, "Cadastrar outra") puts the field back in line
watch(servingContainer, (value) => {
  if (value === containerSearch.value || value === containerChoice.value?.value) return
  containerSearch.value = value
  containerChoice.value = value ? { value, label: value } : null
})

const containerOptions = computed<ComboboxOption[]>(() => {
  const term = containerSearch.value.trim()
  const matches = servingContainers.filter((name) => name.toLocaleLowerCase('pt-BR').includes(term.toLocaleLowerCase('pt-BR')))
  const typed = term && !servingContainers.some((name) => name.toLocaleLowerCase('pt-BR') === term.toLocaleLowerCase('pt-BR'))
  return [
    ...(typed ? [{ value: term, label: `Usar “${term}”` }] : []),
    ...matches.map((name) => ({ value: name, label: name })),
  ]
})

function typeContainer(term: string): void {
  containerSearch.value = term
  containerChoice.value = null
  form.setFieldValue('servingContainer', term)
  emit('edited', 'servingContainer')
}

function chooseContainer(option: ComboboxOption | null): void {
  containerChoice.value = option ? { value: option.value, label: option.value } : null
  containerSearch.value = option?.value ?? ''
  form.setFieldValue('servingContainer', option?.value ?? '')
  emit('edited', 'servingContainer')
}
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-data-title">
    <BaseSectionHeader
      id="recipe-data-title"
      title="Dados da Ficha"
      description="Identificação básica e classificação da receita no cardápio."
      :icon="FileText"
    />

    <!-- Two cards in place of the radio of the Figma (decision 40), only on the registration -->
    <BaseOptionCardGroup
      v-if="showType"
      :model-value="recipeType"
      :columns="2"
      legend="Tipo de receita"
      data-field="recipeType"
      @update:model-value="(value) => value && emit('update:type', value as RecipeType)"
    >
      <BaseOptionCard
        value="final_dish"
        title="Prato Final"
        description="Vendido no cardápio: tem preço, lucro e margem."
        :icon="UtensilsCrossed"
      />
      <BaseOptionCard
        value="sub_recipe"
        title="Sub-receita"
        description="Preparo intermediário: vira um insumo semi-preparado no estoque."
        :icon="CookingPot"
      />
    </BaseOptionCardGroup>

    <!-- 12 columns as the Figma: the name takes 7 -->
    <div class="grid grid-cols-1 gap-5 md:grid-cols-12">
      <form.Field name="name">
        <template #default="{ field }">
          <div data-field="name" class="md:col-span-7">
            <BaseField label="Nome da receita" :error="message(field.state.meta, 'name')" required>
              <BaseInput
                :model-value="field.state.value"
                name="name"
                autocomplete="off"
                :maxlength="RECIPE_LIMITS.nameMax"
                placeholder="Ex: Risoto de Cogumelos Trufado"
                :readonly="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange(value ?? '')
                    emit('edited', 'name')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
    </div>

    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <form.Field name="categoryId">
        <template #default="{ field }">
          <RecipeCategoryField
            :model-value="field.state.value"
            :error="message(field.state.meta, 'categoryId')"
            :can-manage="canManageCategories && !readonly"
            :disabled="readonly"
            :current="currentCategory"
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

      <div v-if="isFinalDish" data-field="servingContainer">
        <BaseField label="Tipo de embalagem" :error="serverErrors.servingContainer">
          <BaseInput v-if="readonly" :model-value="servingContainer" name="servingContainer" readonly />
          <BaseCombobox
            v-else
            :model-value="containerChoice"
            :options="containerOptions"
            :search="containerSearch"
            placeholder="Ex: Bowl Porcelana 500ml"
            hint="Digite o tipo de embalagem."
            empty-text="Digite o tipo de embalagem."
            @update:search="typeContainer"
            @update:model-value="chooseContainer"
          />
        </BaseField>
      </div>
    </div>

    <div v-if="isFinalDish" class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <!-- The unit in a select by the field: the API needs it (D3) -->
      <div class="grid grid-cols-[1fr_7rem] gap-3">
        <form.Field name="yieldQuantity">
          <template #default="{ field }">
            <div data-field="yieldQuantity">
              <BaseField label="Rendimento total" :error="message(field.state.meta, 'yieldQuantity')" required>
                <BaseDecimalInput
                  :model-value="field.state.value"
                  name="yieldQuantity"
                  :places="3"
                  fixed
                  placeholder="0,000"
                  :readonly="readonly"
                  :invalid="Boolean(message(field.state.meta, 'yieldQuantity'))"
                  @update:model-value="
                    (value) => {
                      field.handleChange(value)
                      emit('edited', 'yieldQuantity')
                    }
                  "
                  @blur="field.handleBlur"
                />
              </BaseField>
            </div>
          </template>
        </form.Field>
        <form.Field name="yieldUnit">
          <template #default="{ field }">
            <div data-field="yieldUnit">
              <BaseField label="Unidade" :error="message(field.state.meta, 'yieldUnit')" required>
                <BaseSelect
                  :model-value="field.state.value"
                  :options="YIELD_UNITS"
                  :disabled="readonly"
                  @update:model-value="
                    (value) => {
                      field.handleChange(value as Unit | null)
                      field.handleBlur()
                      emit('edited', 'yieldUnit')
                    }
                  "
                />
              </BaseField>
            </div>
          </template>
        </form.Field>
      </div>
      <form.Field name="portions">
        <template #default="{ field }">
          <div data-field="portions">
            <BaseField label="Nº de porções" :error="message(field.state.meta, 'portions')" required>
              <BaseInput
                :model-value="field.state.value"
                name="portions"
                inputmode="numeric"
                maxlength="4"
                :readonly="readonly"
                @update:model-value="
                  (value) => {
                    field.handleChange((value ?? '').replace(/\D/g, ''))
                    emit('edited', 'portions')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </div>
        </template>
      </form.Field>
    </div>

    <slot v-if="!isFinalDish" name="sub-recipe" />

    <form.Field name="description">
      <template #default="{ field }">
        <div data-field="description">
          <BaseField label="Descrição do item" :error="message(field.state.meta, 'description')">
            <BaseTextarea
              :model-value="field.state.value"
              name="description"
              :maxlength="RECIPE_LIMITS.descriptionMax"
              placeholder="Breve descrição sensorial ou comercial do item para o cardápio e ficha técnica..."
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
  </section>
</template>
