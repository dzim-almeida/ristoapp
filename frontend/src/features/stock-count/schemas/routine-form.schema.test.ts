import { describe, expect, it } from 'vitest'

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
    ['no group', { groups: [] }, 'Adicione ao menos um grupo ativo com insumos para salvar a rotina.'],
    ['21 groups', { groups: Array.from({ length: 21 }, (_, n) => group(n)) }, 'A rotina pode ter até 20 grupos.'],
    ['only inactive groups', { groups: [{ ...GROUP, isActive: false }] }, 'Adicione ao menos um grupo ativo com insumos para salvar a rotina.'],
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
})
