import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { EXECUTION_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from './constants'
import { CYCLES, EXECUTIONS, NOW, PENDINGS, ROUTINES, execution, routine } from './test-support/fixtures'
import type { ExecutionEvent } from './types'
import {
  cycleNoticeText,
  executionKindChip,
  pendingReprintLots,
  timelineEntries,
  cutText,
  enteredExpected,
  expectedWithEntry,
  pendingReason,
  pendingTitle,
  purchaseText,
  warningText,
  labelsText,
  labelTotals,
  accuracyBand,
  eventText,
  executionDate,
  executionDestination,
  executionNotes,
  executionOriginText,
  executionStage,
  formatDay,
  adjustmentTone,
  formatSigned,
  formatTime,
  groupStatus,
  itemBadge,
  localToday,
  occurrenceError,
  occurrenceText,
  periodDays,
  routineSituation,
  scheduleText,
  toDisplayTotal,
  cmvDayLabel,
  cmvDaySeal,
  cmvShare,
  CYCLE_PARTIAL_NOTE,
  cycleRevisionNotice,
  cycleSpan,
  cycleStamp,
  lastRevision,
  shortDate,
  operationalDay,
  periodLabel,
  periodOf,
  shiftPeriod,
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

describe('toDisplayTotal', () => {
  const BOX = { id: '0a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Caixa', factor: '12.0000' }
  const BAG = { id: '5a6b7c8d-9e0f-4a1b-8c2d-3e4f5a6b7c8d', name: 'Saco', factor: '5000.0000' }

  it('adds boxes and units, and bags and grams in kg', () => {
    // Stock-Count 10 · case 03
    expect(
      toDisplayTotal(
        [
          { quantity: '3', unit: null, packageId: BOX.id },
          { quantity: '5', unit: 'un', packageId: null },
        ],
        { unit: 'un', packages: [BOX] },
      ),
    ).toBe('41.000')
    expect(
      toDisplayTotal(
        [
          { quantity: '2', unit: null, packageId: BAG.id },
          { quantity: '500', unit: 'g', packageId: null },
        ],
        { unit: 'kg', packages: [BAG] },
      ),
    ).toBe('10.500')
  })

  it('rounds as the backend: 4 places in the base, half up to 3 in the display unit', () => {
    // Stock-Count 10 · case 04
    const third = { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', name: 'Porção', factor: '0.3333' }
    // 0.333 kg + 0.667 g = 333.6670 g → 0.333667 kg → 0.334
    expect(
      toDisplayTotal(
        [
          { quantity: '0.333', unit: 'kg', packageId: null },
          { quantity: '0.667', unit: 'g', packageId: null },
        ],
        { unit: 'kg', packages: [] },
      ),
    ).toBe('0.334')
    // 3 × 0.3333 g = 0.9999 g → 0.001 kg
    expect(toDisplayTotal([{ quantity: '3', unit: null, packageId: third.id }], { unit: 'kg', packages: [third] })).toBe('0.001')
    expect(toDisplayTotal([{ quantity: null, unit: 'g', packageId: null }], { unit: 'kg', packages: [] })).toBeNull()
  })
})

describe('groupStatus and itemBadge', () => {
  it('reads the group by counted plus excluded against the total', () => {
    // Stock-Count 10 · case 05
    expect(groupStatus({ total: 6, counted: 0, excluded: 0 })).toBe('pending')
    expect(groupStatus({ total: 6, counted: 4, excluded: 1 })).toBe('partial')
    expect(groupStatus({ total: 6, counted: 5, excluded: 1 })).toBe('complete')
  })

  it('reads the item badge', () => {
    expect(itemBadge({ status: 'counted', total: '41.000' })).toBe('counted')
    expect(itemBadge({ status: 'counted', total: '0.000' })).toBe('zero')
    expect(itemBadge({ status: 'pending', total: null })).toBe('pending')
    expect(itemBadge({ status: 'excluded', total: null })).toBe('excluded')
    // F1 (2026-12-04): a semi-prepared item counted by its labels has no total of parts
    expect(itemBadge({ status: 'counted', total: null })).toBe('counted')
  })
})

describe('formatSigned and adjustmentTone', () => {
  it('writes the sign of every value, never a red value without it', () => {
    // Stock-Count 11 · case 02
    expect(formatSigned('-7.000', 'quantity', 'un')).toBe('\u22127 un')
    expect(formatSigned('3.000', 'quantity', 'un')).toBe('+3 un')
    expect(formatSigned('0.000', 'quantity', 'un')).toBe('igual')
    expect(formatSigned('2.300', 'quantity', 'l')).toBe('+2,3 L')
    expect(formatSigned('-14.58', 'percent')).toBe('\u221214,58%')
    expect(formatSigned('-87.50', 'money')).toBe('\u2212R$ 87,50')
    expect(formatSigned('38', 'money')).toBe('+R$ 38,00')
    expect(formatSigned('0.00', 'money')).toBe('R$ 0,00')
  })

  it('reads shortage red, surplus green and zero neutral', () => {
    // Stock-Count 11 · case 03
    expect(adjustmentTone('-7.000')).toBe('danger')
    expect(adjustmentTone('3.000')).toBe('success')
    expect(adjustmentTone('0.000')).toBe('neutral')
    expect(adjustmentTone(null)).toBe('neutral')
  })
})

describe('eventText', () => {
  const event = (event_type: string, overrides: Record<string, unknown> = {}) => ({
    id: '1a1a1a1a-1a1a-4a1a-8a1a-1a1a1a1a1a1a',
    event_type,
    item: { id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', name: 'Vodka Importada 1 L' },
    actor_name: 'Carlos André',
    reason: 'Garrafa quebrada.',
    details: null,
    created_at: '2026-11-24T13:02:00Z',
    ...overrides,
  })

  it('writes the eight types', () => {
    // Stock-Count 12 · case 05
    expect(eventText(event('started', { details: { modality: 'blind' } }), 'Bebidas e Bar')).toEqual({ title: 'Contagem iniciada', detail: 'Bebidas e Bar, modalidade cega.' })
    expect(eventText(event('submitted', { details: { items: 15, excluded: 1 } }), '')).toEqual({ title: 'Contagem enviada', detail: '15 itens, 1 excluído.' })
    expect(eventText(event('assigned', { details: { from: 'Marcos Silva', to: 'Davi Santos' } }), '')).toEqual({ title: 'Responsável alterado', detail: 'De Marcos Silva para Davi Santos.' })
    expect(eventText(event('item_excluded'), '')).toEqual({ title: 'Item excluído', detail: 'Vodka Importada 1 L: "Garrafa quebrada."' })
    expect(eventText(event('recount_requested', { details: { round: 2 } }), '')).toEqual({ title: 'Recontagem pedida', detail: 'Vodka Importada 1 L: "Garrafa quebrada." Rodada 2.' })
    expect(eventText(event('validated', { details: { accepted_moved: 2 } }), '')).toEqual({ title: 'Contagem validada', detail: '2 itens movimentados aceitos.' })
    expect(eventText(event('cancelled'), '')).toEqual({ title: 'Contagem cancelada', detail: 'Garrafa quebrada.' })
    expect(eventText(event('day_cancelled'), '')).toEqual({ title: 'Dia cancelado', detail: 'Garrafa quebrada.' })
  })

  it('names the responsible when the count starts, and who it passed from and to', () => {
    // Stock-Count 14 · case 4
    expect(eventText(event('started', { details: { modality: 'open', responsible: 'Bruna Lima' } }), 'Contagem avulsa').detail).toBe(
      'Contagem avulsa, modalidade aberta. Responsável: Bruna Lima.',
    )
    expect(eventText(event('assigned', { details: { from: 'Bruna Lima', to: 'Davi Santos' } }), '').detail).toBe('De Bruna Lima para Davi Santos.')
  })

  it('writes the events of the write-off and of the reversal', () => {
    // Stock-Count 20 · case 12
    expect(eventText(event('validated', { details: { items: 12, lines: 18, purchases_attested: true } }), '')).toEqual({
      title: 'Contagem validada',
      detail: 'Atestado: todas as compras da janela estão lançadas. 18 linhas gravadas.',
    })
    expect(eventText(event('reversed', { reason: 'Contagem feita no depósito errado.', details: { items: 12, lines: 1 } }), '')).toEqual({
      title: 'Contagem estornada',
      detail: '"Contagem feita no depósito errado.". 1 linha desfeita.',
    })
    expect(eventText(event('surplus_accepted', { reason: 'Sobra conferida.', details: { difference: '2', tolerance: '1', unit: 'un' } }), '').title).toBe(
      'Sobra aceita sem explicação',
    )
    expect(eventText(event('surplus_accepted', { reason: 'Sobra conferida.', details: { difference: '2', tolerance: '1', unit: 'un' } }), '').detail).toContain(
      'Vodka Importada 1 L: "Sobra conferida."',
    )
    const returned = eventText(event('label_returned', { reason: null, details: { lot_code: 'L-0231', label: 'L-0231-03', quantity: '500', unit: 'g' } }), '')
    expect(returned.title).toBe('Etiqueta devolvida pela contagem')
    expect(returned.detail).toContain('L-0231-03, lote L-0231')
  })

  it('marks the first sending as the cut', () => {
    // Stock-Count 20 · case 12 (newest first: the oldest "submitted" is the cut)
    const entries = timelineEntries(
      [event('validated'), event('submitted', { id: 'b' }), event('recount_requested', { details: { round: 2 } }), event('submitted', { id: 'a' })],
      '',
      NOW,
    )
    expect(entries.map((entry) => entry.title)).toEqual(['Contagem validada', 'Contagem enviada', 'Recontagem pedida', 'Contagem enviada (corte)'])
  })

  it('writes "Evento registrado" for a type it does not know', () => {
    // Stock-Count 12 · case 06
    expect(eventText(event('exported'), '').title).toBe('Evento registrado')
  })
})

describe('accuracyBand', () => {
  it('reads the band of the accuracy (Stock-Count 14 · case 5)', () => {
    expect(['100', '98', '98.0'].map(accuracyBand)).toEqual(['good', 'good', 'good'])
    expect(['97.9', '95'].map(accuracyBand)).toEqual(['attention', 'attention'])
    expect(['94.9', '90'].map(accuracyBand)).toEqual(['low', 'low'])
    expect(['89.9', '0'].map(accuracyBand)).toEqual(['critical', 'critical'])
    expect(accuracyBand(null)).toBeNull()
  })
})

describe('occurrenceError', () => {
  it('translates the errors of the start of a routine of every item', () => {
    // Stock-Count 26 · case 10
    expect(occurrenceError(new ApiError(422, 'COUNT_TOO_MANY_ITEMS', 'x'))).toBe(
      'A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina.',
    )
    expect(occurrenceError(new ApiError(422, 'SELECTION_EMPTY', 'x'))).toBe('Não há insumos ativos, nem inativos com saldo, para contar.')
    // The server names the closing already open (pending item 7)
    expect(occurrenceError(new ApiError(409, 'CLOSING_ALREADY_OPEN', 'Já há um fechamento em andamento (CT-0007).'))).toBe('Já há um fechamento em andamento (CT-0007).')
  })
})

describe('labels in the count (Stock-Count 19)', () => {
  it('sums the labels and the pots of the count and of each group', () => {
    // Stock-Count 19 · case 17
    const a = { id: 'a', name: 'A' }
    const b = { id: 'b', name: 'B' }
    const { total, byGroup } = labelTotals([
      { labels_read: 3, pots_weighed: 1, groups: [a] },
      { labels_read: 2, pots_weighed: 0, groups: [a, b] },
      { labels_read: 0, pots_weighed: 0, groups: [] },
    ])
    expect(total).toEqual({ labels: 5, pots: 1 })
    expect(byGroup.get('a')).toEqual({ labels: 5, pots: 1 })
    expect(byGroup.get('b')).toEqual({ labels: 2, pots: 0 })
    expect(labelsText({ labels: 0, pots: 0 })).toBe('sem etiquetas')
    expect(labelsText({ labels: 28, pots: 0 })).toBe('28 etiquetas lidas')
    expect(labelsText({ labels: 1, pots: 0 })).toBe('1 etiqueta lida')
    expect(labelsText({ labels: 13, pots: 3 })).toBe('13 etiquetas · 3 potes')
  })

  it('says the cut: now on the first submission, the one written on a new one', () => {
    // Stock-Count 19 · case 11
    expect(cutText(null, NOW)).toBe('ao enviar, hoje (24/11/2026)')
    expect(cutText('2026-11-23T17:10:00Z', NOW)).toBe('23/11/2026 às 14:10')
  })
})

describe('pendings and warnings (Stock-Count 19)', () => {
  it('says the reason of each pending and the title of a label', () => {
    // Stock-Count 19 · case 12
    const [recount, surplus, label] = PENDINGS.required
    expect(pendingReason(recount!, 'un')).toBe('o estoque mudou depois que você contou (outra contagem gravou este insumo)')
    expect(pendingReason({ ...recount!, reason: 'no_marker' }, 'un')).toBe('a medição é de antes da série: meça de novo')
    expect(pendingReason(surplus!, 'un')).toBe('sobra acima da tolerância de 2,25 un')
    expect(pendingTitle(label!)).toBe('Porção 3 de Molho de Pimenta Artesanal')
  })

  it('says the five warnings, and whether a purchase enters the expected', () => {
    // Stock-Count 19 · case 15
    const texts = PENDINGS.warnings.map((warning) => warningText(warning, PENDINGS.cut_at, 'un'))
    expect(texts.map((text) => text.title)).toEqual([
      'Consumo real abaixo do estimado: Suco Integral de Laranja 1 L',
      'OP-0112 aberta no corte',
      'OP-0113 concluída durante a medição',
      'Vodka Importada 1 L recontado depois do corte',
      'Entrada lançada depois da contagem: Refrigerante Cola Lata 350 ml',
    ])
    expect(texts[0]!.text).toBe('Saíram 2 un e as OPs estimam 6 un. Falta lançar uma compra?')
    expect(texts[4]!.text).toBe('Refrigerante Cola Lata 350 ml, 10 un, recebida antes: entra no esperado.')
    const after = { ...PENDINGS.warnings[4]!, received_at: '2026-11-24T15:00:00Z' }
    expect(enteredExpected(after, PENDINGS.cut_at)).toBe(false)
    expect(purchaseText(after, PENDINGS.cut_at, 'un')).toContain('recebida depois: fica para a semana seguinte.')
    expect(expectedWithEntry('25.000', 10)).toBe('15 + entrada 10')
  })
})

describe('the period CMV', () => {
  it('turns the operational day at 4 a.m. in São Paulo', () => {
    // Stock-Count 24 · case 1 (São Paulo is UTC−3)
    expect(operationalDay(new Date('2026-11-25T06:59:00Z'))).toBe('2026-11-24')
    expect(operationalDay(new Date('2026-11-25T07:00:00Z'))).toBe('2026-11-25')
  })

  it('finds the week, the fortnight and the month, and the period before and after', () => {
    // Stock-Count 24 · case 2
    expect(periodOf('dia', '2026-11-25')).toEqual({ start: '2026-11-25', end: '2026-11-25' })
    expect(periodOf('semana', '2026-11-25')).toEqual({ start: '2026-11-23', end: '2026-11-29' })
    expect(periodOf('semana', '2026-11-29')).toEqual({ start: '2026-11-23', end: '2026-11-29' })
    expect(periodOf('quinzena', '2026-11-15')).toEqual({ start: '2026-11-01', end: '2026-11-15' })
    expect(periodOf('quinzena', '2026-02-16')).toEqual({ start: '2026-02-16', end: '2026-02-28' })
    expect(periodOf('mes', '2026-12-04')).toEqual({ start: '2026-12-01', end: '2026-12-31' })
    expect(shiftPeriod('semana', { start: '2026-11-23', end: '2026-11-29' }, -1)).toEqual({ start: '2026-11-16', end: '2026-11-22' })
    expect(shiftPeriod('quinzena', { start: '2026-11-16', end: '2026-11-30' }, 1)).toEqual({ start: '2026-12-01', end: '2026-12-15' })
    expect(shiftPeriod('mes', { start: '2026-01-01', end: '2026-01-31' }, -1)).toEqual({ start: '2025-12-01', end: '2025-12-31' })
    expect(periodLabel('semana', { start: '2026-11-23', end: '2026-11-29' })).toBe('23/11 a 29/11/2026')
    expect(periodLabel('dia', { start: '2026-11-25', end: '2026-11-25' })).toBe('25/11/2026')
    expect(periodLabel('mes', { start: '2026-11-01', end: '2026-11-30' })).toBe('Novembro de 2026')
    expect(periodLabel('livre', { start: '2025-12-29', end: '2026-01-04' })).toBe('29/12/2025 a 04/01/2026')
    expect(cmvDayLabel('2026-11-23')).toBe('Seg 23')
  })

  it('seals each day by what it holds', () => {
    // Stock-Count 24 · case 8
    expect(cmvDaySeal({ status: 'exact', value: '58.54', known: '0.00' })).toBe('Rateado')
    expect(cmvDaySeal({ status: 'exact', value: '119.81', known: '32.00' })).toBe('Parte conhecida')
    expect(cmvDaySeal({ status: 'exact', value: '32.00', known: '32.00' })).toBeNull()
    expect(cmvDaySeal({ status: 'estimated', value: '60.00', known: '10.00' })).toBe('Estimado')
    expect(cmvDaySeal({ status: 'none', value: null, known: null })).toBeNull()
  })
})

describe('executionKindChip (Stock-Count 32 §10.1)', () => {
  it('names the closing, the partial that does not close, and the late count with its closing', () => {
    // Stock-Count 32 §16 · case 01 (chips of the list)
    expect(executionKindChip(execution({ kind: 'closing' }))).toEqual({ label: 'Fecha o ciclo', tone: 'success' })
    expect(executionKindChip(execution({ kind: 'regular' }))).toEqual({ label: 'Parcial · não fecha', tone: 'neutral' })
    expect(executionKindChip(execution({ kind: 'late', closing: { id: '6f7a8b9c-0d1e-4f2a-8b3c-4d5e6f708192', code: 'CT-0036' } }))).toEqual({
      label: 'Tardia de CT-0036',
      tone: 'neutral',
    })
  })
})

describe('cycleNoticeText (Stock-Count 32 §10.1)', () => {
  it('tells how many days ago the last complete count was, when this week has no closing', () => {
    // Stock-Count 32 §16 · case 07b: 8 days ago
    expect(cycleNoticeText('2026-11-29T22:48:00Z', '2026-12-07')).toEqual({
      title: 'O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias.',
      text: 'Uma contagem completa de todos os insumos fecha o ciclo. O CMV fechado só aparece no relatório depois disso.',
    })
    expect(cycleNoticeText('2026-12-06T12:00:00Z', '2026-12-07')!.title).toContain('foi há 1 dia.')
  })

  it('shows nothing when the count of this week closed the cycle, or when there is no complete count', () => {
    // 2026-12-07 is a Monday: the week starts today
    expect(cycleNoticeText('2026-12-07T10:00:00Z', '2026-12-09')).toBeNull()
    expect(cycleNoticeText('2026-12-06T12:00:00Z', '2026-12-07')).not.toBeNull()
    expect(cycleNoticeText(null, '2026-12-07')).toBeNull()
  })
})

describe('the CMV by closed cycle (Stock-Count 32 §10.5, Revisão 6)', () => {
  it('writes the span of a cycle with the cuts of its two closings, in São Paulo', () => {
    // Stock-Count 32 · case 09
    expect(cycleStamp('2026-11-23T01:40:00Z')).toBe('22/11 22:40')
    expect(cycleSpan(CYCLES[2]!)).toBe('22/11 22:40 a 29/11 22:48')
    expect(shortDate('2026-12-06T13:00:00Z')).toBe('06/12')
  })

  it('says why a cycle was revised, with the item and the reason, and "Era" only when the API gives the difference', () => {
    // Stock-Count 32 · case 09 (Q2A)
    const reversed = CYCLES[2]!
    expect(lastRevision(CYCLES[0]!)).toBeNull()
    expect(cycleRevisionNotice(CYCLES[0]!)).toBeNull()
    // G06n: "O ciclo de {dates} foi revisado em {date}." and the reason on the second line, without the time or the count code
    expect(cycleRevisionNotice(reversed)).toEqual({
      title: 'O ciclo de 22/11 a 29/11 foi revisado em 06/12.',
      text: 'Foi corrigido por estorno de Filé mignon: Leitura lançada por engano.',
    })
    const base = { at: '2026-12-06T13:00:00Z', reason: null, item: null, movement_type: null, value: null }
    expect(cycleRevisionNotice({ ...reversed, revisions: [{ ...base, kind: 'closing_reversed' }] })!.text).toBe('Teve o fechamento estornado.')
    const changed = cycleRevisionNotice({ ...reversed, total: '761.20', revisions: [{ ...base, kind: 'changed_since_validation', item: { id: reversed.start.execution.id, name: 'Tomate italiano' }, value: '-2.50' }] })!
    expect(changed.text).toBe('Mudou desde a validação (Tomate italiano). Era R$ 763,70 na validação.')
  })

  it('tells the share of an item in the CMV of the cycle, kept between 0 and 100, and 0 without a CMV', () => {
    expect(cmvShare('540.00', '775.70')).toBeCloseTo(69.6, 1)
    expect(cmvShare('10', '0')).toBe(0)
    expect(cmvShare('-5', '775.70')).toBe(0)
    expect(cmvShare('900', '775.70')).toBe(100)
    expect(CYCLE_PARTIAL_NOTE).toContain('Este ciclo teve contagem parcial.')
  })
})

describe('the new label of a pot accepted above its balance (Stock-Count 32 Revisão 14)', () => {
  const EVENT_ID = '9c9c9c9c-9c9c-4c9c-8c9c-9c9c9c9c9c9c'
  const pot = (lotCode: string, details: Record<string, unknown>): ExecutionEvent => ({
    id: EVENT_ID,
    event_type: 'pot_accepted',
    item: null,
    actor_name: 'Carlos André',
    reason: 'Peso acima do saldo.',
    details: { lot_code: lotCode, label: 'Pote 1', ...details },
    created_at: '2026-11-24T13:02:00Z',
  })
  const other = (eventType: string): ExecutionEvent => ({ ...pot('LT-0001', {}), event_type: eventType, reason: null, details: null })

  it('lists the lot of a pot whose new label waits for its print, once per lot', () => {
    const events = [
      pot('LT-0412', { reissue_label: true, label_pending: true }),
      pot('LT-0412', { reissue_label: true, label_pending: true }),
      pot('LT-0413', { reissue_label: true, label_pending: false }),
      pot('LT-0414', { reissue_label: false, label_pending: true }),
      pot('LT-0415', { reissue_label: true }),
      other('validated'),
    ]
    expect(pendingReprintLots(events)).toEqual(['LT-0412'])
  })

  it('reads nothing from the other events, even with the same fields', () => {
    expect(pendingReprintLots([other('validated'), { ...other('reversed'), details: { reissue_label: true, label_pending: true, lot_code: 'LT-0500' } }])).toEqual([])
  })
})
