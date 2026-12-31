import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { compareDecimal } from '@/shared/utils/decimal'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { Recipe, SingleDishBody, SingleDishMode, SingleDishPreview } from '../types'

/** What the dialog can't solve by itself: the page takes over. */
export type SingleDishOutcome =
  | { kind: 'applied'; recipe: Recipe }
  /** Someone changed the recipe since it was opened. */
  | { kind: 'changed'; message: string }
  | { kind: 'gone' }

/** Preview and application of a dish of several portions turned into one dish (Tech-spec 30 §6.2). */
export function useSingleDish(recipe: Ref<Recipe>, mode: Ref<SingleDishMode>, finish: (outcome: SingleDishOutcome) => void) {
  const queryClient = useQueryClient()
  const preview = shallowRef<SingleDishPreview | null>(null)
  const loading = ref(false)
  const applying = ref(false)
  /** `retry`: the preview has to be asked again; without it, applying can be tried again. */
  const failure = ref<{ message: string; retry: boolean } | null>(null)
  /** The conversion is refused as the recipe is now: nothing to try again. */
  const refused = ref(false)
  const mergeFees = ref(true)

  /** "Outros valores" above zero, or null: only then the box makes sense. */
  const otherFees = computed(() => {
    const financials = recipe.value.financials
    if (!financials || !('other_fees' in financials)) return null
    return compareDecimal(financials.other_fees, '0') > 0 ? financials.other_fees : null
  })
  const body = computed<SingleDishBody>(() => ({
    mode: mode.value,
    portions: recipe.value.portions,
    merge_other_fees: otherFees.value !== null && mergeFees.value,
  }))
  const ready = computed(() => preview.value !== null && !loading.value && !refused.value && !failure.value?.retry)

  function handle(cause: unknown, retry: boolean): void {
    const error = toApiError(cause)
    if (error.code === 'RECIPE_NOT_FOUND') return finish({ kind: 'gone' })
    if (error.code === 'RECIPE_PORTIONS_CHANGED') return finish({ kind: 'changed', message: error.message })
    refused.value = error.code === 'SINGLE_DISH_QUANTITY_ZERO'
    failure.value = { message: error.message, retry: retry && !refused.value }
  }

  let last = 0
  async function load(): Promise<void> {
    const request = ++last
    loading.value = true
    failure.value = null
    refused.value = false
    try {
      const answer = await recipesService.previewSingleDish(recipe.value.id, body.value)
      if (request === last) preview.value = answer
    } catch (cause) {
      if (request !== last) return
      preview.value = null
      handle(cause, true)
    } finally {
      if (request === last) loading.value = false
    }
  }

  /** Each opening asks again: the recipe or the costs may be others. */
  function start(): void {
    preview.value = null
    mergeFees.value = true
    void load()
  }

  /** The dialog closed: an answer on its way no longer matters. */
  function stop(): void {
    last += 1
    loading.value = false
  }

  function setMergeFees(merge: boolean): void {
    if (applying.value) return
    mergeFees.value = merge
    void load()
  }

  async function apply(): Promise<void> {
    if (!ready.value || applying.value) return
    applying.value = true
    failure.value = null
    try {
      const converted = await recipesService.applySingleDish(recipe.value.id, body.value)
      queryClient.setQueryData(recipeKeys.recipe(converted.id), converted)
      void queryClient.invalidateQueries({ queryKey: recipeKeys.all, refetchType: 'none' })
      // On the page of the recipe, the history is in view and gains this entry (Tech-spec 38 case 13)
      void queryClient.invalidateQueries({ queryKey: recipeKeys.historyOf(converted.id) })
      finish({ kind: 'applied', recipe: converted })
    } catch (cause) {
      handle(cause, false)
    } finally {
      applying.value = false
    }
  }

  return { preview, loading, applying, failure, ready, mergeFees, otherFees, load, start, stop, setMergeFees, apply }
}
