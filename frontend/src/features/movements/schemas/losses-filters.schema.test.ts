import { describe, expect, it } from 'vitest'

import { toLossesParams } from '../service'
import { LOSSES_DEFAULTS, lossPeriodRange, readLossesQuery, toLossesQuery } from './losses-filters.schema'

const ACTOR = '99999999-9999-4999-8999-999999999999'

describe('losses filters in the URL (Transactions 20 §5.3)', () => {
  it('reads the keys of the tab, each falling back alone', () => {
    expect(readLossesQuery({})).toEqual(LOSSES_DEFAULTS)
    expect(
      readLossesQuery({ 'perda-busca': ' tomate ', pessoa: ACTOR, causa: 'dropped', 'perda-periodo': 'tudo', 'perda-pagina': '3' }),
    ).toEqual({ search: 'tomate', actorId: ACTOR, cause: 'dropped', period: 'tudo', from: null, to: null, page: 3 })
    expect(readLossesQuery({ pessoa: 'x', causa: 'xpto', 'perda-periodo': 'ano', 'perda-pagina': '0' })).toEqual(LOSSES_DEFAULTS)
    // The movements keys are not the tab's
    expect(readLossesQuery({ busca: 'file', periodo: 'hoje', pagina: '2' })).toEqual(LOSSES_DEFAULTS)
  })

  it('writes only what differs from the defaults', () => {
    expect(toLossesQuery(LOSSES_DEFAULTS)).toEqual({})
    expect(toLossesQuery({ search: 'tomate', actorId: ACTOR, cause: 'other', period: 'hoje', from: null, to: null, page: 2 })).toEqual({
      'perda-busca': 'tomate',
      pessoa: ACTOR,
      causa: 'other',
      'perda-periodo': 'hoje',
      'perda-pagina': '2',
    })
  })

  it('reads and writes the dashboard period with a cause, an invalid one as the month', () => {
    // Transactions 21 · case 3
    const filters = readLossesQuery({ 'perda-periodo': 'painel', 'perda-de': '2026-11-23T07:00:00.000Z', 'perda-ate': '2026-11-30T07:00:00.000Z', causa: 'spoiled' })

    expect(filters).toMatchObject({ period: 'painel', from: '2026-11-23T07:00:00.000Z', to: '2026-11-30T07:00:00.000Z', cause: 'spoiled' })
    expect(toLossesQuery(filters)).toEqual({ 'perda-periodo': 'painel', 'perda-de': '2026-11-23T07:00:00.000Z', 'perda-ate': '2026-11-30T07:00:00.000Z', causa: 'spoiled' })
    expect(lossPeriodRange(filters, new Date(2026, 11, 3))).toEqual({ occurredFrom: '2026-11-23T07:00:00.000Z', occurredTo: '2026-11-30T07:00:00.000Z' })
    expect(readLossesQuery({ 'perda-periodo': 'painel', 'perda-de': '2026-11-30T07:00:00.000Z', 'perda-ate': '2026-11-23T07:00:00.000Z' })).toMatchObject({
      period: 'mes',
      from: null,
      to: null,
    })
    expect(readLossesQuery({ 'perda-periodo': 'painel' }).period).toBe('mes')
  })

  it('turns the period into instants of the browser; "tudo" has none', () => {
    const now = new Date(2026, 11, 3, 14, 20)
    expect(lossPeriodRange({ ...LOSSES_DEFAULTS, period: 'tudo' }, now)).toEqual({ occurredFrom: null, occurredTo: null })
    expect(lossPeriodRange(LOSSES_DEFAULTS, now).occurredFrom).toBe(new Date(2026, 11, 1).toISOString())
    expect(lossPeriodRange({ ...LOSSES_DEFAULTS, period: 'hoje' }, now)).toEqual({
      occurredFrom: new Date(2026, 11, 3).toISOString(),
      occurredTo: new Date(2026, 11, 4).toISOString(),
    })
  })

  it('sends only the filters in use to the API', () => {
    const base = { search: '', actorId: null, cause: null, occurredFrom: null, occurredTo: null, page: 1 }
    expect(toLossesParams(base)).toEqual({ page: 1, page_size: 20 })
    expect(toLossesParams({ ...base, search: ' tom ', actorId: ACTOR, cause: 'spoiled', occurredFrom: 'a', occurredTo: 'b' })).toEqual({
      page: 1,
      page_size: 20,
      search: 'tom',
      actor_id: ACTOR,
      cause: 'spoiled',
      occurred_from: 'a',
      occurred_to: 'b',
    })
  })
})
