<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseTableFooter } from '@/shared/components'

import { useDeclaredLosses, useLossesSummary } from '../composables/useDeclaredLosses'
import { useDeclaredLossesFilters } from '../composables/useDeclaredLossesFilters'
import { LOSS_BANNER, LOSSES_PAGE_SIZE } from '../constants'
import { lossPeriodRange } from '../schemas/losses-filters.schema'
import type { DeclaredLoss, LossesQuery } from '../types'
import { lossesNoun } from '../utils'
import CancelLossDialog from './CancelLossDialog.vue'
import DeclaredLossDrawer from './DeclaredLossDrawer.vue'
import DeclaredLossesFilters from './DeclaredLossesFilters.vue'
import DeclaredLossesSummaryCards from './DeclaredLossesSummaryCards.vue'
import DeclaredLossesTable from './DeclaredLossesTable.vue'

/**
 * The "Perdas declaradas" tab (H01, H02, H05, H06). The correction dialog is the page's: the same
 * one declares (Transactions 20 D2), so the tab only asks for it.
 */
const emit = defineEmits<{ edit: [loss: DeclaredLoss]; notice: [text: string] }>()

const auth = useAuthStore()
const admin = computed(() => auth.hasRole('admin'))

const { filters, searchText, hasActiveFilters, applySearch, setActor, setCause, setPeriod, setPage, clear } =
  useDeclaredLossesFilters()

const query = computed<LossesQuery>(() => ({
  search: filters.value.search,
  actorId: filters.value.actorId,
  cause: filters.value.cause,
  ...lossPeriodRange(filters.value, new Date()),
  page: filters.value.page,
}))

const losses = useDeclaredLosses(query, admin)
const summary = useLossesSummary(admin)

const page = computed(() => losses.data.value)
const loadError = computed(() => (losses.error.value ? toApiError(losses.error.value).message : null))

watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// --- details (H05) and cancel (H04) -------------------------------------------------------------
const selected = ref<DeclaredLoss | null>(null)
const detailsOpen = ref(false)
const cancelling = ref<DeclaredLoss | null>(null)
const cancelOpen = ref(false)

function openDetails(loss: DeclaredLoss): void {
  selected.value = loss
  detailsOpen.value = true
}

function openCancel(loss: DeclaredLoss): void {
  cancelling.value = loss
  cancelOpen.value = true
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <p
      data-part="losses-banner"
      class="flex items-start gap-2.5 rounded-xl border border-info-border bg-info-soft p-4 text-sm text-info"
    >
      <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      {{ LOSS_BANNER }}
    </p>

    <DeclaredLossesSummaryCards
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
      :admin="admin"
    />

    <section aria-label="Perdas declaradas" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <DeclaredLossesFilters
        v-model:search-text="searchText"
        :actor-id="filters.actorId"
        :cause="filters.cause"
        :period="filters.period"
        :from="filters.from"
        :to="filters.to"
        :actors="summary.data.value?.actors ?? []"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:actor-id="setActor"
        @update:cause="setCause"
        @update:period="setPeriod"
      />
      <DeclaredLossesTable
        :losses="loadError ? [] : (page?.data ?? [])"
        :loading="losses.isPending.value"
        :busy="losses.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @details="openDetails"
        @edit="emit('edit', $event)"
        @cancel="openCancel"
        @clear-filters="clear"
        @retry="losses.refetch()"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="LOSSES_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="lossesNoun"
        @update:page="setPage"
      />
    </section>

    <DeclaredLossDrawer v-model:open="detailsOpen" :loss="selected" @edit="emit('edit', $event)" />
    <CancelLossDialog v-model:open="cancelOpen" :loss="cancelling" @cancelled="emit('notice', 'Perda cancelada.')" />
  </div>
</template>
