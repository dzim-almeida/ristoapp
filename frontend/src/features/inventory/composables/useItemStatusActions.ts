import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { inventoryKeys, ITEM_GONE_NOTICE, NOTICE_MS } from '../constants'
import { inventoryService } from '../service'
import type { ItemAction, ItemListEntry } from '../types'

export interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

/**
 * Deactivate and reactivate from the item list (Inventory 05 §10), as useMemberActions:
 * one confirmation dialog, one notice and no optimistic update (the list, the cards and
 * the options are reloaded).
 */
export function useItemStatusActions() {
  const queryClient = useQueryClient()

  const pending = shallowRef<ItemListEntry | null>(null)
  const dialogError = ref<string | null>(null)
  const notice = ref<string | null>(null)
  /** A failed reactivation also uses the notice (no dialog), in the danger tone. */
  const noticeTone = ref<'success' | 'danger'>('success')
  /** Counts the deactivations: the view moves the focus, a composable never touches the DOM. */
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

  const confirmation = computed<Confirmation | null>(() =>
    pending.value
      ? {
          title: `Inativar ${pending.value.name}?`,
          body: 'O insumo sai da lista padrão e não recebe novos lançamentos. O saldo e o histórico são mantidos.',
          confirmLabel: 'Inativar',
          tone: 'danger',
        }
      : null,
  )

  /** What every action shares; returns the message to show, if any. */
  async function handleError(error: ApiError): Promise<string | null> {
    if (error.code === 'ITEM_NOT_FOUND') {
      pending.value = null
      say(ITEM_GONE_NOTICE)
      await reload()
      return null
    }
    // FORBIDDEN_ROLE, network, 5xx: the API message
    return error.message
  }

  async function run(work: () => Promise<unknown>): Promise<string | null | true> {
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      return handleError(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  function request(action: ItemAction, item: ItemListEntry): void {
    if (busy.value) return
    dialogError.value = null
    if (action.kind === 'deactivate') {
      pending.value = item
      return
    }
    // "Declarar perda" is the screen's: it opens the dialog of another feature (Inventory 32 §11.3)
    if (action.kind !== 'reactivate') return
    // Reactivating loses nothing and is undone with one click: no confirmation (D6)
    void (async () => {
      const result = await run(() => inventoryService.setItemStatus(item.id, true))
      if (result === true) {
        say(`${item.name} foi reativado.`)
        await reload()
      } else if (result) {
        say(result, 'danger')
      }
    })()
  }

  async function confirm(): Promise<void> {
    const item = pending.value
    if (!item || busy.value) return
    dialogError.value = null
    const result = await run(() => inventoryService.setItemStatus(item.id, false))
    if (result !== true) {
      dialogError.value = result
      return
    }
    pending.value = null
    say(`${item.name} foi inativado.`)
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
    request,
    busy,
    dialogError,
    notice,
    noticeTone,
    removals,
    /** Success notice brought from another page (Inventory 07 and 08). */
    announce: say,
  }
}
