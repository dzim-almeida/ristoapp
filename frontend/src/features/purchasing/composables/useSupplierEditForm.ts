import { useForm } from '@tanstack/vue-form'
import { computed, ref } from 'vue'

import { supplierEditSchema } from '../schemas/supplier-form.schema'
import type { ItemsBlockIndex, Supplier, SupplierEditValues, SupplierItemsBlock } from '../types'
import { cloneEditValues, countChanges, toEditValues, toItemsBlock } from '../utils'
import { usePendingItemChanges } from './usePendingItemChanges'

export interface EditSubmission {
  values: SupplierEditValues
  baseline: SupplierEditValues
  items: SupplierItemsBlock | undefined
  index: ItemsBlockIndex
}

/**
 * The form of the edit page (Purchasing 03 §8.5). `baseline` is the last saved state; "dirty" is
 * `countChanges > 0` over the normalized values, not the library's isDirty (D4).
 */
export function useSupplierEditForm(
  supplier: Supplier,
  onSubmit: (submission: EditSubmission) => Promise<void> | void,
  onSubmitInvalid?: () => void,
) {
  const baseline = ref<SupplierEditValues>(toEditValues(supplier))
  const pending = usePendingItemChanges()

  const form = useForm({
    defaultValues: cloneEditValues(baseline.value),
    // onChange keeps every error current; never onBlur on the form (frontend rule §4)
    validators: { onChange: supplierEditSchema, onSubmit: supplierEditSchema },
    onSubmit: ({ value }) => {
      const { block, index } = toItemsBlock(pending.changes.value)
      return onSubmit({ values: value, baseline: baseline.value, items: block, index })
    },
    onSubmitInvalid: () => onSubmitInvalid?.(),
  })

  const values = form.useStore((state) => state.values)
  const submissionAttempts = form.useStore((state) => state.submissionAttempts)
  const changeCount = computed(() => countChanges(baseline.value, values.value, pending.operations.value))
  const isDirty = computed(() => changeCount.value > 0)

  /** After a save or a reload: the new state becomes the baseline and the form. */
  function reseed(next: Supplier): void {
    baseline.value = toEditValues(next)
    pending.clear()
    form.reset(cloneEditValues(baseline.value))
  }

  function discard(): void {
    pending.clear()
    form.reset(cloneEditValues(baseline.value))
  }

  return { form, values, baseline, pending, submissionAttempts, changeCount, isDirty, reseed, discard }
}
