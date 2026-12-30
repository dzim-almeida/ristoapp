<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, onScopeDispose, ref, shallowRef, useTemplateRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseCard, BaseConfirmDialog, BaseEmptyState, BaseSkeleton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import FinalDishFinancials from '../components/FinalDishFinancials.vue'
import RecipeCompositionSection from '../components/RecipeCompositionSection.vue'
import RecipeDataSection from '../components/RecipeDataSection.vue'
import RecipeFormFooter from '../components/RecipeFormFooter.vue'
import RecipeFormHeader from '../components/RecipeFormHeader.vue'
import RecipeSavedDialog from '../components/RecipeSavedDialog.vue'
import RecipeShelfLifeSection from '../components/RecipeShelfLifeSection.vue'
import RecipeStepsSection from '../components/RecipeStepsSection.vue'
import SemiPreparedLinkNotice from '../components/SemiPreparedLinkNotice.vue'
import SemiPreparedStockSection from '../components/SemiPreparedStockSection.vue'
import SingleDishDialog from '../components/SingleDishDialog.vue'
import SingleDishNotice from '../components/SingleDishNotice.vue'
import SubRecipeFinancials from '../components/SubRecipeFinancials.vue'
import { useConservationModeOptions } from '../composables/useConservationModes'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { useRecipe } from '../composables/useRecipe'
import { useRecipeCopy } from '../composables/useRecipeCopy'
import { handNotice, useRecipeNavigation } from '../composables/useRecipeNavigation'
import { useRecipesApi } from '../composables/useRecipesApi'
import { useRecipeCosting } from '../composables/useRecipeCosting'
import { useRecipeForm, type RecipeFieldErrors } from '../composables/useRecipeForm'
import { useSaveRecipe, type SaveResult } from '../composables/useSaveRecipe'
import { useServingContainers } from '../composables/useServingContainers'
import { NOTICE_MS, recipeKeys } from '../constants'
import { RECIPE_NEW_ROUTE_NAME, RECIPE_ROUTE_NAME } from '../route'
import {
  emptyShelfLine,
  readPortions,
  recipeEditSchema,
  recipeFormDefaults,
  recipeFormSchema,
  recipeFormValues,
} from '../schemas/recipe-form.schema'
import type {
  CompositionLineValues,
  ControlUnit,
  FinalDishFinancials as FinalDishFinancialsValues,
  LineCost,
  Recipe,
  RecipeFormValues,
  RecipeType,
  ShelfLifeLineValues,
  SingleDishMode,
  SubRecipeFinancials as SubRecipeFinancialsValues,
} from '../types'

const { recipeId = null } = defineProps<{
  /** Route param of the edition; absent on /fichas-tecnicas/nova (Tech-spec 07 §5). */
  recipeId?: string | null
}>()

const route = useRoute()
const router = useRouter()
// The route lets in only who writes; the others read the detail (Tech-spec 38 §6.4)
const { isAdmin, overviewRouteName } = useRecipesApi()
const { backToList, backToDetail } = useRecipeNavigation()
const isNew = computed(() => recipeId === null)
// The edition does not check the stock of a sub-recipe: it is managed in the inventory (decision 8)
const schema = recipeId === null ? recipeFormSchema : recipeEditSchema

const id = computed(() => recipeId)
const { query, recipe, notFound, loadError } = useRecipe(id)
const containers = useServingContainers()
const { create, update, reactivate, isPending } = useSaveRecipe()
const queryClient = useQueryClient()

// "nova?tipo=sub-receita" opens on "Preparo" (§5); the URL slug is code and keeps its name
const initialType: RecipeType = route.query.tipo === 'sub-receita' ? 'sub_recipe' : 'final_dish'

// --- notice ----------------------------------------------------------------------------------
const notice = ref<{ message: string; tone: 'success' | 'danger' } | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined
function say(message: string, tone: 'success' | 'danger' = 'success'): void {
  clearTimeout(noticeTimer)
  notice.value = { message, tone }
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}
onScopeDispose(() => clearTimeout(noticeTimer))

// --- form ------------------------------------------------------------------------------------
const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<RecipeFieldErrors>({})
const submitted = ref(false)
/** By item: the lines move when another one is removed. */
const touchedRows = ref(new Set<string>())
const touchedShelfLines = ref(new Set<number>())
const prepTouched = ref(false)
const gone = ref(false)
const saved = ref<{ id: string; name: string; code: string; subRecipe: boolean } | null>(null)
const savedOpen = ref(false)

const form = useRecipeForm({
  schema,
  defaultValues: recipeFormDefaults(initialType),
  onSubmit: async (current) => {
    if (isPending.value) return
    alert.value = null
    serverErrors.value = {}
    const result: SaveResult = recipe.value ? await update(recipe.value, current) : await create(current)
    if ('recipe' in result) {
      // Saved: leaving asks nothing
      baseline.value = current
      if (isNew.value) {
        saved.value = { id: result.recipe.id, name: result.recipe.name, code: result.recipe.code, subRecipe: result.recipe.recipe_type === 'sub_recipe' }
        savedOpen.value = true
      } else {
        handNotice({ message: 'Alterações salvas.', tone: 'success' })
        await backToDetail(result.recipe.id)
      }
      return
    }
    const { feedback } = result
    if (feedback.gone) {
      gone.value = true
      return
    }
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    // CATEGORY_NOT_IN_RECIPE_GROUP: the options of the group may have changed since they loaded (Tech-spec 21 §8)
    if ('categoryId' in feedback.fields) void queryClient.invalidateQueries({ queryKey: recipeKeys.categoryOptions })
    await focusFirst(Object.keys(feedback.fields))
  },
  onSubmitInvalid: () => void focusFirst(Object.keys(clientIssues.value)),
})

const values = form.useStore((state) => state.values)
const recipeType = computed(() => values.value.recipeType)
// Before the watchers below: a recipe already in the cache starts the form at once, and resets the costs
const costing = useRecipeCosting(values)

/** The values the form started from: dirty is any difference from them. */
const baseline = ref<RecipeFormValues>(recipeFormDefaults(initialType))
const dirty = computed(() => JSON.stringify(values.value) !== JSON.stringify(baseline.value))

function startFrom(current: Recipe): void {
  const next = recipeFormValues(current)
  form.reset(next)
  baseline.value = next
  serverErrors.value = {}
  alert.value = null
  submitted.value = false
  touchedRows.value = new Set()
  touchedShelfLines.value = new Set()
  costing.reset()
}

// The form starts from the recipe when it arrives; later reloads do not wipe what is typed
let loadedFor: string | null = null
watch(
  recipe,
  (current) => {
    if (!current || loadedFor === current.id) return
    loadedFor = current.id
    startFrom(current)
  },
  { immediate: true },
)

// --- copy of another recipe (Tech-spec 37 §6.6) ----------------------------------------------
const copy = useRecipeCopy(isNew)
let copiedFrom: string | null = null
watch(
  copy.values,
  (next) => {
    if (!next || copiedFrom === copy.sourceId.value) return
    copiedFrom = copy.sourceId.value
    // The baseline stays an empty form: a copy not saved is already a change
    form.reset(next)
    baseline.value = recipeFormDefaults(next.recipeType)
    void nextTick(() => {
      const name = formElement.value?.querySelector<HTMLInputElement>('input[name="name"]')
      name?.focus()
      name?.select()
    })
  },
  { immediate: true },
)

// --- client errors of the rows, the list and the prep time (Tech-spec 07 §6.2) --------------
const clientIssues = computed<Record<string, string>>(() => {
  const result = schema.safeParse(values.value)
  const map: Record<string, string> = {}
  for (const issue of result.error?.issues ?? []) map[issue.path.join('.')] ??= issue.message
  return map
})

const rowErrors = computed<Record<number, string>>(() => {
  const errors: Record<number, string> = {}
  values.value.items.forEach((line, index) => {
    const server = serverErrors.value[`items[${index}]`]
    const show = submitted.value || touchedRows.value.has(line.itemId)
    const client = show
      ? Object.entries(clientIssues.value).find(([path]) => path.startsWith(`items.${index}.`))?.[1]
      : undefined
    const message = server ?? client
    if (message) errors[index] = message
  })
  return errors
})
const listError = computed(() => serverErrors.value.items ?? (submitted.value ? clientIssues.value.items : undefined))

// "Validade" (Tech-spec 11): a touched line shows its error at once (the ceiling, §9.3)
const shelfLineErrors = computed<Record<number, string>>(() => {
  const errors: Record<number, string> = {}
  values.value.shelfLives.forEach((_, index) => {
    const server = serverErrors.value[`shelfLives[${index}]`]
    const show = submitted.value || touchedShelfLines.value.has(index)
    const client = show
      ? Object.entries(clientIssues.value).find(([path]) => path.startsWith(`shelfLives.${index}.`))?.[1]
      : undefined
    const message = server ?? client
    if (message) errors[index] = message
  })
  return errors
})
const shelfListError = computed(
  () => serverErrors.value.shelfLives ?? (submitted.value || touchedShelfLines.value.size > 0 ? clientIssues.value.shelfLives : undefined),
)

function setShelfLives(lines: ShelfLifeLineValues[]): void {
  const rest = Object.fromEntries(Object.entries(serverErrors.value).filter(([field]) => !field.startsWith('shelfLives')))
  serverErrors.value = rest
  form.setFieldValue('shelfLives', lines)
}
const prepTimeError = computed(
  () => serverErrors.value.prepTime ?? (submitted.value || prepTouched.value ? clientIssues.value.prepTime : undefined),
)

function clearServerError(field: string): void {
  if (!(field in serverErrors.value)) return
  const { [field]: _removed, ...rest } = serverErrors.value
  serverErrors.value = rest
}

function setItems(items: CompositionLineValues[]): void {
  // A row changed: its API error no longer holds (the indexes may have moved, so all go)
  const rest = Object.fromEntries(Object.entries(serverErrors.value).filter(([field]) => !field.startsWith('items')))
  serverErrors.value = rest
  form.setFieldValue('items', items)
}

function setType(type: RecipeType): void {
  // Name, category, composition, steps and labor stay (§9.1)
  form.setFieldValue('recipeType', type)
  // A sub-recipe always shows a line to choose the mode (Tech-spec 11 §9.3)
  if (type === 'sub_recipe' && values.value.shelfLives.length === 0) form.setFieldValue('shelfLives', [emptyShelfLine()])
}

// --- focus -----------------------------------------------------------------------------------
const FIELD_ORDER = [
  'name',
  'categoryId',
  'controlUnit',
  'servingContainer',
  'yieldQuantity',
  'yieldUnit',
  'portions',
  'description',
  'initialStock',
  'minStock',
  'maxStock',
  'items',
  'prepTime',
  'shelfLives',
  'laborCost',
  'lossesCost',
  'additionalCosts',
  'otherFees',
  'markup',
  'menuPrice',
]

async function focusFirst(fields: string[]): Promise<void> {
  const tops = fields.map((field) => field.split(/[.[]/)[0]!)
  const first = FIELD_ORDER.find((field) => tops.includes(field))
  if (!first) return
  await nextTick()
  const container = formElement.value?.querySelector<HTMLElement>(`[data-field="${first}"]`)
  container?.querySelector<HTMLElement>('input, textarea, button, [tabindex]:not([tabindex="-1"])')?.focus()
}

function onSubmit(): void {
  submitted.value = true
  void form.handleSubmit()
}

// --- live costs (§8.2) -----------------------------------------------------------------------
/** The preview, or the saved recipe until the first change. */
const sourceFinancials = computed(() => costing.costing.value?.financials ?? recipe.value?.financials ?? null)
const financials = computed<FinalDishFinancialsValues | null>(() => {
  const source = sourceFinancials.value
  return source && 'markup' in source ? source : null
})
const subFinancials = computed<SubRecipeFinancialsValues | null>(() => {
  const source = sourceFinancials.value
  return source && 'losses_cost' in source ? source : null
})

const lineCosts = computed<Record<string, LineCost>>(() => {
  const preview = costing.costing.value
  if (preview) {
    return Object.fromEntries(
      preview.items.map((line) => [
        line.inventory_item_id,
        { cost: line.cost, missingCost: line.missing_cost, subRecipeId: line.sub_recipe_id },
      ]),
    )
  }
  return Object.fromEntries(
    (recipe.value?.items ?? []).map((line) => [
      line.inventory_item.id,
      { cost: line.cost, missingCost: line.missing_cost, subRecipeId: line.inventory_item.sub_recipe_id },
    ]),
  )
})
/** Ingredients without cost, by name (review R1). */
const missingCosts = computed(() =>
  values.value.items.filter((line) => lineCosts.value[line.itemId]?.missingCost).map((line) => line.itemName),
)
/** The fees of an old recipe show until they are saved as zero (Tech-spec 37 §6.1). */
const showOtherFees = computed(() => compareDecimal(baseline.value.otherFees ?? '0', '0') > 0)

// --- navigation ------------------------------------------------------------------------------
/** Out of the form: the recipe on the edition, the list with its filters on the registration. */
const goBack = () => (recipeId === null ? backToList() : backToDetail(recipeId))

// Without the form on screen there is nothing left to lose
const { confirmOpen: discardOpen, discard } = useLeaveGuard(
  computed(() => dirty.value && !notFound.value && !gone.value),
)

/** "Cadastrar outra": a clean form, still on the registration (§9.5). */
function registerAnother(): void {
  const type = copy.sourceId.value ? recipeType.value : initialType
  if (copy.sourceId.value) void router.replace({ name: RECIPE_NEW_ROUTE_NAME, query: type === 'sub_recipe' ? { tipo: 'sub-receita' } : {} })
  const fresh = recipeFormDefaults(type)
  form.reset(fresh)
  baseline.value = fresh
  submitted.value = false
  touchedRows.value = new Set()
  touchedShelfLines.value = new Set()
  prepTouched.value = false
  serverErrors.value = {}
  alert.value = null
  costing.reset()
  window.scrollTo({ top: 0 })
}

const reactivating = ref(false)
async function onReactivate(): Promise<void> {
  const current = recipe.value
  if (!current) return
  reactivating.value = true
  const result = await reactivate(current)
  reactivating.value = false
  if ('recipe' in result) {
    await query.refetch()
    say('Ficha reativada.')
  } else {
    say(result.feedback.alert ?? 'Não foi possível reativar a ficha.', 'danger')
  }
}

// --- dish with several portions (Tech-spec 30) ---------------------------------------------------
const severalPortions = computed(() => recipe.value?.recipe_type === 'final_dish' && recipe.value.portions > 1)
/** What the dialog is about; it keeps the recipe as it was while it closes. */
const singleDish = shallowRef<{ recipe: Recipe; mode: SingleDishMode } | null>(null)
const singleDishOpen = ref(false)

function answerPortions(mode: SingleDishMode): void {
  if (!recipe.value || dirty.value) return
  singleDish.value = { recipe: recipe.value, mode }
  singleDishOpen.value = true
}

/** The notice leaves with the button that opened the dialog: the focus goes to the title, not to the top of the page. */
async function focusTitle(): Promise<void> {
  await nextTick()
  document.getElementById('recipe-form-title')?.focus()
}

function onSingleDish(converted: Recipe): void {
  startFrom(converted)
  say(singleDish.value?.mode === 'divide' ? `Ficha dividida por ${singleDish.value.recipe.portions}.` : 'Ficha corrigida para 1 prato.')
  void focusTitle()
}

/** Someone changed the recipe since it was opened: the form shows it as it is now. */
async function onPortionsChanged(message: string): Promise<void> {
  const { data } = await query.refetch()
  if (data) startFrom(data)
  say(message, 'danger')
  await focusTitle()
}

// --- texts -----------------------------------------------------------------------------------
const TYPE_LABELS: Record<RecipeType, string> = { final_dish: 'Prato', sub_recipe: 'Preparo' }
const title = computed(() => (isNew.value ? 'Cadastro de Ficha Técnica' : (recipe.value?.name ?? '')))
const subtitle = computed(() =>
  isNew.value || !recipe.value
    ? 'Preencha os dados da ficha técnica.'
    : `${recipe.value.code} · ${TYPE_LABELS[recipe.value.recipe_type]}`,
)
// Active modes for the "Validade" block
const modeOptions = useConservationModeOptions(computed(() => recipeType.value === 'sub_recipe'))

const saveLabel = computed(() => (recipeType.value === 'final_dish' ? 'Salvar prato' : 'Salvar preparo'))
const isSubRecipe = computed(() => recipeType.value === 'sub_recipe')
const savedMessage = computed(() =>
  saved.value?.subRecipe
    ? `A ficha ${saved.value.name} foi salva com o código ${saved.value.code}, e o insumo produzido já está no estoque.`
    : `A ficha ${saved.value?.name} foi salva com o código ${saved.value?.code}.`,
)
</script>

<template>
  <section aria-labelledby="recipe-form-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <BaseEmptyState
      v-if="notFound || gone || copy.notFound.value"
      id="recipe-form-title"
      title="Ficha técnica não encontrada."
      description="Ela pode ter sido excluída ou não pertencer a este restaurante."
      as="h1"
    >
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: overviewRouteName }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Fichas Técnicas</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseEmptyState
      v-else-if="loadError && !recipe"
      id="recipe-form-title"
      title="Não foi possível carregar a ficha técnica"
      :description="loadError"
      as="h1"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <BaseEmptyState
      v-else-if="copy.loadError.value && !copy.source.value"
      id="recipe-form-title"
      title="Não foi possível carregar a ficha técnica"
      :description="copy.loadError.value"
      as="h1"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="copy.retry">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <!-- An old dish of many portions: its quantities may be of one dish or of all (Tech-spec 30) -->
    <BaseEmptyState
      v-else-if="copy.blocked.value"
      id="recipe-form-title"
      title="Resolva as porções desta ficha antes de duplicar."
      :description="`${copy.source.value!.name} está com ${copy.source.value!.portions} porções, e um prato é sempre 1.`"
      as="h1"
    >
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: RECIPE_ROUTE_NAME, params: { recipeId: copy.source.value!.id } }" custom>
          <BaseButton variant="secondary" @click="navigate">Abrir a ficha</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <div v-else-if="isNew ? copy.sourceId.value && !copy.values.value : !recipe" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="recipe-form-title" class="sr-only">Carregando ficha técnica</h1>
      <BaseSkeleton width="w-64" height="h-8" />
      <BaseSkeleton width="w-full" height="h-64" />
    </div>

    <template v-else>
      <RecipeFormHeader
        :title="title"
        :subtitle="subtitle"
        :inactive="recipe ? !recipe.is_active : false"
        :back-label="isNew ? 'Voltar para Fichas Técnicas' : 'Voltar para a ficha'"
        :reactivating="reactivating"
        @back="goBack"
        @reactivate="onReactivate"
      />

      <BaseAlert v-if="notice" :floating="notice.tone === 'success'" :tone="notice.tone" live>{{ notice.message }}</BaseAlert>

      <BaseAlert v-if="copy.source.value" tone="info">Cópia de {{ copy.source.value.name }}. Nada foi salvo ainda.</BaseAlert>
      <SingleDishNotice v-if="severalPortions && recipe" :recipe="recipe" :locked="dirty" @answer="answerPortions" />

      <form ref="formElement" novalidate aria-labelledby="recipe-form-title" class="flex flex-col gap-6" @submit.prevent="onSubmit">
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <BaseCard size="lg" as="div">
          <RecipeDataSection
            :form="form"
            :server-errors="serverErrors"
            :submitted="submitted"
            :show-type="isNew"
            :editing="!isNew"
            :can-manage-categories="isAdmin"
            :current-category="recipe?.category ?? null"
            :serving-containers="containers.data.value ?? []"
            @edited="clearServerError"
            @update:type="setType"
          />
        </BaseCard>

        <!-- The stock of the semi-prepared item: set on the creation, managed in the inventory after
             (decision 8, D1) -->
        <template v-if="isSubRecipe">
          <BaseCard v-if="isNew" size="lg" as="div">
            <SemiPreparedStockSection
              :form="form"
              :server-errors="serverErrors"
              :submitted="submitted"
              :consolidated-cost="costing.costing.value?.financials.consolidated_cost ?? null"
              @edited="clearServerError"
            />
          </BaseCard>
          <SemiPreparedLinkNotice
            v-else-if="recipe?.inventory_item"
            :item-id="recipe.inventory_item.id"
            :name="recipe.name"
            :control-unit="(values.controlUnit ?? 'kg') as ControlUnit"
          />
        </template>

        <BaseCard size="lg" as="div">
          <RecipeCompositionSection
            :items="values.items"
            :costs="lineCosts"
            :ingredients-cost="sourceFinancials?.ingredients_cost ?? null"
            :row-errors="rowErrors"
            :list-error="listError"
            @update:items="setItems"
            @touched="(itemId) => touchedRows.add(itemId)"
          />
        </BaseCard>

        <BaseCard size="lg" as="div">
          <RecipeStepsSection
            :steps="values.steps"
            :prep-time="values.prepTime"
            :error="serverErrors.steps"
            :prep-time-error="prepTimeError"
            @update:steps="(steps) => form.setFieldValue('steps', steps)"
            @update:prep-time="
              (prepTime) => {
                form.setFieldValue('prepTime', prepTime)
                clearServerError('prepTime')
              }
            "
            @prep-time-blur="prepTouched = true"
          />
        </BaseCard>

        <BaseCard v-if="isSubRecipe" size="lg" as="div">
          <RecipeShelfLifeSection
            :lines="values.shelfLives"
            :options="modeOptions.data.value ?? []"
            :saved="(recipe ?? copy.source.value)?.shelf_lives ?? []"
            :errors="shelfLineErrors"
            :list-error="shelfListError"
            :can-manage="isAdmin"
            @update:lines="setShelfLives"
            @touched="(index) => touchedShelfLines.add(index)"
          />
        </BaseCard>

        <BaseCard v-if="isSubRecipe" size="lg" as="div">
          <SubRecipeFinancials
            :form="form"
            :financials="subFinancials"
            :portions="readPortions(values.portions)"
            :missing-costs="missingCosts"
            :stale="costing.loading.value"
            :failed="costing.failed.value"
            :server-errors="serverErrors"
            :submitted="submitted"
            @edited="clearServerError"
          />
        </BaseCard>
        <BaseCard v-else size="lg" as="div">
          <FinalDishFinancials
            :form="form"
            :financials="financials"
            :missing-costs="missingCosts"
            :show-other-fees="showOtherFees"
            :stale="costing.loading.value"
            :failed="costing.failed.value"
            :server-errors="serverErrors"
            :submitted="submitted"
            @edited="clearServerError"
          />
        </BaseCard>

        <RecipeFormFooter :save-label="saveLabel" :saving="isPending" @cancel="goBack" />
      </form>

      <RecipeSavedDialog
        v-if="saved"
        v-model:open="savedOpen"
        :message="savedMessage"
        @another="registerAnother"
        @view="backToDetail(saved.id)"
      />

      <SingleDishDialog
        v-if="singleDish"
        v-model:open="singleDishOpen"
        :recipe="singleDish.recipe"
        :mode="singleDish.mode"
        @applied="onSingleDish"
        @changed="onPortionsChanged"
        @gone="gone = true"
      />

      <BaseConfirmDialog
        v-model:open="discardOpen"
        title="Descartar alterações?"
        confirm-label="Descartar"
        cancel-label="Continuar editando"
        tone="danger"
        @confirm="discard"
      >
        <p>As informações preenchidas serão perdidas.</p>
      </BaseConfirmDialog>
    </template>
  </section>
</template>
