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
  BaseTextarea,
  type ComboboxOption,
} from '@/shared/components'
import { compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { divideDecimal } from '../composition'
import { CONTROL_UNIT_SUFFIXES, UNIT_LABELS } from '../constants'
import { fieldMessage, type RecipeFieldErrors, type RecipeForm } from '../composables/useRecipeForm'
import { readPortions, RECIPE_LIMITS } from '../schemas/recipe-form.schema'
import { groupOf } from '../utils'
import type { RecipeType } from '../types'
import RecipeCategoryField from './RecipeCategoryField.vue'
import SubRecipeDataFields from './SubRecipeDataFields.vue'

const {
  form,
  serverErrors,
  submitted,
  showType = false,
  editing = false,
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
  /** A saved recipe: the unit of control of a sub-recipe no longer changes (decision 9). */
  editing?: boolean
  /** The cook reads only (decision 31). */
  readonly?: boolean
  canManageCategories: boolean
  /** Category of the saved recipe: kept while chosen, even inactive. */
  currentCategory?: { id: string; name: string; is_active: boolean } | null
  /** Serving containers already used, as suggestions (decision 24). */
  servingContainers?: string[]
}>()

const emit = defineEmits<{ edited: [field: string]; 'update:type': [type: RecipeType] }>()

const recipeType = form.useStore((state) => state.values.recipeType)
const isFinalDish = computed(() => recipeType.value === 'final_dish')
const controlUnit = form.useStore((state) => state.values.controlUnit)
const yieldQuantity = form.useStore((state) => state.values.yieldQuantity)
const yieldUnit = form.useStore((state) => state.values.yieldUnit)
const portions = form.useStore((state) => state.values.portions)

/** "Cada porção: 0,25 L": the yield of a sub-recipe split by its doses (manual test 2026-10-26,
 * item 11). A dish has no yield to split (Tech-spec 14). */
const portionMeasure = computed(() => {
  const count = readPortions(portions.value)
  const unit = !isFinalDish.value && controlUnit.value && CONTROL_UNIT_SUFFIXES[controlUnit.value]
  if (count === null || !unit || !yieldQuantity.value || compareDecimal(yieldQuantity.value, '0') <= 0) return null
  const each = divideDecimal(yieldQuantity.value, String(count), 3)
  return each === null ? null : `Cada porção: ${formatDecimal(each)} ${unit}`
})

/**
 * A dish saved before the rule of one dish (Tech-spec 13) keeps the yield it had, as a record:
 * "0,45 kg". null for a new dish and for the ones already at 1 un.
 */
const oldDishYield = computed(() => {
  if (!editing || !isFinalDish.value || !yieldQuantity.value || !yieldUnit.value) return null
  if (yieldUnit.value === 'un' && compareDecimal(yieldQuantity.value, '1') === 0) return null
  return `${formatDecimal(yieldQuantity.value)} ${UNIT_LABELS[yieldUnit.value]}`
})

// The texts of each type (Figma 398:493 and 401:2189, decision 41)
const texts = computed(() =>
  isFinalDish.value
    ? {
        description: 'Identificação básica e classificação da receita no cardápio.',
        name: 'Nome da receita',
        namePlaceholder: 'Ex: Risoto de Cogumelos Trufado',
        portions: 'Nº de porções',
        notes: 'Descrição do item (opcional)',
        notesPlaceholder: 'Breve descrição sensorial ou comercial do item para o cardápio e ficha técnica...',
      }
    : {
        description: 'Identificação básica, lote padrão de preparo e classificação técnica.',
        name: 'Nome do insumo produzido',
        namePlaceholder: 'Ex: Molho Pomodoro Rústico Base',
        portions: 'Nº estimado de porções / doses',
        notes: 'Descrição do insumo produzido / observações (opcional)',
        notesPlaceholder:
          'Descrição das características do insumo produzido, notas sobre padrão de lote ou orientações de armazenamento...',
      },
)

type Meta = Parameters<typeof fieldMessage>[0]
const message = (meta: Meta, name: string) => fieldMessage(meta, serverErrors[name], submitted)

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
      :description="texts.description"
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
        tone="brand"
        emphasis="strong"
        title="Prato"
        description="Vendido no cardápio: tem preço, lucro e margem."
        :icon="UtensilsCrossed"
      />
      <BaseOptionCard
        value="sub_recipe"
        tone="brand"
        emphasis="strong"
        title="Produção"
        description="Preparo intermediário: vira um insumo produzido no estoque."
        :icon="CookingPot"
      />
    </BaseOptionCardGroup>

    <!-- The name takes the whole width (manual test 2026-10-26, item 7) -->
    <div>
      <form.Field name="name">
        <template #default="{ field }">
          <div data-field="name">
            <BaseField :label="texts.name" :error="message(field.state.meta, 'name')" required>
              <BaseInput
                :model-value="field.state.value"
                name="name"
                autocomplete="off"
                :maxlength="RECIPE_LIMITS.nameMax"
                :placeholder="texts.namePlaceholder"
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
            <!-- Decision 16: the item follows the name of its sub-recipe -->
            <p v-if="editing && !isFinalDish" data-part="rename-hint" class="mt-1.5 text-xs text-text-muted">
              Renomear a produção também renomeia o insumo produzido.
            </p>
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
            :group="groupOf(recipeType)"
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

      <SubRecipeDataFields
        v-if="!isFinalDish"
        :form="form"
        :server-errors="serverErrors"
        :submitted="submitted"
        :editing="editing"
        :readonly="readonly"
        @edited="(field) => emit('edited', field)"
      />
      <div v-else data-field="servingContainer">
        <BaseField label="Tipo de embalagem (opcional)" :error="serverErrors.servingContainer">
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

    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <!-- A dish is always one dish: nothing to type (production review R7). A sub-recipe yields
           in its unit of control, as a suffix (Figma 401:2189) -->
      <div v-if="isFinalDish" data-field="dishYield">
        <BaseField label="Rendimento esperado">
          <BaseInput model-value="1 prato" name="dishYield" readonly />
        </BaseField>
        <p data-part="dish-yield-hint" class="mt-1.5 text-xs text-text-muted">O rendimento de um prato é sempre o próprio prato.</p>
        <p v-if="oldDishYield" data-part="old-dish-yield" class="mt-1 text-xs text-amber">
          Este prato foi cadastrado com rendimento de {{ oldDishYield }}. Pratos agora rendem 1 prato; o valor antigo fica
          só como registro e não entra no custo.
        </p>
      </div>
      <form.Field v-else name="yieldQuantity">
        <template #default="{ field }">
          <div data-field="yieldQuantity">
            <BaseField label="Rendimento total (lote padrão)" :error="message(field.state.meta, 'yieldQuantity')" required>
              <BaseDecimalInput
                :model-value="field.state.value"
                name="yieldQuantity"
                :places="3"
                fixed
                placeholder="0,000"
                :suffix="controlUnit ? CONTROL_UNIT_SUFFIXES[controlUnit] : undefined"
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
      <!-- A dish is sold as one dish: only a sub-recipe splits its yield in portions (review of the nomenclature) -->
      <form.Field v-if="!isFinalDish" name="portions">
        <template #default="{ field }">
          <div data-field="portions">
            <BaseField :label="texts.portions" :error="message(field.state.meta, 'portions')" required>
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
            <p v-if="portionMeasure" data-part="portion-measure" class="mt-1.5 text-xs text-text-muted">{{ portionMeasure }}</p>
          </div>
        </template>
      </form.Field>
    </div>

    <form.Field name="description">
      <template #default="{ field }">
        <div data-field="description">
          <BaseField :label="texts.notes" :error="message(field.state.meta, 'description')">
            <BaseTextarea
              :model-value="field.state.value"
              name="description"
              :maxlength="RECIPE_LIMITS.descriptionMax"
              :placeholder="texts.notesPlaceholder"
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
