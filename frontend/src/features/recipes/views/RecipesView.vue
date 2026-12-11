<script setup lang="ts">
import { FileText, NotebookText, Plus, Snowflake, Upload } from '@lucide/vue'
import { computed, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BasePagination } from '@/shared/components'

import RecipeDeactivateDialog from '../components/RecipeDeactivateDialog.vue'
import RecipesFilters from '../components/RecipesFilters.vue'
import RecipesSummaryCards from '../components/RecipesSummaryCards.vue'
import RecipesTable from '../components/RecipesTable.vue'
import { useRecipeCategoryOptions } from '../composables/useRecipeCategoryOptions'
import { useRecipes } from '../composables/useRecipes'
import { useRecipesApi } from '../composables/useRecipesApi'
import { useRecipesFilters } from '../composables/useRecipesFilters'
import { useRecipesSummary } from '../composables/useRecipesSummary'
import { useRecipeStatusActions } from '../composables/useRecipeStatusActions'
import { RECIPES_PAGE_SIZE } from '../constants'
import { CONSERVATION_MODES_ROUTE_NAME, RECIPE_CATEGORIES_ROUTE_NAME, RECIPE_IMPORT_ROUTE_NAME, RECIPE_NEW_ROUTE_NAME } from '../route'

// The API also answers null values and 403: the role here is a convenience (decision 31). On the
// shared device the reader is the cook profile, read only (Tech-spec 16)
const recipeImportNotice = typeof history.state?.recipeImportNotice === 'string' ? history.state.recipeImportNotice : ''
if (recipeImportNotice) history.replaceState({ ...history.state, recipeImportNotice: undefined }, '')

const { device, canEdit, isAdmin, canViewCosts, detailRouteName } = useRecipesApi()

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
// The cook never sends the health: the API refuses it (D3), even from an old link
const listFilters = computed(() => (canViewCosts.value ? filters.value : { ...filters.value, health: null }))
const recipes = useRecipes(listFilters)
const summary = useRecipesSummary(!device)
const categoryOptions = useRecipeCategoryOptions()
const actions = useRecipeStatusActions()

const page = computed(() => recipes.data.value)
const rows = computed(() => (recipes.isError.value ? [] : (page.value?.data ?? [])))

function retry(): void {
  void recipes.refetch()
  if (!device) void summary.refetch()
}

// The page asked is past the end (e.g. the last recipe of the last page was deactivated)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// A category of the URL that is no longer an option: the filter goes away instead of an
// empty list without explanation (as Inventory 05 D5)
watch(
  [() => categoryOptions.data.value, () => filters.value.categoryId],
  ([options, categoryId]) => {
    if (options && categoryId && !options.some((option) => option.id === categoryId)) void setCategory(null)
  },
)

/** "EXIBINDO 1–5 DE 38 RECEITAS": the list has active and inactive ones (decision 26). */
const range = computed(() => {
  const current = page.value
  if (!current || current.meta.total_items === 0) return null
  const from = (filters.value.page - 1) * RECIPES_PAGE_SIZE + 1
  const to = from + current.data.length - 1
  return `Exibindo ${from}–${to} de ${current.meta.total_items} receitas`
})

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
        <!-- Figma 398:1551 -->
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <NotebookText class="size-3.5" aria-hidden="true" />
          Módulo culinário
        </p>
        <h1 id="recipes-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Visão Geral de Fichas Técnicas</h1>
        <!-- F15 (2026-12-04): the cook sees no costs, so the subtitle does not promise them -->
        <p class="mt-1 text-sm text-text-muted">
          {{
            canViewCosts
              ? 'Padronização de receitas, controle de custos (CMV), rendimento e engenharia de cardápio da cozinha.'
              : 'Padronização de receitas e rendimento da cozinha.'
          }}
        </p>
      </div>
      <!-- "Categorias" (admin, Tech-spec 05) and "Ficha técnica" (admin and stockist, Tech-spec 07), Figma 420:2 -->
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
          <BaseButton variant="secondary" :leading-icon="Upload" @click="navigate">Importar fichas</BaseButton>
        </RouterLink>
        <RouterLink v-if="canEdit" v-slot="{ navigate }" :to="{ name: RECIPE_NEW_ROUTE_NAME }" custom>
          <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="navigate">Ficha técnica</BaseButton>
        </RouterLink>
      </div>
    </header>

    <BaseAlert v-if="recipeImportNotice" tone="success" live>{{ recipeImportNotice }}</BaseAlert>
    <BaseAlert v-if="actions.notice.value" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>

    <RecipesSummaryCards
      v-if="!device"
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
      :show-values="canViewCosts"
    />

    <BaseAlert v-if="recipes.isError.value" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar as fichas técnicas.</span>
        <BaseButton variant="secondary" size="sm" @click="retry">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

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
        :show-health="canViewCosts"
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
        :detail-route-name="detailRouteName"
        :loading="recipes.isPending.value"
        :busy="recipes.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :has-filters="hasActiveFilters || filters.page > 1"
        @request="actions.request"
        @clear-filters="clear"
      >
        <template v-if="canEdit" #empty-actions>
          <RouterLink v-slot="{ navigate }" :to="{ name: RECIPE_NEW_ROUTE_NAME }" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Ficha técnica</BaseButton>
          </RouterLink>
        </template>
      </RecipesTable>
      <footer
        v-if="range"
        class="flex flex-col gap-3 border-t border-divider px-6 py-3 md:flex-row md:items-center md:justify-between"
      >
        <p data-part="range" class="text-xs text-text-muted uppercase">{{ range }}</p>
        <BasePagination
          :page="filters.page"
          :page-size="RECIPES_PAGE_SIZE"
          :total="page!.meta.total_items"
          label="Paginação das fichas técnicas"
          class="md:flex-1 md:justify-end"
          @update:page="setPage"
        />
      </footer>
    </div>

    <RecipeDeactivateDialog
      v-model:open="deactivateOpen"
      :pending="actions.pending.value"
      :loading="actions.busy.value"
      :error="actions.dialogError.value"
      @confirm="actions.confirm"
    />
  </section>
</template>
