<script setup lang="ts">
import { Plus, Upload } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import MovementDetailsDrawer from '../components/MovementDetailsDrawer.vue'
import MovementDrawer from '../components/MovementDrawer.vue'
import MovementsFilters from '../components/MovementsFilters.vue'
import MovementsSummaryCards from '../components/MovementsSummaryCards.vue'
import MovementsTable from '../components/MovementsTable.vue'
import ReversalDialog from '../components/ReversalDialog.vue'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useMovements } from '../composables/useMovements'
import { useMovementsFilters } from '../composables/useMovementsFilters'
import { useMovementPreset } from '../composables/useMovementPreset'
import { useMovementsSummary } from '../composables/useMovementsSummary'
import { MANUAL_MOVEMENT_GONE, MOVEMENTS_PAGE_SIZE, TYPE_FILTERS } from '../constants'
import type { Movement, MovementsQuery, Period } from '../types'
import { createdNotice, movementsNoun, periodRange, todayText } from '../utils'

const {
  filters,
  periodChoice,
  searchText,
  hasActiveFilters,
  applySearch,
  setType,
  setOrigin,
  setCategory,
  setPeriod,
  setCustomRange,
  setPage,
  clear,
} = useMovementsFilters()

// The browser's day (decision 26): list and cards use the same period
const period = computed<Period>(() =>
  periodRange(filters.value.period, new Date(), { from: filters.value.from, to: filters.value.to }),
)
const query = computed<MovementsQuery>(() => {
  const typeFilter = filters.value.type ? TYPE_FILTERS[filters.value.type] : null
  return {
    search: filters.value.search,
    type: typeFilter?.type ?? null,
    itemKind: typeFilter?.itemKind ?? null,
    // "Consumo em produção" is the Saída of an order: its origin wins over the origin filter
    origin: typeFilter?.origin ?? filters.value.origin,
    categoryId: filters.value.categoryId,
    period: period.value,
    page: filters.value.page,
  }
})

const movements = useMovements(query)
const summary = useMovementsSummary(period)
const categoryOptions = useCategoryOptions()

const page = computed(() => movements.data.value)
const loadError = computed(() => (movements.error.value ? toApiError(movements.error.value).message : null))
const range = computed(() => ({ start: filters.value.from, end: filters.value.to }))
const today = todayText(new Date())

// The one list of the page: the entries, the outputs, the losses and the adjustments (Transactions 21)
const subtitle = 'Acompanhe as entradas, as saídas, as perdas e os ajustes do estoque, e o que a contagem, a etiqueta e a produção registraram.'

// The page asked is past the end (old link): go to the last one
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// --- details panel (decision 30) ---------------------------------------------------------------
const selected = ref<Movement | null>(null)
const detailsOpen = ref(false)

function openDetails(movement: Movement): void {
  selected.value = movement
  detailsOpen.value = true
}

// --- "Nova movimentação" (Transactions 06, 20 and 21) ------------------------------------------
const auth = useAuthStore()
// The route already keeps the cook out (decision 32); the buttons follow the same rule
const canMove = computed(() => auth.hasRole('admin', 'stockist'))
const newOpen = ref(false)
const router = useRouter()
// The import page leaves its confirmation in the history state of the redirect
const importNotice = router.options.history.state.movementImportNotice
const notice = ref<{ text: string; tone: 'success' | 'neutral' | 'danger' } | null>(
  typeof importNotice === 'string' ? { text: importNotice, tone: 'success' } : null,
)
// A reload keeps the history state: the notice is cleared once it is read
if (typeof importNotice === 'string') router.options.history.replace(router.currentRoute.value.fullPath, { movementImportNotice: undefined })

// The old shortcuts ?novo=saida and ?novo=ajuste open nothing: the page says why (D4)
const { refused } = useMovementPreset(canMove)
watch(
  refused,
  (isRefused) => {
    if (!isRefused) return
    notice.value = { text: MANUAL_MOVEMENT_GONE, tone: 'danger' }
    refused.value = false
  },
  { immediate: true },
)

function onCreated(movement: Movement, lastCountedAt: string | null): void {
  notice.value = { text: createdNotice(movement, lastCountedAt), tone: 'success' }
}

// --- reversal (Transactions 07) ----------------------------------------------------------------
const reversing = ref<Movement | null>(null)
const reversalOpen = ref(false)

function openReversal(movement: Movement): void {
  reversing.value = movement
  reversalOpen.value = true
}

function onReversed(_reversal: Movement, original: Movement): void {
  notice.value = { text: `Estorno de ${original.code} registrado.`, tone: 'success' }
}

function onGone(text: string): void {
  notice.value = { text, tone: 'neutral' }
}
</script>

<template>
  <section aria-labelledby="movements-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 id="movements-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Movimentações</h1>
        <p class="mt-1 text-sm text-text-muted">{{ subtitle }}</p>
      </div>
      <div v-if="canMove" data-part="header-actions" class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <RouterLink v-slot="{ navigate }" :to="{ name: 'movimentacoes-importar' }" custom>
          <BaseButton variant="secondary" :leading-icon="Upload" @click="navigate">Importar movimentações</BaseButton>
        </RouterLink>
        <BaseButton :leading-icon="Plus" @click="newOpen = true">Nova movimentação</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" :floating="notice.tone === 'success'" :tone="notice.tone" live>{{ notice.text }}</BaseAlert>

    <MovementsSummaryCards
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
    />

    <!-- No explanatory header: the card starts with the filters (Transactions 10 §9.1) -->
    <section
      aria-label="Histórico de movimentações"
      class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field"
    >
      <MovementsFilters
        v-model:search-text="searchText"
        :type="filters.type"
        :origin="filters.origin"
        :category-id="filters.categoryId"
        :period="periodChoice"
        :range="range"
        :max-day="today"
        :categories="categoryOptions.data.value ?? []"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:type="setType"
        @update:origin="setOrigin"
        @update:category-id="setCategory"
        @update:period="setPeriod"
        @update:range="setCustomRange"
      />
      <MovementsTable
        :movements="loadError ? [] : (page?.data ?? [])"
        :loading="movements.isPending.value"
        :busy="movements.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @details="openDetails"
        @reverse="openReversal"
        @clear-filters="clear"
        @retry="movements.refetch()"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="MOVEMENTS_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="movementsNoun"
        @update:page="setPage"
      />
    </section>

    <MovementDetailsDrawer v-model:open="detailsOpen" :movement="selected" @reverse="openReversal" />
    <ReversalDialog v-model:open="reversalOpen" :movement="reversing" @reversed="onReversed" @gone="onGone" />
    <MovementDrawer v-if="canMove" v-model:open="newOpen" @created="onCreated" />
  </section>
</template>
