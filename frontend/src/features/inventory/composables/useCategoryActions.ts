import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { CATEGORY_GONE_NOTICE, inventoryKeys, NOTICE_MS } from '../constants'
import { inventoryService } from '../service'
import type { Category, CategoryAction } from '../types'

/** What the confirmation dialog is asking. */
type Pending =
  | { kind: 'deactivate'; category: Category }
  | { kind: 'delete'; category: Category }
  /** Deleting an active category with items: explain and offer to deactivate (§10.2). */
  | { kind: 'explain'; category: Category; body: string }

export interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

/** An inactive category with items: nothing to offer, only an explanation. */
export interface Explanation {
  title: string
  body: string
}

const IN_USE_BODY = 'Categorias com insumos vinculados não podem ser excluídas. Inative-a para que não apareça em novos cadastros.'
const IN_USE_INACTIVE_BODY =
  'Categorias com insumos vinculados não podem ser excluídas. Ela já está inativa e não aparece em novos cadastros.'

function inUseTitle(category: Category): string {
  if (category.item_count === 0) return `${category.name} tem insumos vinculados`
  const noun = category.item_count === 1 ? 'insumo' : 'insumos'
  return `${category.name} tem ${category.item_count} ${noun}`
}

/**
 * Status and deletion of the categories (Inventory 06 §10), as useMemberActions: one
 * confirmation dialog, one explanation dialog and one notice; the lists are reloaded.
 */
export function useCategoryActions() {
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
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
  }

  const confirmation = computed<Confirmation | null>(() => {
    const current = pending.value
    if (!current) return null
    const { category } = current
    switch (current.kind) {
      case 'deactivate':
        return {
          title: `Inativar ${category.name}?`,
          body: 'A categoria deixa de aparecer para novos insumos. Os insumos que já a usam continuam com ela.',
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
        return { title: inUseTitle(category), body: current.body, confirmLabel: 'Inativar categoria', tone: 'neutral' }
    }
    return null
  })

  /** Shared handling; returns the message for the open dialog, or null when handled. */
  async function handleError(error: ApiError, current: Pending | null): Promise<string | null> {
    if (error.code === 'CATEGORY_NOT_FOUND') {
      pending.value = null
      say(CATEGORY_GONE_NOTICE)
      await reload()
      return null
    }
    if (error.code === 'CATEGORY_IN_USE' && current?.kind === 'delete') {
      // An item was linked after the list loaded: explain with the API text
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

  /** Rename is opened by the view (CategoryFormDialog); the rest is handled here. */
  function request(action: Exclude<CategoryAction, { kind: 'rename' }>, category: Category): void {
    if (busy.value) return
    dialogError.value = null
    switch (action.kind) {
      case 'deactivate':
        pending.value = { kind: 'deactivate', category }
        return
      case 'reactivate':
        // Loses nothing and is undone with one click: no confirmation
        void (async () => {
          const result = await run(() => inventoryService.setCategoryStatus(category.id, true), null)
          if (result === true) {
            say(`${category.name} foi reativada.`)
            await reload()
          } else if (result) {
            say(result, 'danger')
          }
        })()
        return
      case 'delete':
        if (category.item_count === 0) pending.value = { kind: 'delete', category }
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
      ? () => inventoryService.deleteCategory(category.id)
      : () => inventoryService.setCategoryStatus(category.id, false)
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
