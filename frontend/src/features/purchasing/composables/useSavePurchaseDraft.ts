import { useQueryClient } from '@tanstack/vue-query'
import { ref, type Ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import {
  DRAFT_SAVED_NOTICE,
  LIST_GONE_ON_SAVE,
  PURCHASE_DISCARDED_NOTICE,
  PURCHASE_NOT_DRAFT_NOTICE,
  PURCHASE_PLACED_NOTICE,
  purchasingKeys,
} from '../constants'
import { purchaseDraftFormSchema } from '../schemas/purchase-draft-form.schema'
import { PURCHASE_ROUTE_NAME, PURCHASES_LIST_ROUTE_NAME } from '../route'
import { purchaseService } from '../service'
import type { Purchase, PurchaseFeedback, PurchaseDraftValues } from '../types'
import { toCreateBody, toLineErrors, toUpdateBody } from '../utils'
import type { usePurchaseDraftForm } from './usePurchaseDraftForm'

type DraftForm = ReturnType<typeof usePurchaseDraftForm>

const blank = (): PurchaseFeedback => ({ alert: null, stale: false, notFound: false, fields: {} })

/** Turns an API error into what the draft screen shows; always decided by the `code` (api-contract §5.4). */
export function toPurchaseFeedback(error: ReturnType<typeof toApiError>): PurchaseFeedback {
  const feedback = blank()
  switch (error.code) {
    case 'PURCHASE_CHANGED':
      return { ...feedback, stale: true, alert: error.message }
    case 'PURCHASE_NOT_FOUND':
      return { ...feedback, notFound: true }
    case 'PURCHASE_NOT_DRAFT':
      return { ...feedback, alert: PURCHASE_NOT_DRAFT_NOTICE }
    case 'PURCHASE_LIST_NOT_FOUND':
      if ('source_list_id' in error.fields) return { ...feedback, alert: LIST_GONE_ON_SAVE }
      break
    case 'VALIDATION_ERROR':
    case 'ITEM_NOT_FOUND':
    case 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED':
    case 'ITEM_INACTIVE':
    case 'UNIT_NOT_ALLOWED':
    case 'PACKAGE_NOT_FOUND':
    case 'PACKAGE_INACTIVE':
    case 'SUPPLIER_NOT_LINKED':
    case 'SUPPLIER_INACTIVE': {
      const fields = toLineErrors(error.fields)
      if (Object.keys(fields).length > 0) return { ...feedback, fields }
      break
    }
  }
  return { ...feedback, alert: error.message }
}

/** Where the validation issues of the form go: `name`, `description`, `lines.{i}.quantity|measure`. */
export function validate(values: PurchaseDraftValues): Record<string, string> {
  const result = purchaseDraftFormSchema.safeParse(values)
  const fields: Record<string, string> = {}
  if (!result.success) {
    for (const issue of result.error.issues) {
      const path = issue.path.join('.')
      if (!(path in fields)) fields[path] = issue.message
    }
  }
  return fields
}

/**
 * Save, "Fazer compra" and discard of the draft (Purchasing 06 §8.5). The typed data is never lost: a refusal only
 * fills `feedback`. `allowNextLeave` frees the leave guard before the URL changes after the first save.
 */
export function useSavePurchaseDraft(options: {
  purchase: Ref<Purchase | null>
  form: DraftForm
  allowNextLeave: () => void
  announce: (message: string) => void
  /** The list the purchase came from (Purchasing 17): sent on the first POST only; it becomes `null` when the list is gone. */
  sourceListId?: Ref<string | null>
}) {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { form } = options
  const feedback = ref<PurchaseFeedback | null>(null)
  const saving = ref<'save' | 'place' | 'discard' | null>(null)
  let current: Purchase | null = options.purchase.value

  function remember(saved: Purchase): void {
    current = saved
    queryClient.setQueryData(purchasingKeys.purchase(saved.id), saved)
    void queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
  }

  /** Persists what is typed: POST the first time, PATCH after, nothing when nothing changed. null = refused. */
  async function persist(): Promise<Purchase | null> {
    const values = form.snapshot()
    const invalid = validate(values)
    if (Object.keys(invalid).length > 0) {
      feedback.value = { ...blank(), fields: invalid }
      return null
    }
    const saved = options.purchase.value ?? current
    if (saved === null) {
      const created = await purchaseService.createPurchase(toCreateBody(values, options.sourceListId?.value ?? null))
      remember(created)
      form.reseed(created)
      options.allowNextLeave()
      await router.replace({ name: PURCHASE_ROUTE_NAME, params: { purchaseId: created.id } })
      return created
    }
    if (!form.isDirty.value) return saved
    const updated = await purchaseService.updatePurchase(saved.id, toUpdateBody(values, form.baseline.value, saved.updated_at))
    remember(updated)
    form.reseed(updated)
    return updated
  }

  async function run(kind: 'save' | 'place', action: () => Promise<void>): Promise<void> {
    saving.value = kind
    feedback.value = null
    try {
      await action()
    } catch (error) {
      feedback.value = toPurchaseFeedback(toApiError(error))
      // The list of origin is gone: the next save keeps what was typed and goes without the origin (Purchasing 17 D6)
      if (feedback.value.alert === LIST_GONE_ON_SAVE && options.sourceListId) options.sourceListId.value = null
      if (feedback.value.alert === PURCHASE_NOT_DRAFT_NOTICE && current) {
        void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(current.id) })
      }
    } finally {
      saving.value = null
    }
  }

  async function save(): Promise<void> {
    await run('save', async () => {
      const before = options.purchase.value ?? current
      if (await persist()) if (before === null || form.changeCount.value === 0) options.announce(DRAFT_SAVED_NOTICE)
    })
  }

  async function place(): Promise<void> {
    await run('place', async () => {
      const saved = await persist()
      if (!saved) return
      const placed = await purchaseService.confirmPurchase(saved.id, saved.updated_at)
      remember(placed)
      options.announce(PURCHASE_PLACED_NOTICE)
    })
  }

  async function discard(): Promise<void> {
    const saved = options.purchase.value ?? current
    saving.value = 'discard'
    feedback.value = null
    try {
      if (saved) {
        await purchaseService.discardPurchase(saved.id)
        queryClient.removeQueries({ queryKey: purchasingKeys.purchase(saved.id) })
        void queryClient.invalidateQueries({ queryKey: purchasingKeys.all })
      }
      if (saved) options.allowNextLeave() // a draft never saved still asks if something was typed
      await router.push({ name: PURCHASES_LIST_ROUTE_NAME, state: saved ? { notice: PURCHASE_DISCARDED_NOTICE } : {} })
    } catch (error) {
      feedback.value = toPurchaseFeedback(toApiError(error))
    } finally {
      saving.value = null
    }
  }

  /** The server error of a field goes away when the user edits it. */
  function clearField(path: string): void {
    if (feedback.value && path in feedback.value.fields) {
      const { [path]: _gone, ...rest } = feedback.value.fields
      feedback.value = { ...feedback.value, fields: rest }
    }
  }

  return { feedback, saving, save, place, discard, clearField, clearFeedback: () => (feedback.value = null) }
}
