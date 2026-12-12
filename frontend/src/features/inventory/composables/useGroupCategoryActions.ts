import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { CATEGORY_GONE_NOTICE, inventoryKeys } from '../constants'
import { INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import { inventoryService } from '../service'
import type { GroupCategory, GroupCategoryAction, GroupDetail } from '../types'
import { categoryNotice } from '../utils'
import type { Confirmation, Explanation } from './useGroupActions'
import { useNotice } from './useNotice'

/** What the confirmation dialog is asking. */
type Pending = { kind: 'deactivate' | 'unlink'; category: GroupCategory }

function explainInUse(group: GroupDetail, category: GroupCategory, body?: string): Explanation {
  const count = category.item_count
  return {
    title: `Não é possível desvincular ${category.name}`,
    body:
      body ??
      (count === 1
        ? `1 insumo do grupo ${group.name} usa esta categoria. Mude a categoria desse insumo e tente novamente.`
        : `${count} insumos do grupo ${group.name} usam esta categoria. Mude a categoria desses insumos e tente novamente.`),
    action: {
      label: 'Ver insumos',
      to: { name: INVENTORY_OVERVIEW_ROUTE_NAME, query: { grupo: group.id, categoria: category.id } },
    },
  }
}

/**
 * Status and link of the categories of a group (Inventory 48 §11.2): one confirmation dialog,
 * one explanation dialog and one notice; the lists are reloaded. Renaming is opened by the view
 * (CategoryFormDialog). Inactivating and reactivating hit the category in every group.
 */
export function useGroupCategoryActions(group: Ref<GroupDetail | undefined>) {
  const queryClient = useQueryClient()
  const { notice, noticeTone, announce } = useNotice()

  const pending = shallowRef<Pending | null>(null)
  const explanation = shallowRef<Explanation | null>(null)
  const dialogError = ref<string | null>(null)
  /** The group no longer exists: the page shows "Grupo não encontrado". */
  const groupGone = ref(false)

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  async function reload(): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
  }

  const confirmation = computed<Confirmation | null>(() => {
    const current = pending.value
    if (!current) return null
    const { category } = current
    if (current.kind === 'deactivate') {
      return {
        title: `Inativar ${category.name}?`,
        body: 'A categoria deixa de aparecer para novos insumos em todos os grupos. Os insumos que já a usam continuam com ela.',
        confirmLabel: 'Inativar',
        tone: 'danger',
      }
    }
    return {
      title: `Desvincular ${category.name}?`,
      body: `A categoria deixa de pertencer ao grupo ${group.value?.name ?? ''}. Ela continua cadastrada e vinculada aos outros grupos, se houver.`,
      confirmLabel: 'Desvincular',
      tone: 'danger',
    }
  })

  /** Returns the message for the open dialog, or null when the error was handled here. */
  async function handleError(error: ApiError, current: Pending | null, category: GroupCategory): Promise<string | null> {
    if (error.code === 'CATEGORY_IN_USE_IN_GROUP' && group.value) {
      // An item took the category after the page loaded: explain with the API text
      pending.value = null
      explanation.value = explainInUse(group.value, category, error.message)
      await reload()
      return null
    }
    if (error.code === 'CATEGORY_NOT_FOUND') {
      pending.value = null
      announce(CATEGORY_GONE_NOTICE)
      await reload()
      return null
    }
    if (error.code === 'GROUP_NOT_FOUND') {
      pending.value = null
      groupGone.value = true
      await reload()
      return null
    }
    if (error.code === 'GROUP_SYSTEM_LOCKED') {
      pending.value = null
      announce(error.message, 'danger')
      await reload()
      return null
    }
    // FORBIDDEN_ROLE, network, 5xx: inside the dialog, or a notice when there is no dialog (reactivate)
    if (current) return error.message
    announce(error.message, 'danger')
    return null
  }

  /** Rename is opened by the view (CategoryFormDialog); the rest is handled here. */
  function request(action: Exclude<GroupCategoryAction, { kind: 'rename' }>, category: GroupCategory): void {
    if (busy.value || !group.value) return
    dialogError.value = null
    switch (action.kind) {
      case 'deactivate':
        pending.value = { kind: 'deactivate', category }
        return
      case 'reactivate':
        // Loses nothing and is undone with one click: no confirmation
        void (async () => {
          try {
            await mutation.mutateAsync(() => inventoryService.setCategoryStatus(category.id, true))
          } catch (error) {
            await handleError(toApiError(error), null, category)
            return
          } finally {
            mutation.reset()
          }
          announce(categoryNotice('reactivated', category.name))
          await reload()
        })()
        return
      case 'unlink':
        if (category.item_count === 0) pending.value = { kind: 'unlink', category }
        else explanation.value = explainInUse(group.value, category)
        return
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    const target = group.value
    if (!current || !target || busy.value) return
    dialogError.value = null
    const { category } = current
    const work =
      current.kind === 'unlink'
        ? () => inventoryService.unlinkCategory(target.id, category.id)
        : () => inventoryService.setCategoryStatus(category.id, false)
    try {
      await mutation.mutateAsync(work)
    } catch (error) {
      const message = await handleError(toApiError(error), current, category)
      if (message) dialogError.value = message
      return
    } finally {
      mutation.reset()
    }
    pending.value = null
    announce(categoryNotice(current.kind === 'unlink' ? 'unlinked' : 'deactivated', category.name))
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
    groupGone,
    /** Notice of something done outside (the dialogs). */
    announce,
  }
}
