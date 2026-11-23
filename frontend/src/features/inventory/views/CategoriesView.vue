<script setup lang="ts">
import { ArrowLeft, Box, Plus } from '@lucide/vue'
import { computed, nextTick, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseDialog, BaseTableFooter } from '@/shared/components'

import CategoriesTable from '../components/CategoriesTable.vue'
import CategoryFilters from '../components/CategoryFilters.vue'
import CategoryFormDialog from '../components/CategoryFormDialog.vue'
import { useCategories } from '../composables/useCategories'
import { useCategoryActions } from '../composables/useCategoryActions'
import { useCategoryFilters } from '../composables/useCategoryFilters'
import { useSuggestedCategories } from '../composables/useSuggestedCategories'
import { CATEGORIES_PAGE_SIZE, CATEGORY_GONE_NOTICE } from '../constants'
import { CATEGORIES_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import type { Category, CategoryAction } from '../types'
import { categoriesNoun } from '../utils'

// "Voltar para Estoque" only when the user came from the inventory module: vue-router keeps
// the page left behind in history.state.back (an F5 keeps it too). The button goes back to
// that exact page, its filters included; opened by its address or from elsewhere, no button
const router = useRouter()
const inventoryPath = router.resolve({ name: INVENTORY_OVERVIEW_ROUTE_NAME }).path
const backToInventory = ((): string | null => {
  const back: unknown = history.state?.back
  if (typeof back !== 'string') return null
  const left = router.resolve(back)
  const inInventory = left.path === inventoryPath || left.path.startsWith(`${inventoryPath}/`)
  return inInventory && left.name !== CATEGORIES_ROUTE_NAME ? back : null
})()

const { filters, searchText, hasActiveFilters, applySearch, setStatus, setPage, clear } = useCategoryFilters()
const categories = useCategories(filters)
const actions = useCategoryActions()
const suggested = useSuggestedCategories()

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
  document.getElementById('categories-title')?.focus()
})

// --- form dialog (new and rename) ----------------------------------------------------------
const formOpen = ref(false)
const editing = shallowRef<Category | null>(null)

function openCreate(): void {
  editing.value = null
  formOpen.value = true
}

function onRequest(action: CategoryAction, category: Category): void {
  if (action.kind === 'rename') {
    editing.value = category
    formOpen.value = true
    return
  }
  actions.request(action, category)
}

function onSaved(category: Category, created: boolean): void {
  actions.announce(`${category.name} foi ${created ? 'criada' : 'renomeada'}.`)
}

function onGone(): void {
  actions.announce(CATEGORY_GONE_NOTICE)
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
</script>

<template>
  <section aria-labelledby="categories-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="max-w-2xl">
        <div v-if="backToInventory" class="pb-3">
          <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
          <RouterLink v-slot="{ navigate }" :to="backToInventory" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Estoque</BaseButton>
          </RouterLink>
        </div>
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <Box class="size-3.5" aria-hidden="true" />
          Módulo de suprimentos
        </p>
        <h1 id="categories-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Categorias de Insumo</h1>
        <p class="mt-1 text-sm text-text-muted">
          Organize os insumos do restaurante. Categorias com insumos vinculados podem ser inativadas, mas não excluídas.
        </p>
      </div>
      <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="openCreate">Nova Categoria</BaseButton>
    </header>

    <!-- Floats over the bottom of the screen: the message does not push the filters and the table (audit ENH-003).
         It clears itself after a few seconds (useCategoryActions) -->
    <div v-if="actions.notice.value" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>
    </div>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="categories-title" tabindex="-1" class="sr-only">Categorias</h2>
      <CategoryFilters
        v-model:search-text="searchText"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <CategoriesTable
        :categories="loadError ? [] : (page?.data ?? [])"
        :loading="categories.isPending.value"
        :busy="categories.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :suggesting="suggested.pending.value"
        @request="onRequest"
        @clear-filters="clear"
        @retry="categories.refetch()"
        @suggest="useSuggested"
        @create="openCreate"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="CATEGORIES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="categoriesNoun"
        @update:page="setPage"
      />
    </div>

    <CategoryFormDialog v-model:open="formOpen" :category="editing" @saved="onSaved" @gone="onGone" />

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
