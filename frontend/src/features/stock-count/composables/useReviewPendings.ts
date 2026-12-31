import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, watch, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { Execution } from '../types'
import type { useReviewState } from './useReviewState'

/**
 * GET /pendings of the review (admin, awaiting validation; Stock-Count 19 §10.2). Read again on the
 * focus of the window: an Entry launched in the other tab (D2) changes them.
 */
function usePendings(executionId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.pendings(executionId.value)),
    queryFn: () => stockCountService.getPendings(executionId.value),
    enabled,
    refetchOnWindowFocus: true,
  })
}

/**
 * The pendings with the labels the admin discards (Stock-Count 16, Revisão 12). Read only while there is a discard:
 * without one, GET /pendings is the answer. The previous answer stays on screen while the next one is read.
 */
function usePendingsPreview(executionId: Ref<string>, discards: Ref<string[]>, enabled: Ref<boolean>) {
  const ids = computed(() => [...new Set(discards.value)].sort())
  return useQuery({
    queryKey: computed(() => stockCountKeys.pendingsPreview(executionId.value, ids.value)),
    queryFn: () => stockCountService.previewPendings(executionId.value, ids.value),
    enabled: computed(() => enabled.value && ids.value.length > 0),
    placeholderData: keepPreviousData,
    retry: false,
  })
}

/** The query of the pendings, as the screen and the validation read it. */
export type PendingsQuery = ReturnType<typeof usePendings>

/**
 * The pendings and warnings of the review (Stock-Count 19 §9.5, §9.6; Stock-Count 32 §10.3): the
 * labels not found with the ones the admin discards, and how many of them are resolved.
 */
export function useReviewPendings(
  executionId: Ref<string>,
  reading: Ref<boolean>,
  execution: Ref<Execution | null>,
  state: ReturnType<typeof useReviewState>,
  /** Grows when a draft replaces the decisions (Stock-Count 65): they are pruned again. */
  restores: Ref<number>,
) {
  const pendings = usePendings(executionId, reading)
  const required = computed(() => pendings.data.value?.required ?? [])
  // The labels the admin discards here (D4): the preview lists them apart, and the ones left to classify without them (Stock-Count 16, Revisão 12)
  const discardIds = computed(() =>
    (pendings.data.value?.unread_labels ?? []).map((label) => label.label.portion_id).filter((portionId) => state.resolutionOfLabel(portionId)?.kind === 'discard'),
  )
  const preview = usePendingsPreview(executionId, discardIds, reading)
  const previewing = computed(() => discardIds.value.length > 0)
  const previewed = computed(() => (previewing.value ? (preview.data.value ?? null) : null))
  // Without the answer for the current discards the screen does not know what the validation will accept
  const previewFailed = computed(() => previewing.value && preview.isError.value)
  const previewBlocked = computed(() => previewing.value && (preview.isError.value || preview.data.value === undefined || preview.isPlaceholderData.value))
  /** The pendings first: a label classified elsewhere leaves them, and its discard with it. */
  async function retryPreview(): Promise<void> {
    await pendings.refetch()
    if (previewing.value) await preview.refetch()
  }
  const unreadLabels = computed(() => previewed.value?.unread_labels ?? pendings.data.value?.unread_labels ?? [])
  const discardedLabels = computed(() => previewed.value?.discarded_labels ?? [])
  // Every label not found of the screen, the discarded ones included
  const notFoundLabels = computed(() => [...unreadLabels.value, ...discardedLabels.value])
  const warnings = computed(() => pendings.data.value?.warnings ?? [])
  // Stock-Count 32 §10.2: the items a closing left unmeasured; a notice, never a pending (decision 145)
  const missingAtClosing = computed(() => pendings.data.value?.missing_at_closing ?? [])
  const cutAt = computed(() => pendings.data.value?.cut_at ?? execution.value?.cut_at ?? null)
  // A pending that left the answer loses its resolution; the others stay (§10.2)
  // The portions of the labels not found that the count still has: a decision for another one is dropped (pending item 12)
  const listedPortions = computed(
    () => new Set([...(pendings.data.value?.unread_labels ?? []), ...discardedLabels.value].map((label) => label.label.portion_id)),
  )
  watch([required, listedPortions, restores], ([current, listed]) => {
    // Only once the pendings are read: before them nothing is listed and every decision would be dropped
    if (pendings.data.value) state.prune(current, listed)
  })
  // The pendings and the labels not found: each one is resolved on its card (Stock-Count 32 D3, D4)
  const totalPendings = computed(() => required.value.length + notFoundLabels.value.length)
  // An item marked for the recount leaves its pendings to the new round: they count as resolved (pending item 16)
  const resolved = computed(
    () =>
      required.value.filter((pending) => state.resolutionOf(pending) !== null || state.recountMarked(pending.item.id)).length +
      notFoundLabels.value.filter((label) => state.resolutionOfLabel(label.label.portion_id) !== null || state.recountMarked(label.item.id)).length,
  )
  const unresolved = computed(() => totalPendings.value - resolved.value)
  /** "1 descartada · 2 saída sem leitura": the labels not found already classified (F05n-c). */
  const classifiedText = computed(() => {
    const kinds = notFoundLabels.value.map((label) => state.resolutionOfLabel(label.label.portion_id)?.kind)
    const discarded = kinds.filter((kind) => kind === 'discard').length
    const unread = kinds.filter((kind) => kind === 'unread').length
    const parts = [discarded > 0 ? `${discarded} descartada${discarded > 1 ? 's' : ''}` : null, unread > 0 ? `${unread} saída${unread > 1 ? 's' : ''} sem leitura` : null]
    return parts.filter(Boolean).join(' · ') || null
  })
  /** The labels not found and how many are classified, for the foot of the table (F01n-3, F02n). */
  const notFoundCounts = computed(() => {
    const kinds = notFoundLabels.value.map((label) => state.resolutionOfLabel(label.label.portion_id)?.kind)
    return { total: notFoundLabels.value.length, discarded: kinds.filter((kind) => kind === 'discard').length, unread: kinds.filter((kind) => kind === 'unread').length }
  })

  return {
    pendings,
    previewFailed,
    previewBlocked,
    retryPreview,
    required,
    unreadLabels,
    discardedLabels,
    notFoundLabels,
    warnings,
    missingAtClosing,
    cutAt,
    totalPendings,
    resolved,
    unresolved,
    classifiedText,
    notFoundCounts,
  }
}
