<script setup lang="ts">
import { ArrowLeft, NotebookText, Plus } from '@lucide/vue'
import { computed, nextTick, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseDialog, BaseTableFooter } from '@/shared/components'

import ConservationModeFilters from '../components/ConservationModeFilters.vue'
import ConservationModeFormDialog from '../components/ConservationModeFormDialog.vue'
import ConservationModesTable from '../components/ConservationModesTable.vue'
import {
  useConservationModeActions,
  useConservationModeFilters,
  useConservationModeOptions,
  useConservationModes,
  useSuggestedConservationModes,
} from '../composables/useConservationModes'
import { CONSERVATION_MODE_GONE_NOTICE, CONSERVATION_MODES_PAGE_SIZE } from '../constants'
import { CONSERVATION_MODES_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import type { ConservationMode, ConservationModeAction } from '../types'

// "Voltar para Fichas Técnicas" only when the user came from the recipes module (as the
// recipe categories): the button goes back to that exact page, its filters included
const router = useRouter()
const recipesPath = router.resolve({ name: RECIPES_OVERVIEW_ROUTE_NAME }).path
const backToRecipes = ((): string | null => {
  const back: unknown = history.state?.back
  if (typeof back !== 'string') return null
  const left = router.resolve(back)
  const inRecipes = left.path === recipesPath || left.path.startsWith(`${recipesPath}/`)
  return inRecipes && left.name !== CONSERVATION_MODES_ROUTE_NAME ? back : null
})()

const { filters, searchText, hasActiveFilters, applySearch, setStatus, setPage, clear } = useConservationModeFilters()
const modes = useConservationModes(filters)
const options = useConservationModeOptions()
const actions = useConservationModeActions()
const suggested = useSuggestedConservationModes()

const page = computed(() => modes.data.value)
const loadError = computed(() => (modes.error.value ? toApiError(modes.error.value).message : null))
const activeCount = computed(() => options.data.value?.length ?? null)

// The page asked is past the end (e.g. the last mode of the last page was deleted)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) setPage(totalPages)
})

// After a deletion the row is gone: the focus goes to the table title
watch(actions.removals, async () => {
  await nextTick()
  document.getElementById('conservation-modes-title')?.focus()
})

// --- form dialog (new and edit) --------------------------------------------------------------
const formOpen = ref(false)
const editing = shallowRef<ConservationMode | null>(null)

function openCreate(): void {
  editing.value = null
  formOpen.value = true
}

function onRequest(action: ConservationModeAction, mode: ConservationMode): void {
  if (action.kind === 'edit') {
    editing.value = mode
    formOpen.value = true
    return
  }
  actions.request(action, mode)
}

function onSaved(mode: ConservationMode, created: boolean): void {
  actions.announce(`${mode.name} foi ${created ? 'criado' : 'atualizado'}.`)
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
  <section aria-labelledby="conservation-modes-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="max-w-2xl">
        <div v-if="backToRecipes" class="pb-3">
          <RouterLink v-slot="{ navigate }" :to="backToRecipes" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">
              Voltar para Fichas Técnicas
            </BaseButton>
          </RouterLink>
        </div>
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <NotebookText class="size-3.5" aria-hidden="true" />
          Módulo culinário
        </p>
        <h1 id="conservation-modes-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Modos de conservação</h1>
        <p class="mt-1 text-sm text-text-muted">
          Onde cada preparo é guardado. A faixa sai impressa na etiqueta, e o teto limita o prazo das fichas.
        </p>
      </div>
      <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="openCreate">Novo modo</BaseButton>
    </header>

    <BaseAlert v-if="actions.notice.value" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="conservation-modes-title" tabindex="-1" class="sr-only">Modos</h2>
      <ConservationModeFilters
        v-model:search-text="searchText"
        :status="filters.status"
        :active-count="activeCount"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
      />
      <ConservationModesTable
        :modes="loadError ? [] : (page?.data ?? [])"
        :loading="modes.isPending.value"
        :busy="modes.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        :suggesting="suggested.pending.value"
        @request="onRequest"
        @clear-filters="clear"
        @retry="modes.refetch()"
        @suggest="useSuggested"
        @create="openCreate"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="CONSERVATION_MODES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="(n: number) => (n === 1 ? 'modo de conservação' : 'modos de conservação')"
        @update:page="setPage"
      />
      <p class="border-t border-divider px-5 py-3 text-xs text-text-muted">
        Inativar um modo não muda as fichas, ordens e lotes que já o usam. Confirme os tetos com o responsável técnico do
        restaurante.
      </p>
    </div>

    <ConservationModeFormDialog
      v-model:open="formOpen"
      :mode="editing"
      @saved="onSaved"
      @gone="actions.announce(CONSERVATION_MODE_GONE_NOTICE)"
    />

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
