import { describe, expect, it } from 'vitest'

import { toLossesParams } from '../service'
import { LOSSES_DEFAULTS, lossPeriodRange, readLossesQuery, toLossesQuery } from './losses-filters.schema'

const ACTOR = '99999999-9999-4999-8999-999999999999'

describe('losses filters in the URL (Transactions 20 §5.3)', () => {
  it('reads the keys of the tab, each falling back alone', () => {
    expect(readLossesQuery({})).toEqual(LOSSES_DEFAULTS)
    expect(
      readLossesQuery({ 'perda-busca': ' tomate ', pessoa: ACTOR, causa: 'dropped', 'perda-periodo': 'tudo', 'perda-pagina': '3' }),
    ).toEqual({ search: 'tomate', actorId: ACTOR, cause: 'dropped', period: 'tudo', page: 3 })
    expect(readLossesQuery({ pessoa: 'x', causa: 'xpto', 'perda-periodo': 'ano', 'perda-pagina': '0' })).toEqual(LOSSES_DEFAULTS)
    // The movements keys are not the tab's
    expect(readLossesQuery({ busca: 'file', periodo: 'hoje', pagina: '2' })).toEqual(LOSSES_DEFAULTS)
  })

  it('writes only what differs from the defaults', () => {
    expect(toLossesQuery(LOSSES_DEFAULTS)).toEqual({})
    expect(toLossesQuery({ search: 'tomate', actorId: ACTOR, cause: 'other', period: 'hoje', page: 2 })).toEqual({
      'perda-busca': 'tomate',
      pessoa: ACTOR,
      causa: 'other',
      'perda-periodo': 'hoje',
      'perda-pagina': '2',
    })
  })

  it('turns the period into instants of the browser; "tudo" has none', () => {
    const now = new Date(2026, 11, 3, 14, 20)
    expect(lossPeriodRange('tudo', now)).toEqual({ occurredFrom: null, occurredTo: null })
    expect(lossPeriodRange('mes', now).occurredFrom).toBe(new Date(2026, 11, 1).toISOString())
    expect(lossPeriodRange('hoje', now)).toEqual({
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
