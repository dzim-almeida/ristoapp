import { describe, expect, it } from 'vitest'

import { readOverviewQuery, toOverviewQuery } from './filters.schema'

const GROUP = '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80'
const PERSON = '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d'

describe('overview filters in the URL', () => {
  it('reads the Contagens tab by default, with its filters', () => {
    // Stock-Count 07 · case 04; Stock-Count 14 · case 11: the Contagens tab is the default
    const filters = readOverviewQuery({ origem: 'corretiva', situacao: 'concluida', periodo: 'mes', pagina: '2' })

    expect(filters.tab).toBe('executions')
    expect(filters.executions).toEqual({
      search: '',
      origin: 'correction',
      responsibleId: null,
      status: 'completed',
      period: 'month',
      page: 2,
    })
  })

  it('reads the routines tab', () => {
    const filters = readOverviewQuery({ aba: 'rotinas', busca: ' bebidas ', grupo: GROUP, frequencia: 'quinzenal', responsavel: PERSON, situacao: 'aguardando' })

    expect(filters.tab).toBe('routines')
    expect(filters.routines).toEqual({
      search: 'bebidas',
      groupId: GROUP,
      frequency: 'biweekly',
      responsibleId: PERSON,
      situation: 'awaiting_validation',
      page: 1,
    })
  })

  it('falls back to the default of each invalid value', () => {
    // Stock-Count 07 · case 04
    const filters = readOverviewQuery({
      aba: 'outra',
      grupo: 'not-a-uuid',
      frequencia: 'anual',
      situacao: 'pausada', // a routine situation, not a count status
      pagina: '-3',
    })

    expect(filters.tab).toBe('executions')
    expect(filters.executions).toEqual({ search: '', origin: null, responsibleId: null, status: null, period: null, page: 1 })
  })

  it('takes the first of a repeated parameter', () => {
    expect(readOverviewQuery({ aba: ['rotinas', 'contagens'] }).tab).toBe('routines')
    // An old link of the tab before Stock-Count 14 opens the same tab, now the default
    expect(readOverviewQuery({ aba: 'execucoes' }).tab).toBe('executions')
  })

  it('writes back what it reads, without the defaults', () => {
    // Stock-Count 07 · case 04: round trip
    const executions = { busca: 'CT-0031', origem: 'avulsa', responsavel: PERSON, situacao: 'em-andamento', periodo: '30-dias', pagina: '3' }
    const routines = { aba: 'rotinas', busca: 'carnes', grupo: GROUP, frequencia: 'diaria', responsavel: PERSON, situacao: 'pausada', pagina: '2' }

    expect(toOverviewQuery(readOverviewQuery(executions))).toEqual(executions)
    expect(toOverviewQuery(readOverviewQuery(routines))).toEqual(routines)
    expect(toOverviewQuery(readOverviewQuery({}))).toEqual({})
  })

  it('writes only the filters of the open tab', () => {
    const filters = readOverviewQuery({ periodo: 'hoje' })

    expect(toOverviewQuery({ ...filters, tab: 'routines' })).toEqual({ aba: 'rotinas' })
  })
})
