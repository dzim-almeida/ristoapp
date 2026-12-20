import { useQueryClient } from '@tanstack/vue-query'
import { nextTick, ref, type Ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import {
  PURCHASE_LIST_DELETED_NOTICE,
  PURCHASE_LIST_FORM_FIELD_ORDER,
  PURCHASE_LIST_GONE_NOTICE,
  PURCHASE_LIST_SAVED_NOTICE,
  PURCHASE_LIST_UPDATED_NOTICE,
  purchasingKeys,
} from '../constants'
import { purchaseListFormSchema } from '../schemas/purchase-list-form.schema'
import { PURCHASE_LIST_ROUTE_NAME, PURCHASE_LISTS_ROUTE_NAME } from '../route'
import { purchaseService } from '../service'
import type { PurchaseListFeedback, PurchaseListFormValues } from '../types'
import { toCreateListBody, toListErrors, toUpdateListBody } from '../utils'

const blank = (): PurchaseListFeedback => ({ alert: null, stale: false, notFound: false, limit: false, fields: {} })

/** Where the validation issues of the form go: `name`, `description`, `weekdays`, `monthDay`, `startsOn`, `items`. */
export function validateList(values: PurchaseListFormValues): Record<string, string> {
  const result = purchaseListFormSchema.safeParse(values)
  const fields: Record<string, string> = {}
  if (!result.success) {
    for (const issue of result.error.issues) {
      const path = issue.path.join('.')
      if (!(path in fields)) fields[path] = issue.message
    }
  }
  return fields
}

/** Takes the focus to the first field with an error, in the order of the screen (`data-field` marks each one). */
export async function focusFirstError(fields: Record<string, string>): Promise<void> {
  const first = PURCHASE_LIST_FORM_FIELD_ORDER.find((field) => field in fields)
  if (!first) return
  await nextTick()
  document.querySelector<HTMLElement>(`[data-field="${first}"] :is(input, textarea, button)`)?.focus()
}

/**
 * Save and delete of the purchase list (Purchasing 16 §8.5). The typed data is never lost: a refusal only fills `feedback`.
 * `allowNextLeave` frees the leave guard before the route changes.
 */
export function useSavePurchaseList(options: { listId: Ref<string | undefined>; allowNextLeave: () => void }) {
  const router = useRouter()
  const queryClient = useQueryClient()
  const feedback = ref<PurchaseListFeedback | null>(null)
  const saving = ref(false)
  const deleting = ref(false)
  const deleteError = ref<string | null>(null)

  function leaveTo(name: typeof PURCHASE_LIST_ROUTE_NAME | typeof PURCHASE_LISTS_ROUTE_NAME, notice: string, listId?: string) {
    options.allowNextLeave()
    return router.replace({ name, ...(listId ? { params: { listId } } : {}), state: { notice } })
  }

  function forget(listId: string): void {
    queryClient.removeQueries({ queryKey: purchasingKeys.purchaseList(listId) })
    void queryClient.invalidateQueries({ queryKey: purchasingKeys.all })
  }

  async function save(values: PurchaseListFormValues, baseline: PurchaseListFormValues, expectedUpdatedAt: string | null): Promise<void> {
    const invalid = validateList(values)
    if (Object.keys(invalid).length > 0) {
      feedback.value = { ...blank(), fields: invalid }
      void focusFirstError(invalid)
      return
    }
    // An edit without the token of the list never falls back to a create (it would duplicate the list)
    if (options.listId.value !== undefined && expectedUpdatedAt === null) return
    saving.value = true
    feedback.value = null
    const sentItemIds = values.items.map((each) => each.item.id)
    try {
      const id = options.listId.value
      const saved =
        id === undefined || expectedUpdatedAt === null
          ? await purchaseService.createPurchaseList(toCreateListBody(values))
          : await purchaseService.updatePurchaseList(id, toUpdateListBody(values, baseline, expectedUpdatedAt))
      queryClient.setQueryData(purchasingKeys.purchaseList(saved.id), saved)
      void queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      await leaveTo(PURCHASE_LIST_ROUTE_NAME, id === undefined ? PURCHASE_LIST_SAVED_NOTICE : PURCHASE_LIST_UPDATED_NOTICE, saved.id)
    } catch (error) {
      const found = toListErrors(toApiError(error), sentItemIds)
      if (found.notFound && options.listId.value) {
        forget(options.listId.value)
        await leaveTo(PURCHASE_LISTS_ROUTE_NAME, PURCHASE_LIST_GONE_NOTICE)
        return
      }
      feedback.value = found
      void focusFirstError(found.fields)
    } finally {
      saving.value = false
    }
  }

  async function remove(): Promise<boolean> {
    const id = options.listId.value
    if (id === undefined) return false
    deleting.value = true
    deleteError.value = null
    try {
      let notice = PURCHASE_LIST_DELETED_NOTICE
      try {
        await purchaseService.deletePurchaseList(id)
      } catch (error) {
        if (toApiError(error).code !== 'PURCHASE_LIST_NOT_FOUND') throw error
        notice = PURCHASE_LIST_GONE_NOTICE
      }
      forget(id)
      await leaveTo(PURCHASE_LISTS_ROUTE_NAME, notice)
      return true
    } catch (error) {
      deleteError.value = toApiError(error).message
      return false
    } finally {
      deleting.value = false
    }
  }

  /** The server error of a field goes away when the user edits it. */
  function clearField(path: string): void {
    if (feedback.value && path in feedback.value.fields) {
      const { [path]: _gone, ...rest } = feedback.value.fields
      feedback.value = { ...feedback.value, fields: rest }
    }
  }

  return { feedback, saving, deleting, deleteError, save, remove, clearField, clearFeedback: () => (feedback.value = null) }
}
