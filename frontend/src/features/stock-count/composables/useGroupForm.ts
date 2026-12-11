import { useForm } from '@tanstack/vue-form'

import { groupFormSchema, type GroupFormOutput } from '../schemas/group-form.schema'
import type { Group, GroupFormValues, GroupItem, ItemOption } from '../types'

export const groupFormDefaults = (): GroupFormValues => ({ name: '', description: '', items: [] })

/** An item of the group detail as a row of the ordered list. */
export const fromGroupItem = (item: GroupItem) => ({ id: item.item_id, name: item.name, category: item.category, unit: item.unit, isActive: item.is_active })

/** An item of the search as a row of the ordered list (the search brings only active items). */
export const fromItemOption = (item: ItemOption) => ({ id: item.id, name: item.name, category: item.category.name, unit: item.unit, isActive: true })

/** The values of a saved group, in its order. */
export const fromGroup = (group: Group): GroupFormValues => ({
  name: group.name,
  description: group.description ?? '',
  items: [...group.items].sort((a, b) => a.position - b.position).map(fromGroupItem),
})

/** The group form: TanStack Form with the zod schema of §7. */
export function useGroupForm(onSubmit: (values: GroupFormOutput) => void | Promise<void>) {
  return useForm({
    defaultValues: groupFormDefaults(),
    // onChange keeps every error current; onSubmit checks again (rules/frontend-architecture §4)
    validators: { onChange: groupFormSchema, onSubmit: groupFormSchema },
    onSubmit: ({ value }) => onSubmit(groupFormSchema.parse(value)),
  })
}
