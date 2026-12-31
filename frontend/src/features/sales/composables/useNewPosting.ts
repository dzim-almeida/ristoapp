import { useEventListener } from '@vueuse/core'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'

import {
  CONFIRM_NO_ANSWER,
  FROM_QUERY,
  MODE_QUERY,
  OVERLAP_CHANGED_AGAIN,
  PRODUCT_LINK_CHANGED,
  SALES_ROUTE_NAME,
  TO_QUERY,
} from '../constants'
import { manualQuantitySchema, manualRevenueSchema } from '../schemas/manual.schema'
import { periodError } from '../schemas/period.schema'
import { usePostingDraftStore } from '../store'
import type { LaunchResult, PairingProduct, PostingMode, PostingRequest } from '../types'
import {
  buildPostingRequest,
  computeCounts,
  computeCoverage,
  isCalendarDay,
  operationalToday,
  postingBarStatus,
  resaleItemIds,
  toConsumptionRows,
} from '../utils'
import { useConfirmPosting } from './useConfirmPosting'
import { useImportFile } from './useImportFile'
import { usePairing } from './usePairing'
import { usePeriodCheck } from './usePeriodCheck'
import { usePeriodSuggestion } from './usePeriodSuggestion'
import { usePostingPreview } from './usePostingPreview'

const PERIOD_CODES = new Set(['PERIOD_INVALID', 'PERIOD_TOO_LONG'])

/** The destinations of the products: a change of any asks for a new review. */
const linksOf = (products: PairingProduct[]) =>
  products.map((product) => [product.key, product.link?.target_kind, product.link?.recipe?.id, product.link?.item?.id])

/**
 * The one-page posting (Sales 37 §7): the mode, the period, the automatic review, what the bar says,
 * "Lançar vendas" and its result (Sales 38). The draft lives in the store, so leaving the page and
 * coming back keeps it; the result does not survive leaving.
 */
export function useNewPosting() {
  const route = useRoute()
  const router = useRouter()
  const draft = usePostingDraftStore()
  const importing = useImportFile()
  const pairing = usePairing()
  const review = usePostingPreview()
  const confirmation = useConfirmPosting()

  // --- mode (`?modo=`): switching erases nothing (decision 248) ---------------------------------------
  const mode = computed<PostingMode>(() => (route.query[MODE_QUERY] === 'manual' ? 'manual' : 'arquivo'))
  const manual = computed(() => mode.value === 'manual')
  watch(manual, (isManual) => draft.setSource(isManual ? 'manual' : 'file'), { immediate: true })
  const setMode = (next: string) => void router.replace({ query: { ...route.query, [MODE_QUERY]: next } })

  // --- period: the operational day (decision 250) ----------------------------------------------------
  const today = ref(operationalToday(new Date()))
  const period = computed(() => draft.period)
  const check = usePeriodCheck(period, today)
  const periodSuggestion = usePeriodSuggestion(today)

  /** What was posted: while set, the page shows it instead of the upload and the review. */
  const result = shallowRef<LaunchResult | null>(null)

  /** The suggestion fills an empty period once; `?de=&ate=` wins over it. */
  let filled = false
  const asked = { [FROM_QUERY]: route.query[FROM_QUERY], [TO_QUERY]: route.query[TO_QUERY] }
  if (asked[FROM_QUERY] !== undefined || asked[TO_QUERY] !== undefined) {
    const [start, end] = [asked[FROM_QUERY], asked[TO_QUERY]]
    if (isCalendarDay(start) && isCalendarDay(end) && !periodError({ start, end }, today.value)) {
      draft.setPeriod({ start, end })
      filled = true
    }
    const { [FROM_QUERY]: _from, [TO_QUERY]: _to, ...rest } = route.query
    void router.replace({ query: rest })
  }
  watch(
    [periodSuggestion.suggestion, periodSuggestion.fetching, result],
    ([suggested, fetching, posted]) => {
      // After a posting the marks are read again: the old suggestion would be of days just posted
      if (filled || posted || fetching || !suggested) return
      if (draft.period === null) draft.setPeriod(suggested)
      filled = true
    },
    { immediate: true },
  )

  // --- the report and its products --------------------------------------------------------------------
  const question = computed(() => (manual.value ? null : (draft.imported?.value_question ?? null)))
  // The links are saved on the server: each rows read (and each return) resolves them again
  watch(
    () => draft.imported,
    (imported) => {
      if (imported && !imported.value_question) void pairing.load()
    },
    { immediate: true },
  )
  const products = computed(() => (manual.value ? [] : (draft.pairing ?? [])))
  const counts = computed(() => computeCounts(products.value))
  const coverage = computed(() => computeCoverage(products.value))
  const pending = computed(() => counts.value.pending + counts.value.suggested)
  const allIgnored = computed(() => products.value.length > 0 && counts.value.ignored === products.value.length)
  const unreadKeys = computed(() => (draft.imported?.rows ?? []).filter((row) => row.unread_value !== null).map((row) => row.key))

  // --- the manual lines --------------------------------------------------------------------------------
  const missingQuantities = computed(
    () => draft.manualLines.filter((line) => !manualQuantitySchema.safeParse(line.quantity).success).length,
  )
  const revenueValid = computed(() => manualRevenueSchema.safeParse(draft.manualRevenue).success)

  // --- the automatic review ----------------------------------------------------------------------------
  const hasContent = computed(() => (manual.value ? draft.manualLines.length > 0 : draft.imported !== null))
  const body = computed<PostingRequest | null>(() => {
    if (!check.valid.value) return null
    if (manual.value) {
      if (!draft.manualLines.length || missingQuantities.value > 0 || !revenueValid.value) return null
    } else if (!draft.imported || question.value || draft.pairing === null) return null
    return buildPostingRequest({
      source: manual.value ? 'manual' : 'file',
      period: draft.period,
      imported: draft.imported,
      manualLines: draft.manualLines,
      manualRevenue: draft.manualRevenue,
    })
  })
  const partial = computed(() => !manual.value && pending.value > 0)
  const signature = computed(() =>
    body.value ? JSON.stringify([body.value, partial.value, manual.value ? null : linksOf(products.value)]) : null,
  )
  const recalculate = () =>
    review.schedule(body.value && signature.value ? { body: body.value, partial: partial.value, signature: signature.value } : null)
  watch(signature, recalculate, { immediate: true })
  // "Nothing to post" is of what was sent: a change of the admin asks again
  watch(signature, () => {
    if (confirmation.error.value?.code === 'NOTHING_TO_POST') confirmation.clearError()
  })
  onScopeDispose(review.dispose)

  const preview = computed(() => review.preview.value)
  const calculating = computed(() => review.loading.value)
  /** The numbers on the screen are of what is on the screen. */
  const upToDate = computed(() => !calculating.value && preview.value !== null && review.answered.value?.signature === signature.value)
  const consumption = computed(() =>
    preview.value
      ? toConsumptionRows(
          preview.value.items,
          resaleItemIds({ pairing: manual.value ? null : draft.pairing, manualLines: manual.value ? draft.manualLines : [] }),
        )
      : [],
  )

  // --- the boxes the admin marks ----------------------------------------------------------------------
  const sameSales = ref(false)
  const valueConfirmed = ref(false)
  let overlapsSeen = ''
  let missingSeen = ''
  // Unmarked when what they speak of changes, not at each calculation (§7.2)
  watch(preview, (next) => {
    if (!next) return
    const overlaps = JSON.stringify(next.overlaps.map((overlap) => overlap.posting_id))
    const missing = JSON.stringify([next.missing_value.count, next.missing_value.products])
    if (overlaps !== overlapsSeen) sameSales.value = false
    if (missing !== missingSeen) valueConfirmed.value = false
    overlapsSeen = overlaps
    missingSeen = missing
  })
  watch(
    () => draft.imported,
    () => {
      sameSales.value = false
      valueConfirmed.value = false
      confirmation.clearError()
    },
  )

  // --- the revenue and the bar ------------------------------------------------------------------------
  const revenue = computed(() => {
    if (manual.value) return draft.manualRevenue?.trim() && revenueValid.value ? draft.manualRevenue : null
    return draft.imported?.total_revenue ?? null
  })
  const serverPeriodError = computed(() => {
    const error = review.error.value
    return error && PERIOD_CODES.has(error.code) ? error.message : null
  })
  const periodProblem = computed(() => check.error.value ?? serverPeriodError.value)
  const bar = computed(() => {
    // The server says there is nothing to post: the same words as with every product ignored
    const nothing = confirmation.error.value?.code === 'NOTHING_TO_POST' || review.error.value?.code === 'NOTHING_TO_POST'
    return postingBarStatus({
      manual: manual.value,
      hasContent: hasContent.value,
      choosingColumns: !manual.value && draft.refused !== null,
      question: question.value?.column ?? null,
      period: check.valid.value && !serverPeriodError.value ? draft.period : null,
      allIgnored: allIgnored.value || nothing,
      missingQuantities: missingQuantities.value,
      pending: pending.value,
      ignored: counts.value.ignored,
      revenue: revenue.value,
      lines: draft.manualLines.length,
      sending: confirmation.sending.value,
    })
  })

  const alreadyPosted = computed(
    () => confirmation.error.value?.code === 'FILE_ALREADY_POSTED' || review.error.value?.code === 'FILE_ALREADY_POSTED',
  )
  const canLaunch = computed(() => bar.value.ready && upToDate.value && revenueValid.value && !alreadyPosted.value && !importing.reading.value)

  // --- "Lançar vendas" --------------------------------------------------------------------------------
  async function launch(): Promise<void> {
    const request = review.answered.value
    const current = preview.value
    if (!canLaunch.value || !request || !current) return
    // Exactly the postings listed, and only when declared (decision 217)
    const declared = sameSales.value ? current.overlaps.map((overlap) => overlap.posting_id) : []
    const confirmed = valueConfirmed.value && current.missing_value.count > 0
    // Read before sending: the success clears the draft, and the `201` does not say what is left to solve
    const left = {
      missingValue: confirmed ? 0 : current.missing_value.count,
      overlaps: declared.length ? [] : current.overlaps,
      hiddenOverlaps: Math.max(current.overlaps_total - current.overlaps.length, 0),
      costless: current.items.filter((item) => item.unit_cost === null).map((item) => ({ id: item.item_id, name: item.name })),
      skipped: manual.value ? [] : (draft.imported?.skipped ?? []),
    }
    const posting = await confirmation.confirm({
      ...request.body,
      ...(declared.length ? { overlap_confirmations: declared } : {}),
      ...(confirmed ? { value_confirmed: true as const } : {}),
    })
    if (posting) {
      result.value = { posting, ...left }
      return
    }
    const code = confirmation.error.value?.code
    if (code === 'PRODUCT_NOT_LINKED' || code === 'NOTHING_TO_POST') await pairing.load()
    if (code === 'OVERLAP_INVALID' || code === 'POSTING_NOT_FOUND') {
      sameSales.value = false
      recalculate()
    }
  }

  /** What the alert above the bar says about a refused posting; null when the bar already says it. */
  const launchError = computed(() => {
    const error = confirmation.error.value ?? (review.error.value?.code === 'FILE_ALREADY_POSTED' ? review.error.value : null)
    if (!error || error.code === 'NOTHING_TO_POST') return null
    if (error.status === 0) return { message: CONFIRM_NO_ANSWER, history: true, postingId: undefined }
    if (error.code === 'PRODUCT_NOT_LINKED') return { message: PRODUCT_LINK_CHANGED, history: false, postingId: undefined }
    if (error.code === 'OVERLAP_INVALID' || error.code === 'POSTING_NOT_FOUND') {
      return { message: OVERLAP_CHANGED_AGAIN, history: false, postingId: undefined }
    }
    return { message: error.message, history: false, postingId: error.postingId }
  })

  /** "Lançar outro período": back to the upload, with the period suggested again. */
  function again(): void {
    importing.clearFeedback()
    filled = false
    result.value = null
  }

  // --- leaving ------------------------------------------------------------------------------------------
  // Leaving while it saves would hide whether the sales entered (§7.4)
  onBeforeRouteLeave(() => !confirmation.sending.value)
  useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
    if (!draft.hasContent && !confirmation.sending.value) return
    event.preventDefault()
    event.returnValue = ''
  })
  function cancel(): void {
    draft.reset()
    importing.clearFeedback()
    void router.push({ name: SALES_ROUTE_NAME })
  }

  return {
    draft,
    importing,
    pairing,
    review,
    confirmation,
    mode,
    manual,
    setMode,
    today,
    period,
    periodProblem,
    periodSuggestion,
    check,
    question,
    products,
    counts,
    coverage,
    pending,
    unreadKeys,
    missingQuantities,
    preview,
    calculating,
    upToDate,
    consumption,
    partial,
    sameSales,
    valueConfirmed,
    revenue,
    bar,
    canLaunch,
    launch,
    launchError,
    result,
    again,
    recalculate,
    cancel,
  }
}
