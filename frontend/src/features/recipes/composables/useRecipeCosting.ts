import { useMutation } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, watch, type Ref } from 'vue'

import { COSTING_DEBOUNCE_MS } from '../constants'
import { toCostingPayload } from '../schemas/recipe-form.schema'
import { recipesService } from '../service'
import type { RecipeCosting, RecipeFormValues } from '../types'

/**
 * Live costs of the form (Tech-spec 07 §8.2): 300 ms after the last change, the preview of the
 * backend (Tech-spec 03 D1), the older request cancelled. While it loads, the last values stay
 * (stale); a failure keeps them with a message. The cook never asks (the route is for writers).
 */
export function useRecipeCosting(values: Ref<RecipeFormValues>, enabled: Ref<boolean>) {
  const costing = ref<RecipeCosting | null>(null)
  const failed = ref(false)
  let controller: AbortController | null = null
  let timer: ReturnType<typeof setTimeout> | undefined

  const mutation = useMutation({
    mutationFn: ({ body, signal }: { body: ReturnType<typeof toCostingPayload>; signal: AbortSignal }) =>
      recipesService.previewCosting(body, signal),
    gcTime: 0,
  })

  async function ask(): Promise<void> {
    controller?.abort()
    const current = new AbortController()
    controller = current
    try {
      costing.value = await mutation.mutateAsync({ body: toCostingPayload(values.value), signal: current.signal })
      failed.value = false
    } catch {
      // A cancelled request is replaced by the next one; any other keeps the last values
      if (!current.signal.aborted) failed.value = true
    }
  }

  // Only what the costs depend on: the row names and the steps do not ask again
  const inputs = computed(() => JSON.stringify(toCostingPayload(values.value)))

  watch(inputs, () => {
    if (!enabled.value) return
    clearTimeout(timer)
    timer = setTimeout(() => void ask(), COSTING_DEBOUNCE_MS)
  })

  onScopeDispose(() => {
    clearTimeout(timer)
    controller?.abort()
  })

  return {
    /** null until the first answer: the edition shows the saved recipe until then. */
    costing,
    loading: computed(() => mutation.isPending.value),
    failed,
    /** A new form (Cadastrar outra): forget the costs of the previous one. */
    reset: () => {
      clearTimeout(timer)
      controller?.abort()
      costing.value = null
      failed.value = false
    },
  }
}
