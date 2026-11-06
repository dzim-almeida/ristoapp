import { describe, expect, it } from 'vitest'

import {
  conservationModeFormSchema,
  conservationModeSchema,
  formatShelfLife,
  shelfLifeHours,
  toConservationModeBody,
} from './conservation-mode.schema'

const VALID = { name: 'Refrigerado', temperatureRange: 'até 4 °C', defaultValue: '3', defaultUnit: 'days', maxValue: '5', maxUnit: 'days' } as const

const issues = (values: Record<string, string>) =>
  Object.fromEntries(
    (conservationModeFormSchema.safeParse(values).error?.issues ?? []).map((issue) => [issue.path.join('.'), issue.message]),
  )

describe('conservation mode schemas', () => {
  it('reads a mode of the API', () => {
    const mode = conservationModeSchema.parse({
      id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d4e',
      name: 'Quente',
      temperature_range: 'acima de 60 °C',
      default_shelf_life: { value: 4, unit: 'hours', hours: 4 },
      max_shelf_life: null,
      is_active: true,
      recipe_count: 2,
      created_at: '2026-11-05T12:00:00Z',
      updated_at: '2026-11-05T12:00:00Z',
    })
    expect(mode.max_shelf_life).toBeNull()
  })

  it('writes a period in hours or days, in the singular and the plural', () => {
    expect(formatShelfLife({ value: 1, unit: 'days' })).toBe('1 dia')
    expect(formatShelfLife({ value: 5, unit: 'days' })).toBe('5 dias')
    expect(formatShelfLife({ value: 1, unit: 'hours' })).toBe('1 hora')
    expect(formatShelfLife({ value: 6, unit: 'hours' })).toBe('6 horas')
    expect(formatShelfLife(null)).toBe('Sem teto')
  })

  it('turns a typed period into hours, null while it is not a whole number', () => {
    expect(shelfLifeHours('3', 'days')).toBe(72)
    expect(shelfLifeHours('8', 'hours')).toBe(8)
    expect(shelfLifeHours('', 'hours')).toBeNull()
    expect(shelfLifeHours('2,5', 'days')).toBeNull()
  })

  it('accepts a full mode and a mode without ceiling', () => {
    expect(issues(VALID)).toEqual({})
    expect(issues({ ...VALID, maxValue: '' })).toEqual({})
  })

  it('asks for the name, the range and the default period', () => {
    expect(issues({ ...VALID, name: ' ', temperatureRange: '', defaultValue: '' })).toEqual({
      name: 'Informe o nome do modo.',
      temperatureRange: 'Informe a faixa de temperatura.',
      defaultValue: 'Informe o prazo padrão.',
    })
  })

  it('keeps the periods between 1 hour and 365 days', () => {
    expect(issues({ ...VALID, defaultValue: '366', maxValue: '' })).toEqual({
      defaultValue: 'O prazo vai de 1 hora a 365 dias.',
    })
    expect(issues({ ...VALID, maxValue: '0' })).toEqual({ maxValue: 'O prazo vai de 1 hora a 365 dias.' })
  })

  it('refuses a default period above the ceiling, as the API', () => {
    expect(issues({ ...VALID, defaultValue: '6', maxValue: '5' })).toEqual({
      defaultValue: 'O prazo padrão não pode passar do teto.',
    })
    expect(issues({ ...VALID, defaultValue: '5', defaultUnit: 'days', maxValue: '120', maxUnit: 'hours' })).toEqual({})
  })

  it('builds the body, with a null ceiling when it is blank', () => {
    expect(toConservationModeBody({ ...VALID, name: '  Sob vácuo ', maxValue: '' })).toEqual({
      name: 'Sob vácuo',
      temperature_range: 'até 4 °C',
      default_shelf_life: { value: 3, unit: 'days' },
      max_shelf_life: null,
    })
  })
})
