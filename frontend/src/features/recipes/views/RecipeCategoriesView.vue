<script setup lang="ts">
import { ArrowLeft, Link2, NotebookText, Plus } from '@lucide/vue'
import { computed, nextTick, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseDialog, BaseTableFooter } from '@/shared/components'

import RecipeCategoriesTable from '../components/RecipeCategoriesTable.vue'
import RecipeCategoryFilters from '../components/RecipeCategoryFilters.vue'
import RecipeCategoryFormDialog from '../components/RecipeCategoryFormDialog.vue'
import RecipeGroupSwitch from '../components/RecipeGroupSwitch.vue'
import RecipeLinkCategoryDialog from '../components/RecipeLinkCategoryDialog.vue'
import { useRecipeCategories } from '../composables/useRecipeCategories'
import { useRecipeCategoryActions } from '../composables/useRecipeCategoryActions'
import { useRecipeCategoryFilters } from '../composables/useRecipeCategoryFilters'
import { useRecipeCategoryGroupActions } from '../composables/useRecipeCategoryGroupActions'
import { useRecipeGroupCounts } from '../composables/useRecipeGroupCounts'
import { useSuggestedRecipeCategories } from '../composables/useSuggestedRecipeCategories'
import { RECIPE_CATEGORIES_PAGE_SIZE, RECIPE_CATEGORY_GONE_NOTICE, RECIPE_GROUP_LABELS } from '../constants'
import { RECIPE_CATEGORIES_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import { RECIPE_GROUP_CATEGORY_LIMIT } from '../schemas/category.schema'
import type { RecipeCategory, RecipeCategoryAction, RecipeGroup } from '../types'
import { categoriesNoun } from '../utils'

// "Voltar para Fichas Técnicas" only when the user came from the recipes module (as the
// inventory categories): the button goes back to that exact page, its filters included
const router = useRouter()
const recipesPath = router.resolve({ name: RECIPES_OVERVIEW_ROUTE_NAME }).path
const backToRecipes = ((): string | null => {
  const back: unknown = history.state?.back
  if (typeof back !== 'string') return null
  const left = router.resolve(back)
  const inRecipes = left.path === recipesPath || left.path.startsWith(`${recipesPath}/`)
  return inRecipes && left.name !== RECIPE_CATEGORIES_ROUTE_NAME ? back : null
})()

const { filters, searchText, hasActiveFilters, applySearch, setGroup, setStatus, setPage, clear } = useRecipeCategoryFilters()
const categories = useRecipeCategories(filters)
const actions = useRecipeCategoryActions()
const suggested = useSuggestedRecipeCategories()
const group = computed(() => filters.value.group)
const groupActions = useRecipeCategoryGroupActions(group, actions.announce)
const { counts } = useRecipeGroupCounts()

const groupLabel = computed(() => RECIPE_GROUP_LABELS[group.value])
// The limit is enforced on a known count only: while it loads or fails, the API decides
const limitReached = computed(() => (counts.value[group.value] ?? 0) >= RECIPE_GROUP_CATEGORY_LIMIT)
// The suggested categories fill both groups: only offered to a company with none (§9)
const canSuggest = computed(() => counts.value.dish === 0 && counts.value.production === 0)
/** "3 de 15" in each tab; nothing while loading. */
const tabCounts = computed(() => {
  const label = (value: number | null) => (value === null ? undefined : `${value} de ${RECIPE_GROUP_CATEGORY_LIMIT}`)
  return { dish: label(counts.value.dish), production: label(counts.value.production) }
})
const tabGroup = computed<RecipeGroup>({
  get: () => group.value,
  set: (value) => void setGroup(value),
})

const page = computed(() => categories.data.value)
const loadError = computed(() => (categories.error.value ? toApiError(categories.error.value).message : null))

// The page asked is past the end (e.g. the last category of the last page was deleted)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// After a deletion the row is gone: the focus goes to the table title
watch(actions.removals, async () => {
  await nextTick()
  document.getElementById('recipe-categories-title')?.focus()
})

// --- form dialog (new and rename) ----------------------------------------------------------
const formOpen = ref(false)
const editing = shallowRef<RecipeCategory | null>(null)
const linkOpen = ref(false)

function openCreate(): void {
  editing.value = null
  formOpen.value = true
}

function onRequest(action: RecipeCategoryAction, category: RecipeCategory): void {
  if (action.kind === 'rename') {
    editing.value = category
    formOpen.value = true
    return
  }
  if (action.kind === 'unlink') {
    groupActions.requestUnlink(category)
    return
  }
  actions.request(action, category)
}

function onSaved(category: RecipeCategory, created: boolean): void {
  actions.announce(`${category.name} foi ${created ? 'criada' : 'renomeada'}.`)
}

function onGone(): void {
  actions.announce(RECIPE_CATEGORY_GONE_NOTICE)
}

async function useSuggested(): Promise<void> {
  const outcome = await suggested.suggest()
  actions.announce(outcome.message, outcome.tone)
}

const confirmOpen = computed({
  get: () => actions.confirmOpen.value,
  set: (value) => {
    if (!value) actions.cancel()
  },
})

const explanationOpen = computed({
  get: () => actions.explanation.value !== null,
  set: (value) => {
    if (!value) actions.closeExplanation()
  },
})

const unlinkOpen = computed({
  get: () => groupActions.confirmOpen.value,
  set: (value) => {
    if (!value) groupActions.cancelUnlink()
  },
})

const unlinkExplanationOpen = computed({
  get: () => groupActions.explanation.value !== null,
  set: (value) => {
    if (!value) groupActions.closeExplanation()
  },
})
</script>

<template>
  <section aria-labelledby="recipe-categories-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="max-w-2xl">
        <div v-if="backToRecipes" class="pb-3">
          <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
          <RouterLink v-slot="{ navigate }" :to="backToRecipes" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">
              Voltar para Fichas Técnicas
            </BaseButton>
          </RouterLink>
        </div>
        <!-- The overline of the recipes dashboard (Figma 398:1552) -->
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <NotebookText class="size-3.5" aria-hidden="true" />
          Módulo culinário
        </p>
        <h1 id="recipe-categories-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Categorias de Ficha</h1>
        <p class="mt-1 text-sm text-text-muted">
          Organize as fichas técnicas do cardápio. Categorias com fichas vinculadas podem ser inativadas, mas não excluídas.
        </p>
      </div>
      <div class="flex w-full flex-wrap gap-3 sm:w-auto">
        <BaseButton
          variant="secondary"
          :leading-icon="Link2"
          class="flex-1 sm:flex-none"
          :disabled="limitReached"
          @click="linkOpen = true"
        >
          Vincular existente
        </BaseButton>
        <BaseButton :leading-icon="Plus" class="flex-1 sm:flex-none" :disabled="limitReached" @click="openCreate">
          Nova Categoria
        </BaseButton>
      </div>
    </header>

    <RecipeGroupSwitch v-model="tabGroup" :counts="tabCounts" legend="Grupo de categorias" />
    <BaseAlert v-if="limitReached" tone="warning">
      Limite de {{ RECIPE_GROUP_CATEGORY_LIMIT }} categorias neste grupo atingido. Tire uma categoria do grupo antes de adicionar outra.
    </BaseAlert>

    <!-- Floats over the bottom of the screen: the message does not push the filters and the table (audit ENH-003).
         It clears itself after a few seconds (useCategoryActions) -->
    <div v-if="actions.notice.value" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>
    </div>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="recipe-categories-title" tabindex="-1" class="sr-only">Categorias de {{ groupLabel }}</h2>
      <RecipeCategoryFilters
        v-model:search-text="searchText"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <RecipeCategoriesTable
        :group="group"
        :categories="loadError ? [] : (page?.data ?? [])"
        :loading="categories.isPending.value"
        :busy="categories.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :suggesting="suggested.pending.value"
        :can-suggest="canSuggest"
        :limit-reached="limitReached"
        @request="onRequest"
        @clear-filters="clear"
        @retry="categories.refetch()"
        @suggest="useSuggested"
        @create="openCreate"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="RECIPE_CATEGORIES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="categoriesNoun"
        @update:page="setPage"
      />
    </div>

    <RecipeCategoryFormDialog
      v-model:open="formOpen"
      :category="editing"
      :group="group"
      :other-group-notice="(editing?.groups.length ?? 0) > 1"
      @saved="onSaved"
      @gone="onGone"
    />

    <RecipeLinkCategoryDialog v-model:open="linkOpen" :group="group" :link="groupActions.link" />

    <BaseConfirmDialog
      v-model:open="unlinkOpen"
      :title="groupActions.confirmation.value?.title ?? ''"
      :confirm-label="groupActions.confirmation.value?.confirmLabel ?? ''"
      tone="danger"
      :loading="groupActions.busy.value"
      @confirm="groupActions.confirmUnlink"
    >
      <p>{{ groupActions.confirmation.value?.body }}</p>
      <BaseAlert v-if="groupActions.dialogError.value" tone="danger" live class="mt-4">{{ groupActions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>

    <BaseDialog v-model:open="unlinkExplanationOpen" :title="groupActions.explanation.value?.title ?? ''" size="sm">
      <p class="text-sm text-text-body">{{ groupActions.explanation.value?.body }}</p>
      <template #footer>
        <BaseButton size="sm" @click="unlinkExplanationOpen = false">Entendi</BaseButton>
      </template>
    </BaseDialog>

    <BaseConfirmDialog
      v-model:open="confirmOpen"
      :title="actions.confirmation.value?.title ?? ''"
      :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
      :tone="actions.confirmation.value?.tone"
      :loading="actions.busy.value"
      @confirm="actions.confirm"
    >
      <p>{{ actions.confirmation.value?.body }}</p>
      <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>

    <BaseDialog v-model:open="explanationOpen" :title="actions.explanation.value?.title ?? ''" size="sm">
      <p class="text-sm text-text-body">{{ actions.explanation.value?.body }}</p>
      <template #footer>
        <BaseButton size="sm" @click="explanationOpen = false">Entendi</BaseButton>
      </template>
    </BaseDialog>
  </section>
</template>
