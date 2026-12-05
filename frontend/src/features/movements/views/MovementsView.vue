<script setup lang="ts">
import { ArrowLeftRight, Plus, TriangleAlert } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import DeclaredLossDialog from '../components/DeclaredLossDialog.vue'
import DeclaredLossesTab from '../components/DeclaredLossesTab.vue'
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
import type { DeclaredLoss, Movement, MovementsQuery, Period, SavedLoss } from '../types'
import { createdNotice, movementsNoun, periodRange, savedLossText, todayText, toLossDraft } from '../utils'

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

// --- "Nova Entrada" (Transactions 06 and 20) ---------------------------------------------------
const auth = useAuthStore()
// The route already keeps the cook out (decision 32); the buttons follow the same rule
const canMove = computed(() => auth.hasRole('admin', 'stockist'))
const newOpen = ref(false)
const notice = ref<{ text: string; tone: 'success' | 'neutral' | 'danger' } | null>(null)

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

// --- tabs: ?aba=perdas (Transactions 20 §2) ----------------------------------------------------
const route = useRoute()
const router = useRouter()
type Tab = 'movimentacoes' | 'perdas'
const tab = computed<Tab>(() => (route.query.aba === 'perdas' ? 'perdas' : 'movimentacoes'))
const tabs: { value: Tab; label: string }[] = [
  { value: 'movimentacoes', label: 'Movimentações' },
  { value: 'perdas', label: 'Perdas declaradas' },
]

// Each tab keeps its own filters in the URL: only `aba` changes (case 07)
function selectTab(next: Tab): void {
  if (next === tab.value) return
  const query = { ...route.query }
  if (next === 'perdas') query.aba = 'perdas'
  else delete query.aba
  notice.value = null
  void router.replace({ query })
}

// --- declare and correct a loss (B07, H03; one dialog, D2) ----------------------------------------
const lossRequest = shallowRef<DeclaredLossRequest | null>(null)
const lossOpen = ref(false)

function declareLoss(): void {
  lossRequest.value = { mode: 'declare' }
  lossOpen.value = true
}

function editLoss(loss: DeclaredLoss): void {
  lossRequest.value = { mode: 'edit', loss: toLossDraft(loss) }
  lossOpen.value = true
}

function onLossSaved(loss: SavedLoss, mode: 'declare' | 'edit'): void {
  const text = savedLossText(loss)
  notice.value = { text: mode === 'edit' ? `Perda corrigida: ${text}.` : `Perda declarada: ${text}.`, tone: 'success' }
}

function onLossNotice(text: string): void {
  notice.value = { text, tone: 'success' }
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
        <p class="mt-1 text-sm text-text-muted">
          Acompanhe as entradas do estoque e o que a contagem, as etiquetas e a produção registraram.
        </p>
      </div>
      <div v-if="canMove" data-part="header-actions" class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <BaseButton variant="secondary" :leading-icon="TriangleAlert" @click="declareLoss">Declarar perda</BaseButton>
        <BaseButton :leading-icon="Plus" @click="newOpen = true">Nova Entrada</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" :tone="notice.tone" live>{{ notice.text }}</BaseAlert>

    <div role="tablist" aria-label="Movimentações e perdas declaradas" data-part="tabs" class="flex gap-1 border-b border-divider">
      <button
        v-for="option in tabs"
        :id="`tab-${option.value}`"
        :key="option.value"
        type="button"
        role="tab"
        :data-tab="option.value"
        :aria-selected="tab === option.value"
        :aria-controls="`panel-${option.value}`"
        :tabindex="tab === option.value ? 0 : -1"
        class="-mb-px border-b-2 px-4 py-2.5 text-sm font-semibold transition-colors focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        :class="tab === option.value ? 'border-primary text-primary' : 'border-transparent text-text-muted hover:text-text'"
        @click="selectTab(option.value)"
        @keydown.right.prevent="selectTab('perdas')"
        @keydown.left.prevent="selectTab('movimentacoes')"
      >
        {{ option.label }}
      </button>
    </div>

    <DeclaredLossesTab
      v-if="tab === 'perdas'"
      id="panel-perdas"
      role="tabpanel"
      aria-labelledby="tab-perdas"
      @edit="editLoss"
      @notice="onLossNotice"
    />
    <div v-else id="panel-movimentacoes" role="tabpanel" aria-labelledby="tab-movimentacoes" class="flex flex-col gap-6">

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
    </div>

    <MovementDetailsDrawer v-model:open="detailsOpen" :movement="selected" @reverse="openReversal" />
    <ReversalDialog v-model:open="reversalOpen" :movement="reversing" @reversed="onReversed" @gone="onGone" />
    <MovementDrawer v-if="canMove" v-model:open="newOpen" @created="onCreated" />
    <DeclaredLossDialog v-model:open="lossOpen" :request="lossRequest" @saved="onLossSaved" />
  </section>
</template>
