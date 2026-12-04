import { ref } from 'vue'

import { VALIDATION_CAUSES, type ValidateBody, type ValidationCause } from '../schemas/review-actions.schema'
import type { CauseCode, Pending } from '../types'

export type LabelAction = 'return' | 'justify'
export type Resolution = { kind: 'surplus'; reason: string } | { kind: 'label'; action: LabelAction; reason?: string }

const isValidationCause = (cause: CauseCode | null): cause is ValidationCause => VALIDATION_CAUSES.includes(cause as ValidationCause)

/**
 * The decisions of the review kept on the screen until "Validar e baixar" (Stock-Count 19 D3): the
 * causes, the surpluses accepted and the used labels found. In memory only: a reload starts again.
 */
export function useReviewState() {
  const causes = ref(new Map<string, ValidationCause>())
  /** By count item. */
  const surpluses = ref(new Map<string, string>())
  /** By portion. */
  const labels = ref(new Map<string, { action: LabelAction; reason?: string }>())

  function setCause(itemId: string, cause: CauseCode): void {
    causes.value = new Map(causes.value).set(itemId, isValidationCause(cause) ? cause : 'unidentified')
  }
  function acceptSurplus(itemId: string, reason: string): void {
    surpluses.value = new Map(surpluses.value).set(itemId, reason)
  }
  function resolveLabel(portionId: string, action: LabelAction, reason?: string): void {
    labels.value = new Map(labels.value).set(portionId, reason === undefined ? { action } : { action, reason })
  }
  function without<T>(map: Map<string, T>, key: string): Map<string, T> {
    const next = new Map(map)
    next.delete(key)
    return next
  }
  /** "Desfazer" (F15): the pending is open again. */
  function undo(pending: Pending): void {
    if (pending.kind === 'surplus_above_tolerance') surpluses.value = without(surpluses.value, pending.item.id)
    else if (pending.kind === 'used_label_found' && pending.label) labels.value = without(labels.value, pending.label.portion_id)
  }
  /** A recount or an exclusion starts the item again: its decisions go. */
  function forget(itemId: string): void {
    causes.value = without(causes.value, itemId)
    surpluses.value = without(surpluses.value, itemId)
  }
  /** A pending that left the answer loses its resolution; the others stay (after F06 too, §10.2). */
  function prune(required: Pending[]): void {
    const items = new Set(required.filter((pending) => pending.kind === 'surplus_above_tolerance').map((pending) => pending.item.id))
    const portions = new Set(required.flatMap((pending) => (pending.kind === 'used_label_found' && pending.label ? [pending.label.portion_id] : [])))
    surpluses.value = new Map([...surpluses.value].filter(([itemId]) => items.has(itemId)))
    labels.value = new Map([...labels.value].filter(([portionId]) => portions.has(portionId)))
  }

  function resolutionOf(pending: Pending): Resolution | null {
    if (pending.kind === 'surplus_above_tolerance') {
      const reason = surpluses.value.get(pending.item.id)
      return reason === undefined ? null : { kind: 'surplus', reason }
    }
    if (pending.kind === 'used_label_found' && pending.label) {
      const resolution = labels.value.get(pending.label.portion_id)
      return resolution ? { kind: 'label', ...resolution } : null
    }
    // A recount leaves the review once asked: it is never resolved here
    return null
  }
  const resolvedCount = (required: Pending[]) => required.filter((pending) => resolutionOf(pending) !== null).length

  /** The cause chosen, the one saved (if the validation takes it), or "Não identificada" (D4). */
  const causeOf = (itemId: string, saved: CauseCode | null = null): ValidationCause =>
    causes.value.get(itemId) ?? (isValidationCause(saved) ? saved : 'unidentified')

  /** The body of POST /validate: every divergent item goes with a cause, unidentified when none (D4). */
  function body(purchasesAttested: boolean, divergent: { id: string; cause: CauseCode | null }[]): ValidateBody {
    return {
      purchases_attested: purchasesAttested,
      causes: divergent.map((item) => ({ item_id: item.id, cause: causeOf(item.id, item.cause) })),
      accepted_surpluses: [...surpluses.value].map(([itemId, reason]) => ({ item_id: itemId, reason })),
      found_labels: [...labels.value].map(([portionId, resolution]) => ({ portion_id: portionId, ...resolution })),
    }
  }

  return { setCause, acceptSurplus, resolveLabel, undo, forget, prune, resolutionOf, resolvedCount, causeOf, body }
}
