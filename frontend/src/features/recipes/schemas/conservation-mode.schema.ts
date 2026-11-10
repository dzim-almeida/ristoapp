// Conservation modes as they reach the screens and their form (Inventory 16 §5, Tech-spec 11 §7).
// Periods are stored in hours and shown in hours or days (production decision 53).
import { z } from 'zod'

export const shelfLifeUnitSchema = z.enum(['hours', 'days'])

export const shelfLifeSchema = z.object({
  value: z.number().int().min(1),
  unit: shelfLifeUnitSchema,
  hours: z.number().int().min(1),
})

export const conservationModeOptionSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  /** Printed on the label as typed ("até 4 °C"). */
  temperature_range: z.string().min(1),
  default_shelf_life: shelfLifeSchema,
  max_shelf_life: shelfLifeSchema.nullable(),
})

export const conservationModeSchema = conservationModeOptionSchema.extend({
  is_active: z.boolean(),
  /** Recipes that use the mode now ("Fichas"). */
  recipe_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const suggestedConservationModesSchema = z.object({
  created: z.array(conservationModeSchema),
  skipped: z.array(z.string()),
})

export const CONSERVATION_MODE_TEXT_MAX = 40
export const CONSERVATION_MODES_ACTIVE_MAX = 10
const HOURS_PER_DAY = 24
const SHELF_LIFE_HOURS_MAX = 365 * HOURS_PER_DAY

type Unit = z.infer<typeof shelfLifeUnitSchema>

/** "3 dias", "1 dia", "6 horas"; no period is a mode without ceiling. */
export function formatShelfLife(period: { value: number; unit: Unit } | null): string {
  if (!period) return 'Sem teto'
  const { value, unit } = period
  if (unit === 'days') return `${value} ${value === 1 ? 'dia' : 'dias'}`
  return `${value} ${value === 1 ? 'hora' : 'horas'}`
}

/** A typed period in hours; null while it is not a whole number. */
export function shelfLifeHours(value: string, unit: Unit): number | null {
  const text = value.trim()
  if (!/^\d{1,4}$/.test(text)) return null
  return Number(text) * (unit === 'days' ? HOURS_PER_DAY : 1)
}

/** 1 hour to 365 days (decision 53). */
export const isShelfLifeInRange = (hours: number): boolean => hours >= 1 && hours <= SHELF_LIFE_HOURS_MAX

export const SHELF_LIFE_RANGE_MESSAGE = 'O prazo vai de 1 hora a 365 dias.'

// Only trim here: the backend also collapses inner spaces, and its name is the one shown
export const conservationModeFormSchema = z
  .object({
    name: z.string().trim().min(1, 'Informe o nome do modo.').max(CONSERVATION_MODE_TEXT_MAX, 'O nome pode ter no máximo 40 caracteres.'),
    temperatureRange: z
      .string()
      .trim()
      .min(1, 'Informe a faixa de temperatura.')
      .max(CONSERVATION_MODE_TEXT_MAX, 'A faixa pode ter no máximo 40 caracteres.'),
    defaultValue: z.string(),
    defaultUnit: shelfLifeUnitSchema,
    /** '' = no ceiling. */
    maxValue: z.string(),
    maxUnit: shelfLifeUnitSchema,
  })
  .superRefine((values, ctx) => {
    const issue = (path: string, message: string) => ctx.addIssue({ code: 'custom', path: [path], message })
    const defaultHours = shelfLifeHours(values.defaultValue, values.defaultUnit)
    if (!values.defaultValue.trim()) issue('defaultValue', 'Informe o prazo padrão.')
    else if (defaultHours === null || !isShelfLifeInRange(defaultHours)) issue('defaultValue', SHELF_LIFE_RANGE_MESSAGE)

    if (!values.maxValue.trim()) return
    const maxHours = shelfLifeHours(values.maxValue, values.maxUnit)
    if (maxHours === null || !isShelfLifeInRange(maxHours)) issue('maxValue', SHELF_LIFE_RANGE_MESSAGE)
    else if (defaultHours !== null && isShelfLifeInRange(defaultHours) && defaultHours > maxHours) {
      issue('defaultValue', 'O prazo padrão não pode passar do teto.')
    }
  })

export type ConservationModeFormValues = z.input<typeof conservationModeFormSchema>

export interface ConservationModeBody {
  name: string
  temperature_range: string
  default_shelf_life: { value: number; unit: Unit }
  max_shelf_life: { value: number; unit: Unit } | null
}

/** Body of POST and PATCH (the edition sends everything; a blank ceiling removes it). */
export function toConservationModeBody(values: ConservationModeFormValues): ConservationModeBody {
  const max = values.maxValue.trim()
  return {
    name: values.name.trim(),
    temperature_range: values.temperatureRange.trim(),
    default_shelf_life: { value: Number(values.defaultValue.trim()), unit: values.defaultUnit },
    max_shelf_life: max ? { value: Number(max), unit: values.maxUnit } : null,
  }
}
