import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { NOTICE_MS, RECIPE_CATEGORY_GONE_NOTICE, recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeCategory, RecipeCategoryAction } from '../types'

/** What the confirmation dialog is asking. */
type Pending =
  | { kind: 'deactivate'; category: RecipeCategory }
  | { kind: 'delete'; category: RecipeCategory }
  /** Deleting an active category with recipes: explain and offer to deactivate (§10). */
  | { kind: 'explain'; category: RecipeCategory; body: string }

export interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

/** An inactive category with recipes: nothing to offer, only an explanation. */
export interface Explanation {
  title: string
  body: string
}

const IN_USE_BODY = 'Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.'
const IN_USE_INACTIVE_BODY =
  'Esta categoria tem fichas vinculadas e não pode ser excluída. Ela já está inativa e não aparece em novos cadastros.'

function inUseTitle(category: RecipeCategory): string {
  if (category.recipe_count === 0) return `${category.name} tem fichas vinculadas`
  const noun = category.recipe_count === 1 ? 'ficha' : 'fichas'
  return `${category.name} tem ${category.recipe_count} ${noun}`
}

/**
 * Status and deletion of the recipe categories (Tech-spec 05 §10), as the stock ones: one
 * confirmation dialog, one explanation dialog and one notice; the recipes feature reloads.
 */
export function useRecipeCategoryActions() {
  const queryClient = useQueryClient()

  const pending = shallowRef<Pending | null>(null)
  const explanation = shallowRef<Explanation | null>(null)
  const dialogError = ref<string | null>(null)
  const notice = ref<string | null>(null)
  const noticeTone = ref<'success' | 'danger'>('success')
  /** Counts the deletions: the view moves the focus to the table title. */
  const removals = ref(0)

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
    await queryClient.invalidateQueries({ queryKey: recipeKeys.all })
  }

  const confirmation = computed<Confirmation | null>(() => {
    const current = pending.value
    if (!current) return null
    const { category } = current
    switch (current.kind) {
      case 'deactivate':
        return {
          title: `Inativar ${category.name}?`,
          body: 'A categoria deixa de aparecer para novas fichas. As fichas que já a usam continuam com ela.',
          confirmLabel: 'Inativar',
          tone: 'danger',
        }
      case 'delete':
        return {
          title: `Excluir ${category.name}?`,
          body: 'A categoria será excluída. Esta ação não pode ser desfeita.',
          confirmLabel: 'Excluir',
          tone: 'danger',
        }
      case 'explain':
        return { title: inUseTitle(category), body: current.body, confirmLabel: 'Inativar', tone: 'neutral' }
    }
    return null
  })

  /** Shared handling; returns the message for the open dialog, or null when handled. */
  async function handleError(error: ApiError, current: Pending | null): Promise<string | null> {
    if (error.code === 'CATEGORY_NOT_FOUND') {
      pending.value = null
      say(RECIPE_CATEGORY_GONE_NOTICE)
      await reload()
      return null
    }
    if (error.code === 'CATEGORY_IN_USE' && current?.kind === 'delete') {
      // A recipe was linked after the list loaded: explain with the API text
      const { category } = current
      pending.value = null
      if (category.is_active) pending.value = { kind: 'explain', category, body: error.message }
      else explanation.value = { title: inUseTitle(category), body: error.message }
      await reload()
      return null
    }
    // FORBIDDEN_ROLE, network, 5xx
    return error.message
  }

  async function run(work: () => Promise<unknown>, current: Pending | null): Promise<true | string | null> {
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      return handleError(toApiError(error), current)
    } finally {
      mutation.reset()
    }
  }

  /** Rename is opened by the view (RecipeCategoryFormDialog); the rest is handled here. */
  function request(action: Exclude<RecipeCategoryAction, { kind: 'rename' }>, category: RecipeCategory): void {
    if (busy.value) return
    dialogError.value = null
    switch (action.kind) {
      case 'deactivate':
        pending.value = { kind: 'deactivate', category }
        return
      case 'reactivate':
        // Loses nothing and is undone with one click: no confirmation
        void (async () => {
          const result = await run(() => recipesService.setCategoryStatus(category.id, true), null)
          if (result === true) {
            say(`${category.name} foi reativada.`)
            await reload()
          } else if (result) {
            say(result, 'danger')
          }
        })()
        return
      case 'delete':
        if (category.recipe_count === 0) pending.value = { kind: 'delete', category }
        else if (category.is_active) pending.value = { kind: 'explain', category, body: IN_USE_BODY }
        else explanation.value = { title: inUseTitle(category), body: IN_USE_INACTIVE_BODY }
        return
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current || busy.value) return
    dialogError.value = null
    const { category } = current
    const deleting = current.kind === 'delete'
    const work = deleting
      ? () => recipesService.deleteCategory(category.id)
      : () => recipesService.setCategoryStatus(category.id, false)
    const result = await run(work, current)
    if (result !== true) {
      if (result) dialogError.value = result
      return
    }
    pending.value = null
    if (deleting) {
      say(`${category.name} foi excluída.`)
      removals.value += 1
    } else {
      say(`${category.name} foi inativada.`)
    }
    await reload()
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  return {
    confirmOpen: computed(() => pending.value !== null),
    confirmation,
    confirm,
    cancel,
    explanation,
    closeExplanation: () => (explanation.value = null),
    request,
    busy,
    dialogError,
    notice,
    noticeTone,
    removals,
    /** Notice of something done outside (the form dialog, the suggested categories). */
    announce: say,
  }
}
