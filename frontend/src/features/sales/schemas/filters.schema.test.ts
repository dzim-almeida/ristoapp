import { describe, expect, it } from 'vitest'

import { readPostingsQuery, toPostingsQuery } from './filters.schema'

describe('postings filters in the URL', () => {
  it('reads every filter and writes it back', () => {
    // Sales 10 · case 02
    const filters = readPostingsQuery({ busca: ' VD-2026 ', situacao: 'cancelado', origem: 'manual', periodo: 'mes', pagina: '2' })

    expect(filters).toEqual({ search: 'VD-2026', status: 'reversed', source: 'manual', period: 'mes', page: 2 })
    expect(toPostingsQuery(filters)).toEqual({ busca: 'VD-2026', situacao: 'cancelado', origem: 'manual', periodo: 'mes', pagina: '2' })
    expect(readPostingsQuery({ situacao: 'confirmado', origem: 'arquivo', periodo: '90-dias' })).toMatchObject({
      status: 'confirmed',
      source: 'file',
      period: '90-dias',
    })
  })

  it('falls back field by field and leaves the defaults out', () => {
    // Sales 10 · case 02
    const filters = readPostingsQuery({ situacao: 'x', origem: 'caixa', periodo: 'ano', pagina: '0', busca: 'y'.repeat(130) })

    expect(filters).toEqual({ search: 'y'.repeat(120), status: null, source: null, period: null, page: 1 })
    expect(toPostingsQuery(readPostingsQuery({}))).toEqual({})
    expect(readPostingsQuery({ situacao: ['estornado', 'confirmado'] }).status).toBe('reversed')
  })

  it('reads "cancelado" and the old "estornado", and writes "cancelado"', () => {
    // Sales 21 · case 4 (D4)
    expect(readPostingsQuery({ situacao: 'cancelado' }).status).toBe('reversed')
    expect(readPostingsQuery({ situacao: 'estornado' }).status).toBe('reversed')
    expect(toPostingsQuery({ search: '', status: 'reversed', source: null, period: null, page: 1 })).toEqual({ situacao: 'cancelado' })
  })
})
