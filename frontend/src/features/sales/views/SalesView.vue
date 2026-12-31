<script setup lang="ts">
import { CalendarDays, CalendarOff, Info, Plus } from '@lucide/vue'
import { computed, onMounted, ref, useTemplateRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseTableFooter, type DateRange } from '@/shared/components'

import ClosedDaysDialog from '../components/ClosedDaysDialog.vue'
import MissingDays from '../components/MissingDays.vue'
import PostingReminder from '../components/PostingReminder.vue'
import PostingsFilters from '../components/PostingsFilters.vue'
import PostingsSummaryCards from '../components/PostingsSummaryCards.vue'
import PostingsTable from '../components/PostingsTable.vue'
import RhythmDialog from '../components/RhythmDialog.vue'
import SalesGuidanceCards from '../components/SalesGuidanceCards.vue'
import ReversePostingDialog, { type CancelTarget } from '../components/ReversePostingDialog.vue'
import { useMissingDays } from '../composables/useMissingDays'
import { usePostings } from '../composables/usePostings'
import { usePostingsFilters } from '../composables/usePostingsFilters'
import { usePostingsSummary } from '../composables/usePostingsSummary'
import { useSalesSettings, useSavedRhythm } from '../composables/useSalesSettings'
import { useSalesStatus } from '../composables/useSalesStatus'
import {
  FROM_QUERY,
  NEW_POSTING_ROUTE_NAME,
  NOTICE_QUERY,
  OPEN_CLOSED_DAYS,
  OPEN_QUERY,
  POSTING_ROUTE_NAME,
  POSTINGS_PAGE_SIZE,
  FREQUENCY_WORDS,
  RHYTHM_LABELS,
  SHORTFALLS_GONE,
  SHORTFALLS_NOTICE,
  TO_QUERY,
} from '../constants'
import type { MissingRange, PostingDetail, PostingListEntry, PostingsQuery, Rhythm } from '../types'
import { dayMonth, focusWhenFree, isCalendarDay, operationalToday, rangeTitle, salesRange } from '../utils'

const router = useRouter()
const route = useRoute()
const { filters, searchText, hasActiveFilters, applySearch, setStatus, setSource, setPeriod, setPage, clear } =
  usePostingsFilters()

// The sales days of the filter, counted from the operational day (Sales 41 §7)
const range = computed(() => salesRange(filters.value.period, operationalToday(new Date())))
const query = computed<PostingsQuery>(() => ({
  search: filters.value.search,
  status: filters.value.status,
  source: filters.value.source,
  salesFrom: range.value.from,
  salesTo: range.value.to,
  page: filters.value.page,
}))

const postings = usePostings(query)
const summary = usePostingsSummary(range)
const cardsTitle = computed(() => rangeTitle(filters.value.period, range.value))
const missing = useMissingDays()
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

// Behind and with days missing at the same time: one warning, not two (UX review 2026-12-31)
const missingRanges = computed(() => (missing.isError.value ? [] : (missing.data.value?.ranges ?? [])))
const late = computed(() => {
  const current = status.data.value
  if (!current?.overdue || current.posted_until === null) return null
  return { until: current.posted_until, days: current.days_behind ?? 0, frequency: FREQUENCY_WORDS[current.rhythm] }
})

// The upload (Sales 11) and the posting (Sales 14) arrive later: no button to a missing route (D4)
const canPost = computed(() => router.hasRoute(NEW_POSTING_ROUTE_NAME))
function newPosting(): void {
  if (canPost.value) void router.push({ name: NEW_POSTING_ROUTE_NAME })
}
function postRange({ start, end }: MissingRange): void {
  if (canPost.value) void router.push({ name: NEW_POSTING_ROUTE_NAME, query: { [FROM_QUERY]: start, [TO_QUERY]: end } })
}
function openPosting(posting: PostingListEntry): void {
  void router.push({ name: POSTING_ROUTE_NAME, params: { postingId: posting.id } })
}

// --- notices -----------------------------------------------------------------------------------
type Notice = { text: string; tone: 'success' | 'info'; part: string }
const notice = ref<Notice | null>(null)

const closedDaysOpen = ref(false)
/** The range the dialog of the days without sales opens with (the missing days, or `?de=&ate=`). */
const daysToMark = ref<DateRange | null>(null)

/** A range of the URL, only when both days are valid and in order. */
function queryRange(): DateRange | null {
  const [start, end] = [route.query[FROM_QUERY], route.query[TO_QUERY]]
  return isCalendarDay(start) && isCalendarDay(end) && start <= end ? { start, end } : null
}

function openClosedDays(): void {
  daysToMark.value = null
  closedDaysOpen.value = true
}

// --- marking from the missing days: the focus comes back to the line, or to the titles ----------
const title = useTemplateRef<HTMLElement>('pageTitle')
const missingDays = useTemplateRef<InstanceType<typeof MissingDays>>('missingDaysBlock')
let markedFrom: string | null = null

function askMark(missingRange: MissingRange): void {
  daysToMark.value = { start: missingRange.start, end: missingRange.end }
  markedFrom = missingRange.start
  closedDaysOpen.value = true
}

watch(closedDaysOpen, (open) => {
  if (open || markedFrom === null) return
  missingDays.value?.restoreFocus(markedFrom, title.value)
  markedFrom = null
})
/** Marked from a line of the missing days: that was all there was to do, so the dialog closes. */
function onMarked({ start, end }: { start: string; end: string }): void {
  if (markedFrom === null) return
  markedFrom = null
  closedDaysOpen.value = false
  notice.value = {
    text: start === end ? `${dayMonth(start)} marcado como dia sem vendas.` : `${dayMonth(start)} a ${dayMonth(end)} marcados como dias sem vendas.`,
    tone: 'success',
    part: 'notice',
  }
  // The line goes away, and the whole block with the last one
  if (missingRanges.value.length > 1) missingDays.value?.restoreFocus(null, title.value)
  else focusWhenFree(() => title.value)
}

// An old shortfalls link (Sales 21 D3): say why, once. A link to the days without sales (Sales 29 §5)
// opens their dialog, with the range of `?de=&ate=` when given. Both leave the URL clean
onMounted(() => {
  const gone = route.query[NOTICE_QUERY] === SHORTFALLS_NOTICE
  const days = route.query[OPEN_QUERY] === OPEN_CLOSED_DAYS
  if (!gone && !days) return
  if (gone) notice.value = { text: SHORTFALLS_GONE, tone: 'info', part: 'shortfalls-gone' }
  if (days) {
    daysToMark.value = queryRange()
    closedDaysOpen.value = true
  }
  const { [NOTICE_QUERY]: _notice, [OPEN_QUERY]: _open, [FROM_QUERY]: _from, [TO_QUERY]: _to, ...rest } = route.query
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
  // On a phone the button used leaves with the posting cancelled
  focusWhenFree(() => title.value)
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
  notice.value = { text: 'Frequência atualizada.', tone: 'success', part: 'notice' }
}
</script>

<template>
  <section aria-labelledby="sales-title" class="flex flex-col gap-6">
    <header class="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
      <div>
        <h1 id="sales-title" ref="pageTitle" tabindex="-1" class="mt-1 text-2xl font-bold tracking-tight text-text focus-visible:outline-none">
          Vendas
        </h1>
        <p class="mt-1 max-w-2xl text-sm text-text-muted">
          Lance as vendas do caixa para acompanhar o faturamento e o consumo esperado pelas fichas. O estoque não muda.
        </p>
      </div>
      <div data-part="header-actions" class="flex flex-wrap gap-3 xl:shrink-0 xl:flex-nowrap">
        <BaseButton variant="secondary" :leading-icon="CalendarDays" class="w-full sm:w-auto" @click="openRhythm">
          Frequência: {{ RHYTHM_LABELS[rhythm] }}
        </BaseButton>
        <BaseButton variant="secondary" :leading-icon="CalendarOff" class="w-full sm:w-auto" @click="openClosedDays">
          Dias sem vendas
        </BaseButton>
        <BaseButton v-if="canPost" :leading-icon="Plus" class="w-full sm:w-auto" @click="newPosting">Lançar vendas</BaseButton>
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
    <!-- Without any posting the empty list already says so, with the same button -->
    <PostingReminder v-if="status.data.value?.posted_until && missingRanges.length === 0" :status="status.data.value" @post="newPosting" />

    <MissingDays
      v-if="missing.data.value && !missing.isError.value"
      ref="missingDaysBlock"
      :missing="missing.data.value"
      :late="late"
      :can-post="canPost"
      @post="postRange"
      @mark="askMark"
      @post-late="newPosting"
    />

    <PostingsSummaryCards
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
      :title="cardsTitle"
      :filtered="filters.period !== null"
    />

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
    <ClosedDaysDialog v-model:open="closedDaysOpen" :initial-range="daysToMark" @marked="onMarked" />
    <RhythmDialog v-model:open="rhythmOpen" :rhythm="rhythm" :saving="settings.saving.value" :error="settings.error.value" @save="saveRhythm" />
  </section>
</template>
