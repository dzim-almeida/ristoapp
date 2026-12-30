<script setup lang="ts">
import { FileText, Plus, Snowflake, Upload } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import RecipeDeactivateDialog from '../components/RecipeDeactivateDialog.vue'
import RecipeDeleteDialog from '../components/RecipeDeleteDialog.vue'
import RecipeGroupSwitch from '../components/RecipeGroupSwitch.vue'
import RecipesFilters from '../components/RecipesFilters.vue'
import RecipesSummaryCards from '../components/RecipesSummaryCards.vue'
import RecipesTable from '../components/RecipesTable.vue'
import { useRecipeCategoryOptions } from '../composables/useRecipeCategoryOptions'
import { useRecipes } from '../composables/useRecipes'
import { useRecipesApi } from '../composables/useRecipesApi'
import { useRecipesFilters } from '../composables/useRecipesFilters'
import { useRecipesSummary } from '../composables/useRecipesSummary'
import { useRecipeActions } from '../composables/useRecipeActions'
import { takeNotice } from '../composables/useRecipeNavigation'
import { RECIPES_PAGE_SIZE } from '../constants'
import { CONSERVATION_MODES_ROUTE_NAME, RECIPE_CATEGORIES_ROUTE_NAME, RECIPE_IMPORT_ROUTE_NAME, RECIPE_NEW_ROUTE_NAME } from '../route'
import { recipeTypeToUrl } from '../schemas/filters.schema'
import type { RecipeGroup } from '../types'
import { groupOf, recipesNoun, typeOf } from '../utils'

// The API also answers null values and 403: the role here is a convenience (decision 31). On the
// shared device the reader is the cook profile, read only (Tech-spec 16)
const recipeImportNotice = typeof history.state?.recipeImportNotice === 'string' ? history.state.recipeImportNotice : ''
if (recipeImportNotice) history.replaceState({ ...history.state, recipeImportNotice: undefined }, '')

const { device, canEdit, isAdmin, canViewCosts, detailRouteName } = useRecipesApi()
const phone = useMediaQuery('(max-width: 639px)')

const {
  filters,
  searchText,
  hasActiveFilters,
  applySearch,
  setCategory,
  setType,
  setStatus,
  setHealth,
  setPage,
  clear,
} = useRecipesFilters()
// The tab is the type; the device has none and lists every type (Tech-spec 21 D1, D7)
const tab = computed(() => filters.value.type ?? 'final_dish')
// Health only exists for final dishes, and the cook never sends it: the API refuses it (D3), even from an old link
const showHealth = computed(() => canViewCosts.value && filters.value.type !== 'sub_recipe')
const listFilters = computed(() => (showHealth.value ? filters.value : { ...filters.value, health: null }))
const recipes = useRecipes(listFilters)
const summary = useRecipesSummary(tab, !device)
// Only the categories linked to the group of the tab (Tech-spec 21 §7.3); the device has no group
const categoryOptions = useRecipeCategoryOptions(() => (filters.value.type ? groupOf(filters.value.type) : undefined))

const tabGroup = computed<RecipeGroup>({
  get: () => groupOf(tab.value),
  set: (group) => void setType(typeOf(group)),
})
/** "Nova ficha técnica" opens the form already in the type of the tab (D9). */
const newRecipeTo = computed(() => ({
  name: RECIPE_NEW_ROUTE_NAME,
  query: filters.value.type ? { tipo: recipeTypeToUrl(filters.value.type) } : {},
}))
const actions = useRecipeActions()
// "Ficha excluída.", from the page of the recipe (Tech-spec 38 §6.2)
const left = takeNotice()
if (left) actions.say(left.message, left.tone)

const page = computed(() => recipes.data.value)
const loadError = computed(() => (recipes.error.value ? toApiError(recipes.error.value).message : null))
const rows = computed(() => (loadError.value ? [] : (page.value?.data ?? [])))

function retry(): void {
  void recipes.refetch()
  if (!device) void summary.refetch()
}

// The page asked is past the end (e.g. the last recipe of the last page was deactivated)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// A health filter of the URL on the production tab goes away: a sub-recipe has none, and keeping it
// would empty the list without explanation (Tech-spec 21 §7.3)
watch(
  [() => filters.value.type, () => filters.value.health],
  ([type, health]) => {
    if (type === 'sub_recipe' && health) void setHealth(null)
  },
  { immediate: true },
)

// A category of the URL that is no longer an option: the filter goes away instead of an
// empty list without explanation (as Inventory 05 D5)
watch(
  [() => categoryOptions.data.value, () => filters.value.categoryId],
  ([options, categoryId]) => {
    if (options && categoryId && !options.some((option) => option.id === categoryId)) void setCategory(null)
  },
)

const deactivateOpen = computed({
  get: () => actions.pending.value !== null,
  set: (open) => {
    if (!open) actions.cancel()
  },
})
</script>

<template>
  <section aria-labelledby="recipes-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <!-- The text gives way to the buttons, which stay at the right as the Figma (420:2) -->
      <div class="min-w-0 flex-1 basis-96">
        <h1 id="recipes-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Fichas Técnicas</h1>
        <!-- F15 (2026-12-04): the cook sees no costs, so the subtitle does not promise them -->
        <p class="mt-1 text-sm text-text-muted">
          {{
            canViewCosts
              ? 'Custo (CMV), rendimento e modo de preparo de pratos e preparos.'
              : 'Rendimento e modo de preparo de pratos e preparos.'
          }}
        </p>
      </div>
      <!-- "Categorias" (admin, Tech-spec 05) and "Nova ficha técnica" (admin and stockist, Tech-spec 07), Figma 420:2 -->
      <!-- Phone: stacked, full width, so no button runs past the screen edge (audit ISSUE-001 family) -->
      <div data-part="header-actions" class="flex w-full min-w-0 flex-col gap-3 sm:w-auto sm:shrink-0 sm:flex-row sm:flex-wrap">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-if="isAdmin" v-slot="{ navigate }" :to="{ name: RECIPE_CATEGORIES_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="FileText" class="w-full sm:w-auto" @click="navigate">Categorias</BaseButton>
        </RouterLink>
        <!-- Next to "Categorias", admin only (Tech-spec 11 §5) -->
        <RouterLink v-if="isAdmin" v-slot="{ navigate }" :to="{ name: CONSERVATION_MODES_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="Snowflake" class="w-full sm:w-auto" @click="navigate">
            Modos de conservação
          </BaseButton>
        </RouterLink>
        <RouterLink v-if="canEdit && !device" v-slot="{ navigate }" :to="{ name: RECIPE_IMPORT_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" :leading-icon="Upload" class="w-full sm:w-auto" @click="navigate">Importar fichas</BaseButton>
        </RouterLink>
        <RouterLink v-if="canEdit" v-slot="{ navigate }" :to="newRecipeTo" custom>
          <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Nova ficha técnica</BaseButton>
        </RouterLink>
      </div>
    </header>

    <BaseAlert v-if="recipeImportNotice" floating tone="success" live>{{ recipeImportNotice }}</BaseAlert>
    <BaseAlert v-if="actions.notice.value" :floating="actions.noticeTone.value === 'success'" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>

    <RecipeGroupSwitch v-if="!device" v-model="tabGroup" />

    <RecipesSummaryCards
      v-if="!device"
      :type="tab"
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
      :show-values="canViewCosts"
    />

    <!-- The search and the selects inside the card, as the stock overview (manual test 2026-10-26) -->
    <div data-part="recipes-card" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <!-- No visible header: the toolbar opens the card, as the stock table (manual test 2026-10-26) -->
      <h2 id="recipes-table-title" tabindex="-1" class="sr-only">Fichas Técnicas Cadastradas</h2>
      <RecipesFilters
        v-model:search-text="searchText"
        :category-id="filters.categoryId"
        :type="filters.type"
        :status="filters.status"
        :health="filters.health"
        :categories="categoryOptions.data.value ?? []"
        :show-health="showHealth"
        :show-type="device"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:category-id="setCategory"
        @update:type="setType"
        @update:status="setStatus"
        @update:health="setHealth"
      />
      <RecipesTable
        :recipes="rows"
        :show-values="canViewCosts"
        :can-edit="canEdit"
        :can-delete="isAdmin"
        :detail-route-name="detailRouteName"
        :type="filters.type"
        :loading="recipes.isPending.value"
        :busy="recipes.isPlaceholderData.value"
        :error="loadError"
        :phone="phone"
        :actions-disabled="actions.busy.value"
        :has-filters="hasActiveFilters || filters.page > 1"
        @request="actions.request"
        @clear-filters="clear"
        @retry="retry"
      >
        <template v-if="canEdit" #empty-actions>
          <RouterLink v-slot="{ navigate }" :to="newRecipeTo" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Nova ficha técnica</BaseButton>
          </RouterLink>
        </template>
      </RecipesTable>
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="RECIPES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="(total: number) => recipesNoun(filters.type, total)"
        label="Paginação das fichas técnicas"
        @update:page="setPage"
      />
    </div>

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
  </section>
</template>
