import { computed, ref } from 'vue'

import type { ValidateBody } from '../schemas/review-actions.schema'
import type { CauseCode } from '../types'

/**
 * The decisions of the review kept on the screen until the validation (§9.5, D1): the accepted
 * moved items and the causes. In memory only: a reload starts again.
 */
export function useReviewState() {
  const accepted = ref(new Set<string>())
  const causes = ref(new Map<string, CauseCode>())

  function accept(itemId: string): void {
    accepted.value = new Set(accepted.value).add(itemId)
  }
  function undo(itemId: string): void {
    const next = new Set(accepted.value)
    next.delete(itemId)
    accepted.value = next
  }
  function setCause(itemId: string, cause: CauseCode): void {
    causes.value = new Map(causes.value).set(itemId, cause)
  }
  /** A recount starts the item again: its decisions go. */
  function forget(itemId: string): void {
    undo(itemId)
    const next = new Map(causes.value)
    next.delete(itemId)
    causes.value = next
  }

  const isAccepted = (itemId: string) => accepted.value.has(itemId)
  /** The cause chosen, the one saved, or "Não identificada" (D4). */
  const causeOf = (itemId: string, saved: CauseCode | null = null): CauseCode => causes.value.get(itemId) ?? saved ?? 'unidentified'

  /** The body of POST /validate: every divergent item goes with a cause, unidentified when none (D4). */
  function body(movedIds: string[], divergent: { id: string; cause: CauseCode | null }[]): ValidateBody {
    return {
      accepted_moved_item_ids: movedIds.filter((id) => accepted.value.has(id)),
      causes: divergent.map((item) => ({ item_id: item.id, cause: causeOf(item.id, item.cause) })),
    }
  }

  return { accept, undo, setCause, forget, isAccepted, causeOf, body, acceptedCount: computed(() => accepted.value.size) }
}
