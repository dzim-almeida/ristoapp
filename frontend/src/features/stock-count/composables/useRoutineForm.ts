import { useForm } from '@tanstack/vue-form'

import { routineFormSchema, type RoutineFormOutput } from '../schemas/routine-form.schema'
import type { RoutinePreviewBody } from '../service'
import type { GroupOption, Routine, RoutineFormGroup, RoutineFormValues } from '../types'
import { formatTime } from '../utils'

export const routineFormDefaults = (): RoutineFormValues => ({
  name: '',
  instructions: '',
  defaultResponsibleId: null,
  modality: 'blind',
  frequency: 'weekly',
  weekdays: [],
  monthDay: null,
  startsOn: null,
  scheduledTime: '08:00',
  // A new routine counts every item (Stock-Count 26 D1)
  allItems: true,
  groups: [],
})

/** An active group of GET /groups/options as a row of the routine. */
export const fromGroupOption = (option: GroupOption): RoutineFormGroup => ({
  id: option.id,
  name: option.name,
  itemCount: option.item_count,
  description: option.description,
  isActive: true,
})

/**
 * The values of a saved routine. The routine names its groups only: the count and the description
 * come from the active options; a group missing there became inactive (D8).
 */
export function fromRoutine(routine: Routine, options: GroupOption[]): RoutineFormValues {
  const byId = new Map(options.map((option) => [option.id, option]))
  return {
    name: routine.name,
    instructions: routine.instructions ?? '',
    defaultResponsibleId: routine.default_responsible.id,
    modality: routine.modality,
    frequency: routine.frequency,
    weekdays: routine.weekdays ?? [],
    monthDay: routine.month_day,
    startsOn: routine.frequency === 'biweekly' ? routine.starts_on : null,
    scheduledTime: formatTime(routine.scheduled_time),
    allItems: routine.all_items,
    groups: routine.groups.map((group) => {
      const option = byId.get(group.id)
      return {
        id: group.id,
        name: option?.name ?? group.name,
        itemCount: option?.item_count ?? null,
        description: option?.description ?? null,
        isActive: group.is_active && option !== undefined,
      }
    }),
  }
}

/** The body of the preview, or null while the schedule cannot be read yet (§9.2). */
export function toPreviewBody(values: RoutineFormValues): RoutinePreviewBody | null {
  // All items: the total of today, with no group chosen (Stock-Count 26 §6.1)
  const scope = values.allItems ? { all_items: true } : { group_ids: values.groups.map((group) => group.id) }
  switch (values.frequency) {
    case 'daily':
      return { frequency: 'daily', ...scope }
    case 'weekly':
      return values.weekdays.length > 0 ? { frequency: 'weekly', weekdays: [...values.weekdays].sort((a, b) => a - b), ...scope } : null
    case 'monthly':
      return values.monthDay !== null ? { frequency: 'monthly', month_day: values.monthDay, ...scope } : null
    case 'biweekly':
      return values.startsOn !== null ? { frequency: 'biweekly', starts_on: values.startsOn, ...scope } : null
  }
}

/** The routine form: TanStack Form with the zod schema of §7. */
export function useRoutineForm(onSubmit: (values: RoutineFormOutput) => void | Promise<void>) {
  return useForm({
    defaultValues: routineFormDefaults(),
    // onChange keeps every error current; onSubmit checks again (rules/frontend-architecture §4)
    validators: { onChange: routineFormSchema, onSubmit: routineFormSchema },
    onSubmit: ({ value }) => onSubmit(routineFormSchema.parse(value)),
  })
}
