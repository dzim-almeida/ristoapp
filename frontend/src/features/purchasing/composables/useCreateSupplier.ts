import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { purchasingKeys, SUPPLIER_FORM_FIELD_ORDER } from '../constants'
import { SUPPLIER_EDIT_ROUTE_NAME } from '../route'
import { supplierService } from '../service'
import type { SupplierFeedback, SupplierFormValues } from '../types'
import { toCreatePayload, toFormField } from '../utils'

/** Turns an API error into what the form shows; always decided by the `code` (api-contract §5.4). */
export function toSupplierFeedback(error: ApiError): SupplierFeedback {
  const fields: Record<string, string> = {}
  if (error.code === 'SUPPLIER_ALREADY_EXISTS') fields.name = error.message
  if (error.code === 'VALIDATION_ERROR') {
    for (const [apiField, message] of Object.entries(error.fields)) {
      const key = toFormField(apiField)
      if (key && !fields[key]) fields[key] = message
    }
  }
  const focus = firstInScreenOrder(fields)
  return { alert: focus ? null : error.message, fields, focus }
}

function firstInScreenOrder(fields: Record<string, string>): string | null {
  for (const name of SUPPLIER_FORM_FIELD_ORDER) {
    const key = Object.keys(fields).find((candidate) => candidate === name || candidate.startsWith(`${name}[`))
    if (key) return key
  }
  return null
}

/** Sends the registration and opens the edit screen of the new supplier (Purchasing 02 §8.3, D1). */
export function useCreateSupplier(onCreated?: () => void) {
  const queryClient = useQueryClient()
  const router = useRouter()
  const mutation = useMutation({ mutationFn: (values: SupplierFormValues) => supplierService.createSupplier(toCreatePayload(values)) })

  /** null on success (it navigates); otherwise what to show. */
  async function submit(values: SupplierFormValues): Promise<SupplierFeedback | null> {
    try {
      const supplier = await mutation.mutateAsync(values)
      await queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      onCreated?.()
      await router.push({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: supplier.id }, state: { created: true } })
      return null
    } catch (error) {
      return toSupplierFeedback(toApiError(error))
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
