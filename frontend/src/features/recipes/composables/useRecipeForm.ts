import { useForm, type StandardSchemaV1 } from '@tanstack/vue-form'

import type { RecipeFormValues } from '../types'

export type RecipeFormSchema = StandardSchemaV1<RecipeFormValues, unknown>

export interface RecipeFormOptions {
  schema: RecipeFormSchema
  defaultValues: RecipeFormValues
  onSubmit: (values: RecipeFormValues) => void | Promise<void>
  onSubmitInvalid?: () => void
}

/**
 * The recipe form of the page (as the inventory useItemForm): one TanStack Form whose type does
 * not depend on the schema, so the sections receive it with one prop type.
 */
export function useRecipeForm(options: RecipeFormOptions) {
  return useForm({
    defaultValues: options.defaultValues,
    // onChange keeps every error current; onSubmit checks again (Specs 10 and 11)
    validators: { onChange: options.schema, onSubmit: options.schema },
    onSubmit: ({ value }) => options.onSubmit(value),
    onSubmitInvalid: () => options.onSubmitInvalid?.(),
  })
}

export type RecipeForm = ReturnType<typeof useRecipeForm>

/** Server errors by form field ("name", "items[1]"). */
export type RecipeFieldErrors = Record<string, string>

interface FieldMeta {
  isBlurred: boolean
  errors: unknown[]
}

/** The server error first; client errors only after leaving the field or a submit try. */
export function fieldMessage(meta: FieldMeta | undefined, serverError: string | undefined, submitted: boolean): string | undefined {
  if (serverError) return serverError
  if (!meta || (!meta.isBlurred && !submitted)) return undefined
  const first = meta.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}
