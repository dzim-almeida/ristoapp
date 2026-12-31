<script setup lang="ts">
import { CalendarDays, CalendarOff, Info, Plus } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import ClosedDaysDialog from '../components/ClosedDaysDialog.vue'
import PostingReminder from '../components/PostingReminder.vue'
import PostingsFilters from '../components/PostingsFilters.vue'
import PostingsSummaryCards from '../components/PostingsSummaryCards.vue'
import PostingsTable from '../components/PostingsTable.vue'
import RhythmDialog from '../components/RhythmDialog.vue'
import SalesGuidanceCards from '../components/SalesGuidanceCards.vue'
import ReversePostingDialog, { type CancelTarget } from '../components/ReversePostingDialog.vue'
import { usePostings } from '../composables/usePostings'
import { usePostingsFilters } from '../composables/usePostingsFilters'
import { usePostingsSummary } from '../composables/usePostingsSummary'
import { useSalesSettings, useSavedRhythm } from '../composables/useSalesSettings'
import { useSalesStatus } from '../composables/useSalesStatus'
import {
  NEW_POSTING_ROUTE_NAME,
  NOTICE_QUERY,
  OPEN_CLOSED_DAYS,
  OPEN_QUERY,
  POSTING_ROUTE_NAME,
  POSTINGS_PAGE_SIZE,
  RHYTHM_LABELS,
  SHORTFALLS_GONE,
  SHORTFALLS_NOTICE,
} from '../constants'
import type { PostingDetail, PostingListEntry, PostingsQuery, Rhythm } from '../types'
import { periodStart } from '../utils'

const router = useRouter()
const route = useRoute()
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

// --- notices -----------------------------------------------------------------------------------
type Notice = { text: string; tone: 'success' | 'info'; part: string }
const notice = ref<Notice | null>(null)

const closedDaysOpen = ref(false)

// An old shortfalls link (Sales 21 D3): say why, once. A link to the days without sales (Sales 29 §5)
// opens their dialog. Both leave the URL clean
onMounted(() => {
  const gone = route.query[NOTICE_QUERY] === SHORTFALLS_NOTICE
  const days = route.query[OPEN_QUERY] === OPEN_CLOSED_DAYS
  if (!gone && !days) return
  if (gone) notice.value = { text: SHORTFALLS_GONE, tone: 'info', part: 'shortfalls-gone' }
  closedDaysOpen.value = days
  const { [NOTICE_QUERY]: _notice, [OPEN_QUERY]: _open, ...rest } = route.query
  void router.replace({ query: rest })
})

// --- cancellation (Sales 21 D2) ------------------------------------------------------------------
const cancelling = ref<CancelTarget | null>(null)
const cancelOpen = ref(false)

function askCancel(posting: PostingListEntry): void {
  cancelling.value = posting
  cancelOpen.value = true
}

function cancelled(posting: PostingDetail): void {
  notice.value = { text: `Lançamento ${posting.code} cancelado. O estoque não mudou.`, tone: 'info', part: 'notice' }
}

function cancelGone(text: string): void {
  notice.value = { text, tone: 'info', part: 'notice' }
}

// --- rhythm ------------------------------------------------------------------------------------
const rhythmOpen = ref(false)

function openRhythm(): void {
  settings.resetError()
  rhythmOpen.value = true
}

async function saveRhythm(next: Rhythm): Promise<void> {
  if (!(await settings.save(next))) return
  rhythmOpen.value = false
  notice.value = { text: 'Ritmo atualizado.', tone: 'success', part: 'notice' }
}
</script>

<template>
  <section aria-labelledby="sales-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 id="sales-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Vendas</h1>
        <p class="mt-1 max-w-2xl text-sm text-text-muted">
          Lance as vendas do caixa. Elas não baixam o estoque: a contagem compara o consumo real com o esperado por elas.
        </p>
      </div>
      <div data-part="header-actions" class="flex flex-wrap gap-3">
        <BaseButton variant="secondary" :leading-icon="CalendarDays" class="w-full sm:w-auto" @click="openRhythm">
          Ritmo: {{ RHYTHM_LABELS[rhythm] }}
        </BaseButton>
        <BaseButton variant="secondary" :leading-icon="CalendarOff" class="w-full sm:w-auto" @click="closedDaysOpen = true">
          Dias sem vendas
        </BaseButton>
        <BaseButton v-if="canPost" :leading-icon="Plus" class="w-full sm:w-auto" @click="newPosting">Novo Lançamento</BaseButton>
      </div>
    </header>

    <BaseAlert
      v-if="notice"
      :tone="notice.tone === 'info' ? 'neutral' : 'success'"
      :icon="notice.tone === 'info' ? Info : undefined"
      live
      :data-part="notice.part"
    >
      {{ notice.text }}
    </BaseAlert>
    <PostingReminder v-if="status.data.value" :status="status.data.value" @post="newPosting" />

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
        @cancel="askCancel"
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

    <ReversePostingDialog v-if="cancelling" v-model:open="cancelOpen" :posting="cancelling" @reversed="cancelled" @gone="cancelGone" />
    <ClosedDaysDialog v-model:open="closedDaysOpen" />
    <RhythmDialog v-model:open="rhythmOpen" :rhythm="rhythm" :saving="settings.saving.value" :error="settings.error.value" @save="saveRhythm" />
  </section>
</template>
