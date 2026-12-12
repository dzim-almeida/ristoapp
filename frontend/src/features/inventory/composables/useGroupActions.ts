import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { GROUP_GONE_NOTICE, inventoryKeys } from '../constants'
import { INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import { inventoryService } from '../service'
import type { Group, GroupAction } from '../types'
import { groupNotice } from '../utils'
import { useNotice } from './useNotice'

export interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

/** A group that cannot be deleted: only an explanation, with a way to the items (D14). */
export interface Explanation {
  title: string
  body: string
  /** Label and target of the secondary button. */
  action: { label: string; to: RouteLocationRaw }
}

function deleteBody(categoryCount: number): string {
  if (categoryCount === 0) return 'O grupo será excluído. Esta ação não pode ser desfeita.'
  const linked =
    categoryCount === 1 ? 'a 1 categoria vinculada deixa' : `as ${categoryCount} categorias vinculadas deixam`
  return `O grupo será excluído e ${linked} de pertencer a ele. As categorias continuam cadastradas. Esta ação não pode ser desfeita.`
}

function explainInUse(group: Group, body?: string): Explanation {
  const count = group.item_count
  return {
    title: `Não é possível excluir ${group.name}`,
    body:
      body ??
      (count === 1
        ? 'Este grupo tem 1 insumo. Mova o insumo para outro grupo e tente novamente.'
        : `Este grupo tem ${count} insumos. Mova os insumos para outro grupo e tente novamente.`),
    action: { label: 'Ver insumos do grupo', to: { name: INVENTORY_OVERVIEW_ROUTE_NAME, query: { grupo: group.id } } },
  }
}

/**
 * Deleting a group (Inventory 48 §11.1), as useMemberActions: one confirmation dialog, one
 * explanation dialog and one notice; the lists are reloaded. Renaming is opened by the view.
 */
export function useGroupActions() {
  const queryClient = useQueryClient()
  const { notice, noticeTone, announce } = useNotice()

  const pending = shallowRef<Group | null>(null)
  const explanation = shallowRef<Explanation | null>(null)
  const dialogError = ref<string | null>(null)
  /** Counts the deletions: the view moves the focus to the table title. */
  const removals = ref(0)

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  async function reload(): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
  }

  const confirmation = computed<Confirmation | null>(() => {
    const group = pending.value
    if (!group) return null
    return {
      title: `Excluir ${group.name}?`,
      body: deleteBody(group.category_count),
      confirmLabel: 'Excluir',
      tone: 'danger',
    }
  })

  /** Returns the message for the open dialog, or null when the error was handled here. */
  async function handleError(error: ApiError, group: Group): Promise<string | null> {
    if (error.code === 'GROUP_IN_USE') {
      // An item was moved in after the list loaded: explain with the API text
      pending.value = null
      explanation.value = explainInUse(group, error.message)
      await reload()
      return null
    }
    if (error.code === 'GROUP_NOT_FOUND') {
      pending.value = null
      announce(GROUP_GONE_NOTICE)
      await reload()
      return null
    }
    if (error.code === 'GROUP_SYSTEM_LOCKED') {
      pending.value = null
      announce(error.message, 'danger')
      await reload()
      return null
    }
    // FORBIDDEN_ROLE, network, 5xx
    return error.message
  }

  /** Rename is opened by the view (GroupFormDialog); only "delete" is handled here. */
  function request(action: Exclude<GroupAction, { kind: 'rename' }>, group: Group): void {
    if (busy.value || action.kind !== 'delete') return
    dialogError.value = null
    if (group.item_count === 0) pending.value = group
    else explanation.value = explainInUse(group)
  }

  async function confirm(): Promise<void> {
    const group = pending.value
    if (!group || busy.value) return
    dialogError.value = null
    try {
      await mutation.mutateAsync(() => inventoryService.deleteGroup(group.id))
    } catch (error) {
      const message = await handleError(toApiError(error), group)
      if (message) dialogError.value = message
      return
    } finally {
      mutation.reset()
    }
    pending.value = null
    announce(groupNotice('deleted', group.name))
    removals.value += 1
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
    /** Notice of something done outside (the form dialog). */
    announce,
  }
}
