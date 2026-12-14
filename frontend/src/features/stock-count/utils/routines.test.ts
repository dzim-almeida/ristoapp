// Tests of utils/routines.ts.
import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { NOW, ROUTINES, routine } from '@/features/stock-count/test-support/fixtures'
import { occurrenceError, occurrenceText, routineSituation, scheduleText } from './routines'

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

describe('occurrenceError', () => {
  it('translates the errors of the start of a routine of every item', () => {
    // Stock-Count 26 · case 10
    expect(occurrenceError(new ApiError(422, 'COUNT_TOO_MANY_ITEMS', 'x'))).toBe(
      'A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina.',
    )
    expect(occurrenceError(new ApiError(422, 'SELECTION_EMPTY', 'x'))).toBe('Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.')
    // Stock-Count 37 · case 17
    expect(occurrenceError(new ApiError(422, 'COUNT_NO_CMV_GROUPS', 'x'))).toBe(
      'Nenhum grupo de insumos conta no CMV. Marque "Conta no CMV" em ao menos um grupo para fazer a contagem completa.',
    )
    // The server names the closing already open (pending item 7)
    expect(occurrenceError(new ApiError(409, 'CLOSING_ALREADY_OPEN', 'Já há um fechamento em andamento (CT-0007).'))).toBe('Já há um fechamento em andamento (CT-0007).')
  })
})
