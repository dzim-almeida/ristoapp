import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { NOTICE_MS, RECIPE_DELETED_NOTICE, RECIPE_GONE_NOTICE, recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeAction, RecipeRef, RecipeUsages } from '../types'
import type { RecipeNotice } from './useRecipeNavigation'

/** What the deactivation dialog shows: the recipe and, for a sub-recipe, who uses it. */
export interface PendingDeactivation {
  recipe: RecipeRef
  /** null for a final dish; a sub-recipe brings its active users (decision 16). */
  usages: RecipeUsages | null
}

/** What the deletion dialog shows: the question or, once refused, the reason of the API. */
export interface PendingDeletion {
  recipe: RecipeRef
  refusal: string | null
}

/** The recipe was used: it can only be deactivated (review R9 and R12). */
const REFUSALS = ['RECIPE_USED_IN_COMPOSITION', 'RECIPE_IN_USE', 'RECIPE_ITEM_IN_USE']

/**
 * Deactivate, reactivate and delete a recipe, from the list or from its page (Tech-spec 06 §10,
 * Tech-spec 38 §6.2). A sub-recipe asks its usages before the deactivation. Every change reloads
 * the recipes and the inventory: the semi-prepared item of a sub-recipe changes with it (D4).
 */
export function useRecipeActions({ leave }: {
  /** The page of the recipe itself: when it is gone, go away with this notice. The list stays. */
  leave?: (notice: RecipeNotice) => Promise<void>
} = {}) {
  const queryClient = useQueryClient()

  const pending = shallowRef<PendingDeactivation | null>(null)
  const deleting = shallowRef<PendingDeletion | null>(null)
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

  /** The recipe no longer exists: its own queries are only marked, asking for them would answer 404. */
  async function dismiss(recipeId: string, gone: RecipeNotice): Promise<void> {
    pending.value = null
    deleting.value = null
    if (leave) await leave(gone)
    else say(gone.message, gone.tone)
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: recipeKeys.all, predicate: ({ queryKey }) => queryKey[2] !== recipeId }),
      queryClient.invalidateQueries({ queryKey: recipeKeys.recipe(recipeId), refetchType: 'none' }),
      queryClient.invalidateQueries({ queryKey: ['inventory'] }),
    ])
  }

  /** Done, or the failure to show; a recipe gone is dealt with here. */
  async function run(recipe: RecipeRef, work: () => Promise<unknown>): Promise<true | { code: string; message: string } | null> {
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      const { code, message } = toApiError(error)
      if (code === 'RECIPE_NOT_FOUND') {
        await dismiss(recipe.id, { message: RECIPE_GONE_NOTICE, tone: 'danger' })
        return null
      }
      // FORBIDDEN_ROLE, 422, network, 5xx: the API message
      return { code, message }
    } finally {
      mutation.reset()
    }
  }

  async function request(action: RecipeAction, recipe: RecipeRef): Promise<void> {
    if (busy.value) return
    dialogError.value = null
    if (action.kind === 'delete') {
      deleting.value = { recipe, refusal: null }
      return
    }
    if (action.kind === 'reactivate') {
      // Loses nothing and is undone with one click: no confirmation (as the inventory)
      const result = await run(recipe, () => recipesService.setRecipeStatus(recipe.id, true))
      if (result === true) {
        say('Ficha reativada.')
        await reload()
      } else if (result) {
        say(result.message, 'danger')
      }
      return
    }
    if (recipe.recipe_type === 'final_dish') {
      pending.value = { recipe, usages: null }
      return
    }
    let usages: RecipeUsages | undefined
    const result = await run(recipe, async () => (usages = await recipesService.getUsages(recipe.id)))
    if (result === true) {
      if (usages) pending.value = { recipe, usages }
    } else if (result) {
      say(result.message, 'danger')
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current || busy.value) return
    dialogError.value = null
    const result = await run(current.recipe, () => recipesService.setRecipeStatus(current.recipe.id, false))
    if (result !== true) {
      if (result) dialogError.value = result.message
      return
    }
    pending.value = null
    say('Ficha inativada.')
    await reload()
  }

  async function confirmDelete(): Promise<void> {
    const current = deleting.value
    if (!current || busy.value) return
    dialogError.value = null
    const { recipe } = current
    const result = await run(recipe, () => recipesService.deleteRecipe(recipe.id))
    if (result === true) await dismiss(recipe.id, { message: RECIPE_DELETED_NOTICE, tone: 'success' })
    else if (result && REFUSALS.includes(result.code)) deleting.value = { recipe, refusal: result.message }
    else if (result) dialogError.value = result.message
  }

  /** "Inativar" of the refusal: on to the confirmation of the deactivation. */
  async function deactivateInstead(): Promise<void> {
    const current = deleting.value
    if (!current) return
    deleting.value = null
    await request({ kind: 'deactivate' }, current.recipe)
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    deleting.value = null
    dialogError.value = null
  }

  return { pending, deleting, dialogError, notice, noticeTone, busy, say, request, confirm, confirmDelete, deactivateInstead, cancel }
}
