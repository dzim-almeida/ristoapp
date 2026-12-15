import { describe, expect, it } from 'vitest'

import { toPreviewBody } from '../composables/useRoutineForm'
import { routineFormSchema, toRoutineBody } from './routine-form.schema'

const GROUP = { id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80', name: 'Bebidas', itemCount: 15, description: null, isActive: true }
const valid = {
  name: 'Contagem Semanal de Bebidas',
  instructions: '',
  defaultResponsibleId: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d',
  modality: 'blind' as const,
  frequency: 'weekly' as const,
  weekdays: [1],
  monthDay: null,
  startsOn: null,
  scheduledTime: '08:30',
  allItems: false,
  groups: [GROUP],
}
const group = (n: number) => ({ ...GROUP, id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}` })

function errors(values: unknown): string[] {
  const result = routineFormSchema.safeParse(values)
  return result.success ? [] : result.error.issues.map((issue) => issue.message)
}

describe('routineFormSchema', () => {
  it('accepts a valid weekly routine', () => {
    expect(errors(valid)).toEqual([])
  })

  it.each([
    ['an empty name', { name: ' ' }, 'Informe o nome da rotina.'],
    ['a one-letter name', { name: 'B' }, 'O nome precisa ter ao menos 2 caracteres.'],
    ['a 121-letter name', { name: 'x'.repeat(121) }, 'O nome pode ter até 120 caracteres.'],
    ['1001 letters of instructions', { instructions: 'x'.repeat(1001) }, 'As instruções podem ter até 1000 caracteres.'],
    ['no time', { scheduledTime: '' }, 'Informe o horário previsto.'],
    ['a time out of format', { scheduledTime: '25:00' }, 'Informe o horário previsto.'],
    ['no group', { groups: [] }, 'Escolha ao menos 1 grupo, ou conte todos os insumos.'],
    ['21 groups', { groups: Array.from({ length: 21 }, (_, n) => group(n)) }, 'A rotina pode ter até 20 grupos.'],
    ['only inactive groups', { groups: [{ ...GROUP, isActive: false }] }, 'Escolha ao menos 1 grupo, ou conte todos os insumos.'],
    ['no responsible', { defaultResponsibleId: null }, 'Escolha o responsável padrão.'],
  ])('refuses %s', (_case, change, message) => {
    // Stock-Count 09 · case 01
    expect(errors({ ...valid, ...change })).toContain(message)
  })

  it.each([
    ['weekly without a day', { frequency: 'weekly', weekdays: [] }, 'Escolha ao menos um dia da semana.'],
    ['monthly without the day of the month', { frequency: 'monthly', weekdays: [], monthDay: null }, 'Escolha o dia do mês.'],
    ['biweekly without the start', { frequency: 'biweekly', weekdays: [], startsOn: null }, 'Escolha a data de início.'],
    ['daily with days', { frequency: 'daily', weekdays: [1, 3] }, 'A frequência diária não usa dias da semana.'],
  ])('refuses %s', (_case, change, message) => {
    // Stock-Count 09 · case 02
    expect(errors({ ...valid, ...change })).toContain(message)
  })

  it('builds the body of each frequency, without the fields of the others', () => {
    expect(toRoutineBody(routineFormSchema.parse({ ...valid, weekdays: [5, 1], instructions: '  ' }))).toEqual({
      name: 'Contagem Semanal de Bebidas',
      instructions: null,
      default_responsible_id: valid.defaultResponsibleId,
      modality: 'blind',
      frequency: 'weekly',
      weekdays: [1, 5],
      month_day: null,
      scheduled_time: '08:30',
      all_items: false,
      group_ids: [GROUP.id],
    })
    expect(toRoutineBody(routineFormSchema.parse({ ...valid, frequency: 'monthly', weekdays: [], monthDay: 31 }))).toMatchObject({
      weekdays: null,
      month_day: 31,
    })
    expect(toRoutineBody(routineFormSchema.parse({ ...valid, frequency: 'biweekly', weekdays: [], startsOn: '2026-11-27' }))).toMatchObject({
      weekdays: null,
      month_day: null,
      starts_on: '2026-11-27',
    })
  })

  // --- "Todos os insumos" (Stock-Count 26) ---------------------------------------------------------

  it('takes all items without groups; groups ask for an active one with the new message', () => {
    // Stock-Count 26 · case 01
    expect(errors({ ...valid, allItems: true, groups: [] })).toEqual([])
    // The groups kept in the form do not count while all items is chosen (D2)
    expect(errors({ ...valid, allItems: true, groups: [{ ...GROUP, isActive: false }] })).toEqual([])
    expect(errors({ ...valid, groups: [] })).toEqual(['Escolha ao menos 1 grupo, ou conte todos os insumos.'])
  })

  it('sends all_items without group_ids, or the groups with all_items false', () => {
    // Stock-Count 26 · case 02
    const all = toRoutineBody(routineFormSchema.parse({ ...valid, allItems: true }))
    expect(all).toMatchObject({ all_items: true })
    expect(all).not.toHaveProperty('group_ids')
    expect(toRoutineBody(routineFormSchema.parse(valid))).toMatchObject({ all_items: false, group_ids: [GROUP.id] })
  })

  it('previews all items without groups, even with none chosen', () => {
    // Stock-Count 26 · case 03
    expect(toPreviewBody({ ...valid, allItems: true, groups: [] })).toEqual({ frequency: 'weekly', weekdays: [1], all_items: true })
    expect(toPreviewBody(valid)).toEqual({ frequency: 'weekly', weekdays: [1], group_ids: [GROUP.id] })
  })
})
