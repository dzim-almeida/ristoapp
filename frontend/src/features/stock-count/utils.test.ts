import { describe, expect, it } from 'vitest'

import { EXECUTION_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from './constants'
import { EXECUTIONS, NOW, ROUTINES, execution, routine } from './fixtures'
import {
  executionDate,
  executionDestination,
  executionNotes,
  executionOriginText,
  executionStage,
  formatDay,
  formatTime,
  localToday,
  occurrenceText,
  periodDays,
  routineSituation,
  scheduleText,
} from './utils'

// NOW is Tuesday 24/11/2026, 10:00 in São Paulo
describe('days and times', () => {
  it('reads today in São Paulo, not in UTC', () => {
    expect(localToday(NOW)).toBe('2026-11-24')
    // 01:00 UTC on the 25th is still the 24th in São Paulo
    expect(localToday(new Date('2026-11-25T01:00:00Z'))).toBe('2026-11-24')
  })

  it('formats a day and a time', () => {
    // Stock-Count 07 · case 05 (the real 2026 calendar: 24/11 is a Tuesday)
    expect(formatDay('2026-11-24', NOW)).toBe('Hoje')
    expect(formatDay('2026-11-25', NOW)).toBe('Qua 25/11')
    expect(formatDay('2026-11-17', NOW)).toBe('Ter 17/11')
    expect(formatTime('08:30:00')).toBe('08:30')
    expect(formatTime('07:05')).toBe('07:05')
  })

  it('turns a period into days', () => {
    expect(periodDays(null, NOW)).toEqual({ dateFrom: null, dateTo: null })
    expect(periodDays('today', NOW)).toEqual({ dateFrom: '2026-11-24', dateTo: '2026-11-24' })
    expect(periodDays('week', NOW)).toEqual({ dateFrom: '2026-11-23', dateTo: '2026-11-24' })
    expect(periodDays('month', NOW)).toEqual({ dateFrom: '2026-11-01', dateTo: '2026-11-24' })
    expect(periodDays('last-30', NOW)).toEqual({ dateFrom: '2026-10-26', dateTo: '2026-11-24' })
  })
})

describe('routine texts', () => {
  it('writes the occurrence of each kind of routine', () => {
    // Stock-Count 07 · case 06
    expect(occurrenceText(routine(), NOW)).toEqual({ text: 'Hoje · 08:30', overdue: null })
    expect(occurrenceText(ROUTINES[1]!, NOW)).toEqual({ text: 'Qua 18/11', overdue: 'Atrasada · +2 não realizadas' })
    expect(occurrenceText(routine({ overdue_date: '2026-11-18', startable_date: '2026-11-18', not_performed_count: 1 }), NOW)).toEqual({
      text: 'Qua 18/11',
      overdue: 'Atrasada · +1 não realizada',
    })
    expect(occurrenceText(routine({ overdue_date: '2026-11-18', startable_date: '2026-11-18' }), NOW)).toEqual({
      text: 'Qua 18/11',
      overdue: 'Atrasada',
    })
    expect(occurrenceText(routine({ startable_date: null, next_date: '2026-11-30' }), NOW)).toEqual({ text: 'Seg 30/11', overdue: null })
    expect(occurrenceText(ROUTINES[4]!, NOW)).toEqual({ text: '—', overdue: null })
  })

  it('writes the second line of the frequency', () => {
    expect(scheduleText(routine())).toBe('Ter · 08:30')
    expect(scheduleText(routine({ weekdays: [1, 3, 7] }))).toBe('Seg, Qua, Dom · 08:30')
    expect(scheduleText(ROUTINES[2]!)).toBe('07:30')
    expect(scheduleText(ROUTINES[3]!)).toBe('Último dia')
    expect(scheduleText(routine({ frequency: 'monthly', weekdays: null, month_day: 10 }))).toBe('Dia 10')
    // Biweekly: the weekday of its next occurrence (Fri 27/11)
    expect(scheduleText(routine({ frequency: 'biweekly', weekdays: null, next_date: '2026-11-27', scheduled_time: '07:00:00' }))).toBe(
      'Sex · 07:00',
    )
    expect(scheduleText(ROUTINES[4]!)).toBe('07:00')
  })

  it('derives the four situations of a routine', () => {
    // Stock-Count 07 · case 07
    expect(ROUTINES.map(routineSituation)).toEqual(['scheduled', 'scheduled', 'in_progress', 'awaiting_validation', 'paused'])
  })
})

describe('execution texts', () => {
  it('names the origin', () => {
    expect(EXECUTIONS.map(executionOriginText)).toEqual([
      'Bebidas e Bar',
      'Contagem avulsa',
      'Descartáveis e Embalagens',
      'Estoque Semanal Geral',
      'Carnes e Proteínas',
      'Contagem corretiva',
    ])
  })

  it('lists the notes in the order of the frame', () => {
    // Stock-Count 07 · case 07
    expect(
      executionNotes(
        execution({
          modality: 'open',
          moved_count: 2,
          corrects: { id: '07182930-a4b5-4c6d-8e7f-8091a2b3c4d5', code: 'CT-0025' },
          corrected_by: { id: 'f4a5b6c7-d8e9-4f0a-9b2c-3d4e5f607182', code: 'CT-0032' },
        }),
      ),
    ).toEqual(['Contagem aberta', '2 itens movimentados', 'Corrige CT-0025', 'Corrigida por CT-0032'])
    expect(executionNotes(EXECUTIONS[2]!)).toEqual(['Contagem aberta', '1 item movimentado'])
    expect(executionNotes(EXECUTIONS[0]!)).toEqual([])
  })

  it('writes the stage and the date', () => {
    expect(EXECUTIONS.map(executionStage)).toEqual(['Iniciada', 'Criada', 'Enviada', 'Concluída', 'Dia cancelado', 'Concluída'])
    expect(executionStage(execution({ status: 'cancelled' }))).toBe('Cancelada')
    expect(executionDate(EXECUTIONS[0]!, NOW)).toBe('Hoje · 07:32')
    expect(executionDate(EXECUTIONS[3]!, NOW)).toBe('Ter 17/11')
    // The cancelled day is the day of the occurrence
    expect(executionDate(EXECUTIONS[4]!, NOW)).toBe('Qua 11/11')
  })

  it('opens the screen of each status and role', () => {
    // Stock-Count 07 · case 08
    const params = (id: string) => ({ executionId: id })
    const draft = EXECUTIONS[1]!
    const awaiting = EXECUTIONS[2]!
    const completed = EXECUTIONS[3]!

    expect(executionDestination(EXECUTIONS[0]!, 'admin')).toEqual({ name: EXECUTION_ROUTE_NAME, params: params(EXECUTIONS[0]!.id) })
    expect(executionDestination(draft, 'stockist')).toEqual({ name: EXECUTION_ROUTE_NAME, params: params(draft.id) })
    expect(executionDestination(execution({ status: 'cancelled' }), 'admin')?.name).toBe(EXECUTION_ROUTE_NAME)
    expect(executionDestination(awaiting, 'admin')).toEqual({ name: REVIEW_ROUTE_NAME, params: params(awaiting.id) })
    expect(executionDestination(awaiting, 'stockist')).toEqual({ name: RESULT_ROUTE_NAME, params: params(awaiting.id) })
    expect(executionDestination(completed, 'stockist')).toEqual({ name: RESULT_ROUTE_NAME, params: params(completed.id) })
    expect(executionDestination(EXECUTIONS[4]!, 'admin')).toBeNull()
  })
})
