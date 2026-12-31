import { ref } from 'vue'

import { reviewReasonSchema, type DiscardCause, type ValidateBody } from '../schemas/review-actions.schema'
import type { ReviewDraft } from '../schemas/review-draft.schema'
import type { Pending } from '../types'

/** A surplus above the tolerance: entered at the average cost (decision 87) or kept as it is (D3). */
export type SurplusResolution = { kind: 'entry'; reason: string } | { kind: 'kept' }
/**
 * A label of the review, by portion: justified (a used label), reversed (the reading, D5), discarded
 * or left without a reading (a label not found, D4).
 */
export type LabelResolution =
  | { kind: 'justify'; reason: string }
  | { kind: 'reversal'; reason: string }
  | { kind: 'discard'; cause: DiscardCause; reason: string }
  | { kind: 'unread' }
/** A pot weighed above its balance whose weight is accepted, with a reason; a new label is the default (decision 153). */
export type PotResolution = { reason: string; reissueLabel: boolean }
/** What the drawer shows for a pending that is resolved. */
export type Resolution =
  | { kind: 'surplus'; resolution: SurplusResolution }
  | { kind: 'label'; resolution: LabelResolution }
  | { kind: 'pot'; resolution: PotResolution }

const reasonOk = (reason: string) => reviewReasonSchema.safeParse(reason).success

/**
 * The decisions of the review kept on the screen until "Validar e baixar" (Stock-Count 19 D3, Revision 8
 * D3 to D5). `useReviewDraft` keeps them on the server too (Stock-Count 65).
 */
export function useReviewState() {
  /** By count item. */
  const surpluses = ref(new Map<string, SurplusResolution>())
  /** By portion. */
  const labels = ref(new Map<string, LabelResolution>())
  /** By portion: the pots whose weight is accepted. */
  const pots = ref(new Map<string, PotResolution>())
  /** The items marked for a recount, asked together at the end (pending item 16); by count item, in the order marked. */
  const recounts = ref(new Set<string>())

  function put<K, V>(map: Map<K, V>, key: K, value: V): Map<K, V> {
    return new Map(map).set(key, value)
  }
  function without<K, V>(map: Map<K, V>, key: K): Map<K, V> {
    const next = new Map(map)
    next.delete(key)
    return next
  }

  /** Returns false when the justification has fewer than 10 characters: nothing is resolved. */
  function resolveSurplusEntry(itemId: string, reason: string): boolean {
    if (!reasonOk(reason)) return false
    surpluses.value = put(surpluses.value, itemId, { kind: 'entry', reason })
    return true
  }
  /** One reason written once for several surpluses: each item keeps its own decision, undone on its own. */
  function resolveSurplusEntries(itemIds: string[], reason: string): boolean {
    if (!reasonOk(reason)) return false
    for (const itemId of itemIds) resolveSurplusEntry(itemId, reason)
    return true
  }
  function resolveSurplusKept(itemId: string): void {
    surpluses.value = put(surpluses.value, itemId, { kind: 'kept' })
  }
  function resolveDiscard(portionId: string, cause: DiscardCause, reason: string): boolean {
    if (!reasonOk(reason)) return false
    labels.value = put(labels.value, portionId, { kind: 'discard', cause, reason })
    return true
  }
  function resolveUnread(portionId: string): void {
    labels.value = put(labels.value, portionId, { kind: 'unread' })
  }
  function justifyUsed(portionId: string, reason: string): boolean {
    if (!reasonOk(reason)) return false
    labels.value = put(labels.value, portionId, { kind: 'justify', reason })
    return true
  }
  /** The reading is reversed in the validation: the decision is registered here (D06c-3b); the password is asked there. */
  function registerReversal(portionId: string, reason: string): boolean {
    if (!reasonOk(reason)) return false
    labels.value = put(labels.value, portionId, { kind: 'reversal', reason })
    return true
  }
  /** "Aceitar o peso" (decision 153): false when the reason has fewer than 10 characters, and nothing is resolved. */
  function acceptPot(portionId: string, reason: string, reissueLabel: boolean): boolean {
    if (!reasonOk(reason)) return false
    pots.value = put(pots.value, portionId, { reason, reissueLabel })
    return true
  }
  /** How many readings are reversed: the validation dialog asks the password only when there is one. */
  const reversalCount = (): number => [...labels.value.values()].filter((resolution) => resolution.kind === 'reversal').length
  function undoLabel(portionId: string): void {
    labels.value = without(labels.value, portionId)
  }

  /** "Desfazer" (F15): the pending is open again. */
  function undo(pending: Pending): void {
    if (pending.kind === 'surplus_above_tolerance') surpluses.value = without(surpluses.value, pending.item.id)
    else if (pending.kind === 'used_label_found' && pending.label) undoLabel(pending.label.portion_id)
    else if (pending.kind === 'pot_irregular' && pending.label) pots.value = without(pots.value, pending.label.portion_id)
  }
  /** "Recontagem": the item goes into the batch asked at the end, with one reason (pending item 16). */
  function markRecount(itemId: string): void {
    recounts.value = new Set(recounts.value).add(itemId)
  }
  function unmarkRecount(itemId: string): void {
    const next = new Set(recounts.value)
    next.delete(itemId)
    recounts.value = next
  }
  const recountMarked = (itemId: string): boolean => recounts.value.has(itemId)
  const recountIds = (): string[] => [...recounts.value]
  /** The batch was asked: the marks go. */
  function clearRecounts(): void {
    recounts.value = new Set()
  }
  /** A mark of an item that is no longer in the count (excluded, cancelled) is dropped. */
  function pruneRecounts(present: ReadonlySet<string>): void {
    recounts.value = new Set([...recounts.value].filter((itemId) => present.has(itemId)))
  }
  /** A recount or an exclusion starts the item again: its decisions go. */
  function forget(itemId: string): void {
    surpluses.value = without(surpluses.value, itemId)
    unmarkRecount(itemId)
  }
  /**
   * A pending that left the answer loses its resolution; the others stay (after F06 too, §10.2). `listed` are the
   * portions of the labels not found that the screen still lists: a decision for any other is dropped, or the
   * validation would send a portion that is no longer one of the count (pending item 12).
   */
  function prune(required: Pending[], listed: ReadonlySet<string> = new Set()): void {
    const items = new Set(required.filter((pending) => pending.kind === 'surplus_above_tolerance').map((pending) => pending.item.id))
    const portions = new Set(required.flatMap((pending) => (pending.kind === 'used_label_found' && pending.label ? [pending.label.portion_id] : [])))
    surpluses.value = new Map([...surpluses.value].filter(([itemId]) => items.has(itemId)))
    labels.value = new Map(
      [...labels.value].filter(([portionId, resolution]) =>
        resolution.kind === 'discard' || resolution.kind === 'unread' ? listed.has(portionId) : portions.has(portionId),
      ),
    )
    const potPortions = new Set(required.flatMap((pending) => (pending.kind === 'pot_irregular' && pending.label ? [pending.label.portion_id] : [])))
    pots.value = new Map([...pots.value].filter(([portionId]) => potPortions.has(portionId)))
  }

  /** The decisions as the draft of the server takes them (Stock-Count 64 §4); the password is never one of them. */
  function snapshot(): ReviewDraft {
    return {
      surpluses: [...surpluses.value].map(([item_id, resolution]) => ({ item_id, ...resolution })),
      labels: [...labels.value].map(([portion_id, resolution]) => ({ portion_id, ...resolution })),
      pots: [...pots.value].map(([portion_id, pot]) => ({ portion_id, reason: pot.reason, reissue_label: pot.reissueLabel })),
      recounts: [...recounts.value],
    }
  }
  /** The draft replaces every decision of the screen. */
  function restore(draft: ReviewDraft): void {
    surpluses.value = new Map(
      draft.surpluses.map((row) => [row.item_id, row.kind === 'entry' ? { kind: 'entry', reason: row.reason! } : { kind: 'kept' }]),
    )
    labels.value = new Map(
      draft.labels.map((row): [string, LabelResolution] => {
        if (row.kind === 'unread') return [row.portion_id, { kind: 'unread' }]
        if (row.kind === 'discard') return [row.portion_id, { kind: 'discard', cause: row.cause as DiscardCause, reason: row.reason! }]
        return [row.portion_id, { kind: row.kind, reason: row.reason! }]
      }),
    )
    pots.value = new Map(draft.pots.map((row) => [row.portion_id, { reason: row.reason, reissueLabel: row.reissue_label }]))
    recounts.value = new Set(draft.recounts)
  }

  function resolutionOf(pending: Pending): Resolution | null {
    if (pending.kind === 'surplus_above_tolerance') {
      const resolution = surpluses.value.get(pending.item.id)
      return resolution ? { kind: 'surplus', resolution } : null
    }
    if (pending.kind === 'used_label_found' && pending.label) {
      const resolution = labels.value.get(pending.label.portion_id)
      return resolution ? { kind: 'label', resolution } : null
    }
    if (pending.kind === 'pot_irregular' && pending.label) {
      const resolution = pots.value.get(pending.label.portion_id)
      return resolution ? { kind: 'pot', resolution } : null
    }
    // A recount leaves the review once asked: it is never resolved here
    return null
  }
  const resolutionOfLabel = (portionId: string): LabelResolution | null => labels.value.get(portionId) ?? null
  const resolvedCount = (required: Pending[]) => required.filter((pending) => resolutionOf(pending) !== null).length

  /**
   * The body of POST /validate (Stock-Count 16 §5). `causes` is empty (D7). The password is the one typed in
   * the validation dialog, and it goes only when a reading is reversed (the server requires both or neither).
   */
  function body(purchasesAttested: boolean, _divergent: { id: string }[] = [], password?: string): ValidateBody {
    const entries = [...labels.value]
    const reversals = entries.flatMap(([portionId, resolution]) => (resolution.kind === 'reversal' ? [portionId] : []))
    const body: ValidateBody = {
      purchases_attested: purchasesAttested,
      causes: [],
      accepted_surpluses: [...surpluses.value].flatMap(([itemId, resolution]) => (resolution.kind === 'entry' ? [{ item_id: itemId, reason: resolution.reason }] : [])),
      kept_surpluses: [...surpluses.value].flatMap(([itemId, resolution]) => (resolution.kind === 'kept' ? [itemId] : [])),
      found_labels: entries.flatMap(([portionId, resolution]) => (resolution.kind === 'justify' ? [{ portion_id: portionId, action: 'justify' as const, reason: resolution.reason }] : [])),
      discards: entries.flatMap(([portionId, resolution]) =>
        resolution.kind === 'discard' ? [{ portion_id: portionId, cause: resolution.cause, reason: resolution.reason }] : [],
      ),
      unread_labels: entries.flatMap(([portionId, resolution]) => (resolution.kind === 'unread' ? [{ portion_id: portionId }] : [])),
      irregular_pots: [...pots.value].map(([portionId, resolution]) => ({ portion_id: portionId, reason: resolution.reason, reissue_label: resolution.reissueLabel })),
      read_reversals: reversals,
    }
    if (reversals.length > 0 && password !== undefined) body.password = password
    return body
  }

  return {
    resolveSurplusEntry,
    resolveSurplusEntries,
    resolveSurplusKept,
    resolveDiscard,
    resolveUnread,
    justifyUsed,
    registerReversal,
    acceptPot,
    reversalCount,
    undoLabel,
    undo,
    forget,
    markRecount,
    unmarkRecount,
    recountMarked,
    recountIds,
    clearRecounts,
    pruneRecounts,
    prune,
    snapshot,
    restore,
    resolutionOf,
    resolutionOfLabel,
    resolvedCount,
    body,
  }
}
