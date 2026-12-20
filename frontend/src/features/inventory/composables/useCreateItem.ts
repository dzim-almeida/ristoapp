import { useMutation, useQueryClient, type QueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError, type ApiError } from '@/shared/api/errors'

import { inventoryKeys, ITEM_FORM_FIELD_ORDER } from '../constants'
import { toCreateItemPayload, toSuppliersPayload } from '../schemas/item-form.schema'
import { inventoryService } from '../service'
import type { Item, ItemFormValues, NewItemSupplier } from '../types'
import type { ItemFieldErrors } from './useItemForm'

/** What the form shows after a failed request; the form only displays it (as Team 05). */
export interface ItemFeedback {
  /** General message above the form (network, 5xx...); null when it is about fields. */
  alert: string | null
  /** Errors by form field path ("name", "packages[1].factorUnit"). */
  fields: ItemFieldErrors
  /** First field with an error, in screen order. */
  focus: string | null
}

const TOP_LEVEL: Record<string, string> = {
  name: 'name',
  sku: 'sku',
  description: 'description',
  group_id: 'groupId',
  category_id: 'categoryId',
  unit: 'unit',
  'initial_stock.quantity': 'initialQuantity',
  'initial_stock.unit': 'initialUnit',
  'initial_stock.package_index': 'initialUnit',
  initial_stock: 'initialUnit',
  initial_cost: 'initialCost',
  'initial_cost.total_value': 'initialCost',
  'initial_cost.unit_price': 'initialCost',
  min_stock: 'minStock',
  max_stock: 'maxStock',
  packages: 'packages',
  suppliers: 'suppliers',
  is_resale: 'isResale',
}

const PACKAGE_FIELDS: Record<string, string> = {
  name: 'name',
  'factor.quantity': 'factorQuantity',
  'factor.unit': 'factorUnit',
}

/** API field ("packages.1.factor.unit") → form field ("packages[1].factorUnit") (Inventory 07 §10.2). */
export function toFormField(apiField: string): string | null {
  const supplierField = /^suppliers\.(\d+)\.(supplier_id|price)$/.exec(apiField)
  if (supplierField) return `suppliers[${supplierField[1]}].${supplierField[2] === 'price' ? 'price' : 'supplierId'}`
  const packageField = /^packages\.(\d+)\.(.+)$/.exec(apiField)
  if (packageField) {
    const name = PACKAGE_FIELDS[packageField[2]!]
    return name ? `packages[${packageField[1]}].${name}` : 'packages'
  }
  return TOP_LEVEL[apiField] ?? null
}

/** Position of a form field in the screen order (packages last, by row). */
function screenOrder(field: string): number {
  const top = field.startsWith('packages') ? 'packages' : field.startsWith('suppliers') ? 'suppliers' : field
  const index = ITEM_FORM_FIELD_ORDER.indexOf(top as (typeof ITEM_FORM_FIELD_ORDER)[number])
  const row = /^(?:packages|suppliers)\[(\d+)\]/.exec(field)
  return index * 1000 + (row ? Number(row[1]) + 1 : 0)
}

export function toFeedback(error: ApiError): ItemFeedback {
  const fields: ItemFieldErrors = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const field = toFormField(apiField)
    if (field && message) fields[field] = message
  }
  const focus = Object.keys(fields).sort((a, b) => screenOrder(a) - screenOrder(b))[0] ?? null
  return { alert: focus ? null : error.message, fields, focus }
}

/** A refusal about the group or the category means the choices changed meanwhile: reload them (Inventory 49 §8.2). */
export function reloadChoices(queryClient: QueryClient, code: string): void {
  if (code === 'GROUP_NOT_FOUND') {
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.groupOptions })
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.groupFilterOptions })
  } else if (code === 'CATEGORY_NOT_IN_GROUP' || code === 'CATEGORY_NOT_FOUND' || code === 'CATEGORY_INACTIVE') {
    // The category choices are the group's detail
    void queryClient.invalidateQueries({ queryKey: ['inventory', 'group'] })
  }
}

/** Sends the registration (Inventory 07 §10). */
export function useCreateItem() {
  const queryClient = useQueryClient()
  const router = useRouter()
  const auth = useAuthStore()

  const mutation = useMutation({
    mutationFn: ({ values, suppliers }: { values: ItemFormValues; suppliers: NewItemSupplier[] }) =>
      inventoryService.createItem({ ...toCreateItemPayload(values), ...(suppliers.length ? { suppliers: toSuppliersPayload(suppliers) } : {}) }),
    gcTime: 0,
  })

  /** The role was lost meanwhile: a fresh session tells, and the guard shows access denied. */
  async function lostTheRole(): Promise<boolean> {
    try {
      await auth.refresh()
    } catch {
      return true // the session dropped: the auth guard goes to the login
    }
    if (auth.hasRole('admin', 'stockist')) return false
    await router.replace({ name: 'forbidden' })
    return true
  }

  /** The created item, or what to show; null when the session moved elsewhere. */
  async function submit(
    values: ItemFormValues,
    suppliers: NewItemSupplier[] = [],
  ): Promise<{ item: Item } | { feedback: ItemFeedback } | null> {
    try {
      const item = await mutation.mutateAsync({ values, suppliers })
      // refetchType none: the lists refetch when the overview mounts again (§9.7)
      void queryClient.invalidateQueries({ queryKey: inventoryKeys.all, refetchType: 'none' })
      return { item }
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'FORBIDDEN_ROLE' && (await lostTheRole())) return null
      reloadChoices(queryClient, apiError.code)
      return { feedback: toFeedback(apiError) }
    } finally {
      mutation.reset()
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
