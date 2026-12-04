// Values, validation and body of the routine form (Stock-Count 09 §7). The rules by frequency are
// the backend's: weekly takes days, monthly the day of the month, the others neither.
import { z } from 'zod'

import { ROUTINE_GROUPS_MAX, ROUTINE_NAME_MAX, TEXT_MAX } from '../constants'
import { frequencySchema, modalitySchema } from './common.schema'

/** A group of the routine, with what its row shows. */
export const routineFormGroupSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  /** null for a group that became inactive: GET /groups/options lists only the active ones. */
  itemCount: z.number().int().nullable(),
  description: z.string().nullable(),
  isActive: z.boolean(),
})

export const NO_GROUP_MESSAGE = 'Escolha ao menos 1 grupo, ou conte todos os insumos.'

export const routineFormSchema = z
  .object({
    name: z
      .string()
      .trim()
      .min(1, 'Informe o nome da rotina.')
      .min(2, 'O nome precisa ter ao menos 2 caracteres.')
      .max(ROUTINE_NAME_MAX, `O nome pode ter até ${ROUTINE_NAME_MAX} caracteres.`),
    instructions: z.string().max(TEXT_MAX, `As instruções podem ter até ${TEXT_MAX} caracteres.`),
    defaultResponsibleId: z.uuid('Escolha o responsável padrão.').nullable().refine((id) => id !== null, 'Escolha o responsável padrão.'),
    modality: modalitySchema,
    frequency: frequencySchema,
    weekdays: z.array(z.number().int().min(1).max(7)),
    monthDay: z.number().int().min(1).max(31).nullable(),
    startsOn: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).nullable(),
    scheduledTime: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/, 'Informe o horário previsto.'),
    /** "Todos os insumos" (decision 136): the groups are kept in the form but not sent (D2). */
    allItems: z.boolean(),
    groups: z.array(routineFormGroupSchema),
  })
  .superRefine((values, ctx) => {
    const issue = (path: string, message: string) => ctx.addIssue({ code: 'custom', path: [path], message })
    if (values.frequency === 'weekly' && values.weekdays.length === 0) issue('weekdays', 'Escolha ao menos um dia da semana.')
    if (values.frequency !== 'weekly' && values.weekdays.length > 0) {
      issue('weekdays', `A frequência ${values.frequency === 'daily' ? 'diária' : values.frequency === 'monthly' ? 'mensal' : 'quinzenal'} não usa dias da semana.`)
    }
    if (values.frequency === 'monthly' && values.monthDay === null) issue('monthDay', 'Escolha o dia do mês.')
    if (values.frequency === 'biweekly' && values.startsOn === null) issue('startsOn', 'Escolha a data de início.')
    // The groups rules hold only for a routine of groups (Stock-Count 26 §6.1)
    if (values.allItems) return
    const groups = values.groups
    if (groups.length > ROUTINE_GROUPS_MAX) issue('groups', `A rotina pode ter até ${ROUTINE_GROUPS_MAX} grupos.`)
    else if (new Set(groups.map((group) => group.id)).size !== groups.length) issue('groups', 'Há grupos repetidos na rotina.')
    // The server asks for at least one ACTIVE group (ROUTINE_NO_ACTIVE_GROUPS, D8)
    else if (!groups.some((group) => group.isActive)) issue('groups', NO_GROUP_MESSAGE)
  })

export type RoutineFormOutput = z.output<typeof routineFormSchema>

export interface RoutineBody {
  name: string
  instructions: string | null
  default_responsible_id: string
  modality: 'blind' | 'open'
  frequency: RoutineFormOutput['frequency']
  weekdays: number[] | null
  month_day: number | null
  scheduled_time: string
  all_items: boolean
  /** Only on a routine of groups: a routine of all items sends none. */
  group_ids?: string[]
  /** Only the biweekly anchor; the others start today in the routine's time zone. */
  starts_on?: string
}

/** The body of POST /routines: only the fields of the chosen frequency (§7) and of the chosen scope. */
export function toRoutineBody(values: RoutineFormOutput): RoutineBody {
  return {
    name: values.name,
    instructions: values.instructions.trim() || null,
    default_responsible_id: values.defaultResponsibleId!,
    modality: values.modality,
    frequency: values.frequency,
    weekdays: values.frequency === 'weekly' ? [...values.weekdays].sort((a, b) => a - b) : null,
    month_day: values.frequency === 'monthly' ? values.monthDay : null,
    scheduled_time: values.scheduledTime,
    ...(values.allItems ? { all_items: true } : { all_items: false, group_ids: values.groups.map((group) => group.id) }),
    ...(values.frequency === 'biweekly' && values.startsOn ? { starts_on: values.startsOn } : {}),
  }
}
