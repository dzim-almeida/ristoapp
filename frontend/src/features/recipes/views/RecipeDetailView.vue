<script setup lang="ts">
import { ArrowLeft, FileText } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseCard, BaseEmptyState, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import MissingCostsAlert from '../components/MissingCostsAlert.vue'
import RecipeDeactivateDialog from '../components/RecipeDeactivateDialog.vue'
import RecipeDeleteDialog from '../components/RecipeDeleteDialog.vue'
import RecipeDetailCards from '../components/RecipeDetailCards.vue'
import RecipeDetailComposition from '../components/RecipeDetailComposition.vue'
import RecipeDetailCosts from '../components/RecipeDetailCosts.vue'
import RecipeDetailHeader from '../components/RecipeDetailHeader.vue'
import RecipeDetailShelfLife from '../components/RecipeDetailShelfLife.vue'
import RecipeDetailSteps from '../components/RecipeDetailSteps.vue'
import RecipeHistoryList from '../components/RecipeHistoryList.vue'
import SingleDishPortions from '../components/SingleDishPortions.vue'
import { useRecipe } from '../composables/useRecipe'
import { useRecipeActions } from '../composables/useRecipeActions'
import { useRecipeHistory } from '../composables/useRecipeHistory'
import { handNotice, takeNotice, useRecipeNavigation } from '../composables/useRecipeNavigation'
import { useRecipesApi } from '../composables/useRecipesApi'

const { recipeId } = defineProps<{ recipeId: string }>()

// One reading page for every role and for the shared device (Tech-spec 38 D4): the API hides
// the values from the cook, and the page hides what is not for them
const { canEdit, isAdmin, canViewCosts, detailRouteName } = useRecipesApi()
const { backToList } = useRecipeNavigation()

const id = computed(() => recipeId)
const { query, recipe, notFound, loadError } = useRecipe(id)

const isPreparation = computed(() => recipe.value?.recipe_type === 'sub_recipe')
const missingCosts = computed(() => {
  if (!canViewCosts.value) return []
  return (recipe.value?.items ?? []).filter((line) => line.missing_cost).map((line) => line.inventory_item.name)
})

// --- history ---------------------------------------------------------------------------------
const historyPage = ref(1)
// A preparation of the composition opens in this same page
watch(id, () => (historyPage.value = 1))
const historyQuery = useRecipeHistory(id, historyPage, computed(() => canEdit.value && recipe.value !== undefined))
const historyError = computed(() => (historyQuery.error.value ? toApiError(historyQuery.error.value).message : null))

// --- actions ---------------------------------------------------------------------------------
const actions = useRecipeActions({
  leave: (notice) => {
    handNotice(notice)
    return backToList()
  },
})
const left = takeNotice()
if (left) actions.say(left.message, left.tone)

const deactivateOpen = computed({
  get: () => actions.pending.value !== null,
  set: (open) => {
    if (!open) actions.cancel()
  },
})

// --- dish with several portions (Tech-spec 30, §6.1 here) ---------------------------------------
/** The notice leaves with the button that opened the dialog: the focus goes to the title. */
async function showConverted(message: string, tone: 'success' | 'danger' = 'success'): Promise<void> {
  historyPage.value = 1
  actions.say(message, tone)
  await nextTick()
  document.getElementById('recipe-detail-title')?.focus()
}

async function onPortionsChanged(message: string): Promise<void> {
  void historyQuery.refetch()
  await query.refetch()
  await showConverted(message, 'danger')
}
</script>

<template>
  <section aria-labelledby="recipe-detail-title" class="mx-auto flex max-w-5xl flex-col gap-6">
    <div>
      <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="backToList">Voltar para Fichas Técnicas</BaseButton>
    </div>

    <BaseEmptyState
      v-if="notFound"
      id="recipe-detail-title"
      title="Ficha técnica não encontrada."
      description="Ela pode ter sido excluída ou não pertencer a este restaurante."
      as="h1"
    />

    <BaseEmptyState
      v-else-if="loadError && !recipe"
      id="recipe-detail-title"
      title="Não foi possível carregar a ficha técnica"
      :description="loadError"
      as="h1"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <div v-else-if="!recipe" class="flex flex-col gap-4" aria-busy="true">
      <h1 id="recipe-detail-title" class="sr-only">Carregando ficha técnica</h1>
      <BaseSkeleton width="w-64" height="h-8" />
      <BaseSkeleton width="w-40" height="h-4" />
      <BaseSkeleton width="w-full" height="h-64" />
    </div>

    <template v-else>
      <RecipeDetailHeader
        :recipe="recipe"
        :show-values="canViewCosts"
        :can-edit="canEdit"
        :can-delete="isAdmin"
        :disabled="actions.busy.value"
        @request="actions.request"
      />

      <BaseAlert v-if="actions.notice.value" :floating="actions.noticeTone.value === 'success'" :tone="actions.noticeTone.value" live>
        {{ actions.notice.value }}
      </BaseAlert>

      <BaseAlert v-if="!recipe.is_active" data-part="inactive">
        Esta ficha está inativa. Ela não entra nos indicadores de Fichas Técnicas.
        <template v-if="canEdit" #actions>
          <BaseButton variant="secondary" size="sm" :loading="actions.busy.value" @click="actions.request({ kind: 'reactivate' }, recipe)">
            Reativar
          </BaseButton>
        </template>
      </BaseAlert>
      <SingleDishPortions
        v-if="canEdit"
        :recipe="recipe"
        @applied="(_converted, message) => showConverted(message)"
        @changed="onPortionsChanged"
        @gone="query.refetch()"
      />
      <MissingCostsAlert :names="missingCosts" :dish="!isPreparation" />

      <RecipeDetailCards :recipe="recipe" :show-values="canViewCosts" />

      <BaseCard size="lg">
        <RecipeDetailComposition
          :lines="recipe.items"
          :ingredients-cost="recipe.financials?.ingredients_cost"
          :show-values="canViewCosts"
          :link-stock="canEdit"
          :detail-route-name="detailRouteName"
        />
      </BaseCard>

      <BaseCard size="lg">
        <RecipeDetailSteps :steps="recipe.steps" :prep-time="recipe.prep_time_minutes" />
      </BaseCard>

      <BaseCard v-if="isPreparation" size="lg">
        <RecipeDetailShelfLife :lives="recipe.shelf_lives" :item-id="canEdit ? recipe.inventory_item?.id : null" />
      </BaseCard>

      <BaseCard v-if="canViewCosts && recipe.financials" size="lg">
        <RecipeDetailCosts :financials="recipe.financials" :missing-cost="recipe.missing_cost" />
      </BaseCard>

      <BaseCard v-if="recipe.description || recipe.serving_container" size="lg">
        <section class="flex flex-col gap-5" aria-labelledby="recipe-description-title">
          <BaseSectionHeader id="recipe-description-title" title="Descrição" :icon="FileText" />
          <p v-if="recipe.description" class="text-sm break-words whitespace-pre-line text-text">{{ recipe.description }}</p>
          <p v-if="recipe.serving_container" class="text-sm text-text-body">
            Recipiente de serviço: <strong class="font-semibold text-text">{{ recipe.serving_container }}</strong>
          </p>
        </section>
      </BaseCard>

      <BaseCard v-if="canEdit" size="lg">
        <RecipeHistoryList
          v-model:page="historyPage"
          :entries="historyQuery.data.value?.data ?? []"
          :meta="historyQuery.data.value?.meta ?? null"
          :yield-unit="recipe.yield_unit"
          :loading="historyQuery.isPending.value"
          :error="historyError"
          @retry="historyQuery.refetch()"
        />
      </BaseCard>

      <RecipeDeactivateDialog
        v-model:open="deactivateOpen"
        :pending="actions.pending.value"
        :loading="actions.busy.value"
        :error="actions.dialogError.value"
        @confirm="actions.confirm"
      />
      <RecipeDeleteDialog
        :deleting="actions.deleting.value"
        :loading="actions.busy.value"
        :error="actions.dialogError.value"
        @confirm="actions.confirmDelete"
        @deactivate="actions.deactivateInstead"
        @cancel="actions.cancel"
      />
    </template>
  </section>
</template>
