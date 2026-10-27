import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { NOTICE_MS, RECIPE_GONE_NOTICE, recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeAction, RecipeListItem, RecipeUsages } from '../types'

/** What the deactivation dialog shows: the recipe and, for a sub-recipe, who uses it. */
export interface PendingDeactivation {
  recipe: RecipeListItem
  /** null for a final dish; a sub-recipe brings its active users (decision 16). */
  usages: RecipeUsages | null
}

/**
 * Deactivate and reactivate the recipes of the dashboard (Tech-spec 06 §10). A sub-recipe asks
 * its usages before the confirmation. Every change reloads the recipes and the inventory: the
 * semi-prepared item of a sub-recipe changes with it (D4).
 */
export function useRecipeStatusActions() {
  const queryClient = useQueryClient()

  const pending = shallowRef<PendingDeactivation | null>(null)
  const dialogError = ref<string | null>(null)
  const notice = ref<string | null>(null)
  const noticeTone = ref<'success' | 'danger'>('success')

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  let noticeTimer: ReturnType<typeof setTimeout> | undefined

  function say(message: string, tone: 'success' | 'danger' = 'success'): void {
    clearTimeout(noticeTimer)
    notice.value = message
    noticeTone.value = tone
    noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
  }

  onScopeDispose(() => clearTimeout(noticeTimer))

  async function reload(): Promise<void> {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: recipeKeys.all }),
      queryClient.invalidateQueries({ queryKey: ['inventory'] }),
    ])
  }

  /** Done, or the message of the failure; a recipe gone reloads the list with a notice. */
  async function run(work: () => Promise<unknown>): Promise<true | string | null> {
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'RECIPE_NOT_FOUND') {
        pending.value = null
        say(RECIPE_GONE_NOTICE, 'danger')
        await reload()
        return null
      }
      // FORBIDDEN_ROLE, 422, network, 5xx: the API message
      return apiError.message
    } finally {
      mutation.reset()
    }
  }

  async function request(action: RecipeAction, recipe: RecipeListItem): Promise<void> {
    if (busy.value) return
    dialogError.value = null
    if (action.kind === 'reactivate') {
      // Loses nothing and is undone with one click: no confirmation (as the inventory)
      const result = await run(() => recipesService.setRecipeStatus(recipe.id, true))
      if (result === true) {
        say('Ficha reativada.')
        await reload()
      } else if (result) {
        say(result, 'danger')
      }
      return
    }
    if (recipe.recipe_type === 'final_dish') {
      pending.value = { recipe, usages: null }
      return
    }
    let usages: RecipeUsages | undefined
    const result = await run(async () => (usages = await recipesService.getUsages(recipe.id)))
    if (result === true) {
      if (usages) pending.value = { recipe, usages }
    } else if (result) {
      say(result, 'danger')
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current || busy.value) return
    dialogError.value = null
    const result = await run(() => recipesService.setRecipeStatus(current.recipe.id, false))
    if (result !== true) {
      if (result) dialogError.value = result
      return
    }
    pending.value = null
    say('Ficha inativada.')
    await reload()
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  return { pending, dialogError, notice, noticeTone, busy, request, confirm, cancel }
}
