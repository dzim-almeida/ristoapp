import { useForm, type StandardSchemaV1 } from '@tanstack/vue-form'

import type { ItemFormValues } from '../types'

/** Every item form schema has this type, so the form type does not depend on the screen. */
export type ItemFormSchema = StandardSchemaV1<ItemFormValues, unknown>

export interface ItemFormOptions {
  /** The rules of this screen (registration, edition or base unit change). */
  schema: ItemFormSchema
  defaultValues: ItemFormValues
  onSubmit: (values: ItemFormValues) => void | Promise<void>
  onSubmitInvalid?: () => void
}

/**
 * The item form of a screen (approved addition to Inventory 07 §4): one TanStack Form whose
 * type does not depend on the schema, so the sections (ItemDetailsSection, ItemStockSection,
 * ItemPackagesSection) receive any of the three item forms with the same prop type.
 */
export function useItemForm(options: ItemFormOptions) {
  const validator = options.schema
  return useForm({
    defaultValues: options.defaultValues,
    // onChange keeps every error current; onSubmit checks again (Specs 10 and 11)
    validators: { onChange: validator, onSubmit: validator },
    onSubmit: ({ value }) => options.onSubmit(value),
    onSubmitInvalid: () => options.onSubmitInvalid?.(),
  })
}

export type ItemForm = ReturnType<typeof useItemForm>

/** Field paths of the form errors, in the TanStack notation ("packages[1].factorUnit"). */
export type ItemFieldErrors = Record<string, string>

interface FieldMeta {
  isBlurred: boolean
  errors: unknown[]
}

/**
 * The message a field shows: the server error first (the latest answer); client errors
 * only after leaving the field or trying to submit.
 */
export function fieldMessage(meta: FieldMeta | undefined, serverError: string | undefined, submitted: boolean): string | undefined {
  if (serverError) return serverError
  if (!meta || (!meta.isBlurred && !submitted)) return undefined
  const first = meta.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}
