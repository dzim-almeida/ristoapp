<script setup lang="ts">
import { CalendarDays, Plus, Receipt } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import PostingReminder from '../components/PostingReminder.vue'
import PostingsFilters from '../components/PostingsFilters.vue'
import PostingsSummaryCards from '../components/PostingsSummaryCards.vue'
import PostingsTable from '../components/PostingsTable.vue'
import RhythmDialog from '../components/RhythmDialog.vue'
import SalesGuidanceCards from '../components/SalesGuidanceCards.vue'
import ShortfallsNotice from '../components/ShortfallsNotice.vue'
import { usePostings } from '../composables/usePostings'
import { usePostingsFilters } from '../composables/usePostingsFilters'
import { usePostingsSummary } from '../composables/usePostingsSummary'
import { useSalesSettings, useSavedRhythm } from '../composables/useSalesSettings'
import { useSalesStatus } from '../composables/useSalesStatus'
import { NEW_POSTING_ROUTE_NAME, POSTING_ROUTE_NAME, POSTINGS_PAGE_SIZE, RHYTHM_LABELS } from '../constants'
import type { PostingListEntry, PostingsQuery, Rhythm } from '../types'
import { periodStart } from '../utils'

const router = useRouter()
const { filters, searchText, hasActiveFilters, applySearch, setStatus, setSource, setPeriod, setPage, clear } =
  usePostingsFilters()

// The period becomes its first instant when the filter changes (UTC, Sales 10 §8)
const confirmedFrom = computed(() => periodStart(filters.value.period, new Date()))
const query = computed<PostingsQuery>(() => ({
  search: filters.value.search,
  status: filters.value.status,
  source: filters.value.source,
  confirmedFrom: confirmedFrom.value,
  page: filters.value.page,
}))

const postings = usePostings(query)
const summary = usePostingsSummary(confirmedFrom)
const status = useSalesStatus()
const settings = useSalesSettings()

const page = computed(() => postings.data.value)
const loadError = computed(() => (postings.error.value ? toApiError(postings.error.value).message : null))
const savedRhythm = useSavedRhythm(computed(() => status.isError.value))
const rhythm = computed<Rhythm>(() => status.data.value?.rhythm ?? savedRhythm.data.value?.rhythm ?? 'weekly')

function retry(): void {
  void postings.refetch()
  void summary.refetch()
}

// The page asked is past the end (an old link): the last one
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// The upload (Sales 11) and the posting (Sales 14) arrive later: no button to a missing route (D4)
const canPost = computed(() => router.hasRoute(NEW_POSTING_ROUTE_NAME))
function newPosting(): void {
  if (canPost.value) void router.push({ name: NEW_POSTING_ROUTE_NAME })
}
function openPosting(posting: PostingListEntry): void {
  void router.push({ name: POSTING_ROUTE_NAME, params: { postingId: posting.id } })
}

// --- rhythm ------------------------------------------------------------------------------------
const rhythmOpen = ref(false)
const notice = ref<string | null>(null)

function openRhythm(): void {
  settings.resetError()
  rhythmOpen.value = true
}

async function saveRhythm(next: Rhythm): Promise<void> {
  if (!(await settings.save(next))) return
  rhythmOpen.value = false
  notice.value = 'Ritmo atualizado.'
}
</script>

<template>
  <section aria-labelledby="sales-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <!-- The module line of the other pages (user request 2026-11-20) -->
        <p data-part="module" class="flex items-center gap-1.5 text-xs font-semibold tracking-wider text-primary uppercase">
          <Receipt class="size-3.5" aria-hidden="true" />
          Módulo de vendas
        </p>
        <h1 id="sales-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Vendas</h1>
        <p class="mt-1 text-sm text-text-muted">Lance as vendas do caixa e acompanhe a baixa de estoque dos insumos.</p>
      </div>
      <div data-part="header-actions" class="flex flex-wrap gap-3">
        <BaseButton variant="secondary" :leading-icon="CalendarDays" class="w-full sm:w-auto" @click="openRhythm">
          Ritmo: {{ RHYTHM_LABELS[rhythm] }}
        </BaseButton>
        <BaseButton v-if="canPost" :leading-icon="Plus" class="w-full sm:w-auto" @click="newPosting">Novo Lançamento</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
    <PostingReminder v-if="status.data.value" :status="status.data.value" @post="newPosting" />

    <ShortfallsNotice
      v-if="summary.data.value"
      :items="summary.data.value.open_shortfall_items"
      :postings="summary.data.value.open_shortfall_postings"
    />
    <PostingsSummaryCards :summary="summary.data.value ?? null" :loading="summary.isPending.value" :error="summary.isError.value" />

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 class="sr-only">Lançamentos</h2>
      <PostingsFilters
        v-model:search-text="searchText"
        :status="filters.status"
        :source="filters.source"
        :period="filters.period"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:status="setStatus"
        @update:source="setSource"
        @update:period="setPeriod"
      />
      <PostingsTable
        :postings="loadError ? [] : (page?.data ?? [])"
        :loading="postings.isPending.value"
        :busy="postings.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        :can-post="canPost"
        @open="openPosting"
        @new-posting="newPosting"
        @clear-filters="clear"
        @retry="retry"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="POSTINGS_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="(n: number) => (n === 1 ? 'lançamento' : 'lançamentos')"
        @update:page="setPage"
      />
    </div>

    <SalesGuidanceCards />

    <RhythmDialog v-model:open="rhythmOpen" :rhythm="rhythm" :saving="settings.saving.value" :error="settings.error.value" @save="saveRhythm" />
  </section>
</template>
