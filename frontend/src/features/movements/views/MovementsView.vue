<script setup lang="ts">
import { ArrowLeftRight, Plus, Upload } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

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
import { useMovementsSummary } from '../composables/useMovementsSummary'
import { MOVEMENTS_PAGE_SIZE, TYPE_FILTERS } from '../constants'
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
const query = computed<MovementsQuery>(() => ({
  search: filters.value.search,
  type: filters.value.type ? TYPE_FILTERS[filters.value.type] : null,
  origin: filters.value.origin,
  categoryId: filters.value.categoryId,
  period: period.value,
  page: filters.value.page,
}))

const movements = useMovements(query)
const summary = useMovementsSummary(period)
const categoryOptions = useCategoryOptions()

const page = computed(() => movements.data.value)
const loadError = computed(() => (movements.error.value ? toApiError(movements.error.value).message : null))
const range = computed(() => ({ start: filters.value.from, end: filters.value.to }))
const today = todayText(new Date())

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

// --- "Nova Movimentação" (Transactions 06) ----------------------------------------------------
const auth = useAuthStore()
// The route already keeps the cook out (decision 32); the button follows the same rule
const canMove = computed(() => auth.hasRole('admin', 'stockist'))
const newOpen = ref(false)

// "Registrar Saída" of the lot page: ?novo=saida&insumo=…&lote=… opens the panel filled (Transactions 14 §5)
const route = useRoute()
const router = useRouter()
const firstOf = (value: unknown) => (Array.isArray(value) ? value[0] : value)
const preset = ref<{ itemId: string; lotId: string | null } | null>(null)
watch(
  () => [route.query.novo, route.query.insumo, route.query.lote],
  () => {
    const itemId = firstOf(route.query.insumo)
    if (firstOf(route.query.novo) !== 'saida' || typeof itemId !== 'string' || !canMove.value) return
    const lotId = firstOf(route.query.lote)
    preset.value = { itemId, lotId: typeof lotId === 'string' ? lotId : null }
    newOpen.value = true
  },
  { immediate: true },
)
// The query leaves the URL when the panel closes
watch(newOpen, (isOpen) => {
  if (isOpen || !preset.value) return
  preset.value = null
  const query = { ...route.query }
  delete query.novo
  delete query.insumo
  delete query.lote
  void router.replace({ query })
})
const importNotice = router.options.history.state.movementImportNotice
const notice = ref<{ text: string; tone: 'success' | 'neutral' } | null>(
  typeof importNotice === 'string' ? { text: importNotice, tone: 'success' } : null,
)

function onCreated(movement: Movement): void {
  notice.value = { text: createdNotice(movement), tone: 'success' }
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
        <p class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <ArrowLeftRight class="size-3.5" aria-hidden="true" />
          Módulo de suprimentos
        </p>
        <h1 id="movements-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Movimentações</h1>
        <p class="mt-1 text-sm text-text-muted">Acompanhe as entradas, saídas, perdas e ajustes do estoque.</p>
      </div>
      <div v-if="canMove" data-part="header-actions" class="flex flex-wrap gap-3">
        <RouterLink v-slot="{ navigate }" :to="{ name: 'movimentacoes-importar' }" custom>
          <BaseButton variant="secondary" :leading-icon="Upload" @click="navigate">Importar movimentações</BaseButton>
        </RouterLink>
        <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="newOpen = true">Nova Movimentação</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" :tone="notice.tone" live>{{ notice.text }}</BaseAlert>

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
    <MovementDrawer v-if="canMove" v-model:open="newOpen" :preset="preset" @created="onCreated" />
  </section>
</template>
