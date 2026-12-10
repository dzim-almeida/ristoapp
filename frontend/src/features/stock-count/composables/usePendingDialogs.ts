import { computed, ref, type Ref } from 'vue'

import type { Pending } from '../types'
import { useItemLabels } from './useItemLabels'
import type { useReviewState } from './useReviewState'

/**
 * The dialogs of a pending of the review: the used label, by the reversal of the reading (D06c-3b)
 * or the justification (F04n), and the pot weighed above its balance (decision 153).
 */
export function usePendingDialogs(executionId: Ref<string>, state: ReturnType<typeof useReviewState>, recount: (pending: Pending) => void) {
  const reversalTarget = ref<Pending | null>(null)
  const reversalOpen = ref(false)
  const justifyTarget = ref<Pending | null>(null)
  const justifyOpen = ref(false)
  function openReversal(pending: Pending): void {
    reversalTarget.value = pending
    reversalOpen.value = true
  }
  function openJustify(pending: Pending): void {
    justifyTarget.value = pending
    justifyOpen.value = true
  }
  function confirmReversal(reason: string): void {
    if (reversalTarget.value?.label) state.registerReversal(reversalTarget.value.label.portion_id, reason)
    reversalOpen.value = false
  }
  function confirmJustify(reason: string): void {
    if (justifyTarget.value?.label) state.justifyUsed(justifyTarget.value.label.portion_id, reason)
    justifyOpen.value = false
  }
  // The pot weighed above its balance (decision 153): its weight comes from the label read in the count
  const potTarget = ref<Pending | null>(null)
  const potOpen = ref(false)
  const potLabels = useItemLabels(
    executionId,
    computed(() => potTarget.value?.item.id ?? ''),
    computed(() => potTarget.value !== null),
  )
  const potWeight = computed(() => potLabels.labels.data.value?.find((label) => label.portion_id === potTarget.value?.label?.portion_id)?.weight ?? null)
  function openPot(pending: Pending): void {
    potTarget.value = pending
    potOpen.value = true
  }
  function acceptPot(reason: string, reissueLabel: boolean): void {
    if (potTarget.value?.label && state.acceptPot(potTarget.value.label.portion_id, reason, reissueLabel)) potOpen.value = false
  }
  function recountPot(): void {
    potOpen.value = false
    if (potTarget.value && !state.recountMarked(potTarget.value.item.id)) recount(potTarget.value)
  }

  return {
    reversalTarget,
    reversalOpen,
    justifyTarget,
    justifyOpen,
    openReversal,
    openJustify,
    confirmReversal,
    confirmJustify,
    potTarget,
    potOpen,
    potWeight,
    openPot,
    acceptPot,
    recountPot,
  }
}
