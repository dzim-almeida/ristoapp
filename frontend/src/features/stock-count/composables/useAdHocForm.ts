import { useForm } from '@tanstack/vue-form'

import { adHocFormSchema, toSelectionBody, type AdHocFormOutput, type SelectionBody } from '../schemas/ad-hoc-form.schema'
import type { AdHocFormValues } from '../types'

/** The admin counts by default; the stockist sends no responsible (the server uses the caller, D4). */
export const adHocFormDefaults = (responsibleId: string | null): AdHocFormValues => ({
  scope: 'all', // F15: the whole stock, as a routine of all items; a group is a choice
  categoryIds: [],
  groupIds: [],
  itemIds: [],
  responsibleId,
  modality: 'blind',
  instructions: '',
})

/** The selection of the open tab, or null while it is empty (no preview to ask). */
export function selectionOf(values: AdHocFormValues): SelectionBody | null {
  const body = toSelectionBody(values)
  const chosen = body.category_ids ?? body.group_ids ?? body.item_ids
  return chosen !== undefined && chosen.length === 0 ? null : body
}

/**
 * The ad hoc form: TanStack Form with the zod schema of §7. The lists of the other tabs are kept
 * while the user switches (case 32); only the list of the open tab is checked and sent.
 */
export function useAdHocForm(responsibleId: string | null, onSubmit: (values: AdHocFormOutput) => void | Promise<void>) {
  const onlyOpenTab = (values: AdHocFormValues): AdHocFormValues => ({
    ...values,
    categoryIds: values.scope === 'categories' ? values.categoryIds : [],
    groupIds: values.scope === 'groups' ? values.groupIds : [],
    itemIds: values.scope === 'items' ? values.itemIds : [],
  })
  const validate = ({ value }: { value: AdHocFormValues }) => {
    const result = adHocFormSchema.safeParse(onlyOpenTab(value))
    if (result.success) return undefined
    return { fields: Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message])) }
  }
  return useForm({
    defaultValues: adHocFormDefaults(responsibleId),
    validators: { onChange: validate, onSubmit: validate },
    onSubmit: ({ value }) => onSubmit(adHocFormSchema.parse(onlyOpenTab(value))),
  })
}
