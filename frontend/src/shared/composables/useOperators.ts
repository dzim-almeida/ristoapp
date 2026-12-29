import { ref, watch, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { operatorsService, type Operator } from '@/shared/api/operators'

/**
 * The cooks of a dialog, read at each opening and frozen while it stays open: the LIFO order never
 * moves under the finger (operational decision 44). Device only.
 */
export function useOperators(open: Ref<boolean>) {
  const operators = ref<Operator[] | null>(null)
  const error = ref<string | null>(null)
  let request = 0

  async function load(): Promise<void> {
    const current = ++request
    operators.value = null
    error.value = null
    try {
      const list = await operatorsService.listOperators()
      if (current === request) operators.value = list
    } catch (failure) {
      if (current === request) error.value = toApiError(failure).message
    }
  }

  watch(
    open,
    (isOpen) => {
      if (isOpen) void load()
    },
    { immediate: true },
  )

  return { operators, error, reload: load }
}
