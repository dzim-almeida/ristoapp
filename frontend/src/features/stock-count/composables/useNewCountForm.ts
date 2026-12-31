import { useForm } from '@tanstack/vue-form'

import { newCountFormSchema, toSelectionBody, type NewCountFormOutput, type SelectionBody } from '../schemas/new-count-form.schema'
import type { NewCountFormValues } from '../types'

/** The admin counts by default; the stockist sends no responsible (the server uses the caller, D4). */
export const newCountFormDefaults = (responsibleId: string | null): NewCountFormValues => ({
  name: '',
  scope: 'all', // F15: the whole stock; a group of items is a choice
  itemGroupIds: [],
  itemIds: [],
  responsibleId,
  cardResponsibles: {},
  modality: 'blind',
  instructions: '',
})

/** What the leave warning watches (Stock-Count 66): the name, the selection and who counts. */
export function newCountChanged(values: NewCountFormValues, defaults: NewCountFormValues): boolean {
  const watched = (form: NewCountFormValues) => JSON.stringify([form.name, form.scope, form.itemGroupIds, form.itemIds, form.responsibleId, form.cardResponsibles])
  return watched(values) !== watched(defaults)
}

/** The selection of the open tab, or null while it is empty (no preview to ask). */
export function selectionOf(values: NewCountFormValues): SelectionBody | null {
  const body = toSelectionBody(values)
  const chosen = body.item_group_ids ?? body.item_ids
  return chosen !== undefined && chosen.length === 0 ? null : body
}

/**
 * The new count form: TanStack Form with the zod schema (Stock-Count 55 §6.1). The lists of the
 * other tab are kept while the user switches (case 32); only the list of the open scope is checked and sent.
 * `cardResponsibles` keeps only the cards the admin changed: the others follow the count's responsible (D2).
 */
export function useNewCountForm(responsibleId: string | null, onSubmit: (values: NewCountFormOutput) => void | Promise<void>) {
  const onlyOpenScope = (values: NewCountFormValues): NewCountFormValues => ({
    ...values,
    itemGroupIds: values.scope === 'item_groups' ? values.itemGroupIds : [],
    itemIds: values.scope === 'items' ? values.itemIds : [],
  })
  const validate = ({ value }: { value: NewCountFormValues }) => {
    const result = newCountFormSchema.safeParse(onlyOpenScope(value))
    if (result.success) return undefined
    return { fields: Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message])) }
  }
  return useForm({
    defaultValues: newCountFormDefaults(responsibleId),
    validators: { onChange: validate, onSubmit: validate },
    onSubmit: ({ value }) => onSubmit(newCountFormSchema.parse(onlyOpenScope(value))),
  })
}
