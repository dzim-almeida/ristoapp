import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { purchasingKeys, SUPPLIER_FORM_FIELD_ORDER } from '../constants'
import { supplierService } from '../service'
import type { ItemsBlockIndex, SaveFeedback, Supplier, SupplierEditValues, SupplierItemsBlock } from '../types'
import { buildUpdatePayload, toFormField, toItemErrors } from '../utils'

function firstInScreenOrder(fields: Record<string, string>): string | null {
  for (const name of [...SUPPLIER_FORM_FIELD_ORDER, 'is_active']) {
    const key = Object.keys(fields).find((candidate) => candidate === name || candidate.startsWith(`${name}[`))
    if (key) return key
  }
  return null
}

/** Turns an API error into what the edit form shows; always decided by the `code` (api-contract §5.4). */
export function toSaveFeedback(error: ApiError, index?: ItemsBlockIndex): SaveFeedback {
  const feedback: SaveFeedback = { alert: null, fields: {}, stale: false, notFound: false, focus: null, itemErrors: {} }
  switch (error.code) {
    case 'SUPPLIER_CHANGED':
    case 'VENDOR_NOT_FOUND':
      // The snapshot is old: reloading is the only safe way (D6)
      return { ...feedback, stale: true, alert: error.message }
    case 'SUPPLIER_NOT_FOUND':
      return { ...feedback, notFound: true }
    case 'SUPPLIER_ALREADY_EXISTS':
      feedback.fields.name = error.message
      break
    case 'SUPPLIER_INACTIVE':
      // field=is_active: the save inactivates and links together (Purchasing 04 shows it by the Situação)
      if (error.fields.is_active !== undefined) feedback.fields.is_active = error.message
      break
    case 'VALIDATION_ERROR':
      for (const [apiField, message] of Object.entries(error.fields)) {
        const key = apiField === 'is_active' ? 'is_active' : toFormField(apiField)
        if (key && !feedback.fields[key]) feedback.fields[key] = message
      }
      break
  }
  // The errors of the items block belong to the row of the item; nothing was saved and the diff stays (§8.7)
  if (index) feedback.itemErrors = toItemErrors(error.fields, index)
  feedback.focus = firstInScreenOrder(feedback.fields)
  if (!feedback.focus && Object.keys(feedback.itemErrors).length === 0) feedback.alert = error.message
  return feedback
}

/** The single save of the edit form (Purchasing 03 §8.6): one PATCH, all or nothing. */
export function useSaveSupplier(supplierId: Ref<string>) {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (variables: { payload: ReturnType<typeof buildUpdatePayload> }) =>
      supplierService.updateSupplier(supplierId.value, variables.payload),
  })

  /** null on success (the caller reseeds with the result); otherwise what to show. The typed data is never lost. */
  async function save(
    values: SupplierEditValues,
    baseline: SupplierEditValues,
    expectedUpdatedAt: string,
    items?: SupplierItemsBlock,
    index?: ItemsBlockIndex,
  ): Promise<{ feedback: SaveFeedback | null; supplier: Supplier | null }> {
    try {
      const supplier = await mutation.mutateAsync({ payload: buildUpdatePayload(baseline, values, expectedUpdatedAt, items) })
      queryClient.setQueryData(purchasingKeys.supplier(supplierId.value), supplier)
      await queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      // The links on screen are a cached snapshot: refetch them before the form reseeds and clears the pending
      // changes, or the table would fall back to the state before the save (links and unlinks vanish)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: purchasingKeys.supplierItemsOf(supplierId.value) }),
        queryClient.invalidateQueries({ queryKey: purchasingKeys.itemOptionsOf(supplierId.value) }),
      ])
      return { feedback: null, supplier }
    } catch (error) {
      return { feedback: toSaveFeedback(toApiError(error), index), supplier: null }
    }
  }

  return { save, isPending: computed(() => mutation.isPending.value) }
}
