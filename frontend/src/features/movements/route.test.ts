import { describe, expect, it } from 'vitest'

import { movementsRoutes } from './route'

describe('movements route', () => {
  it('lets only admins and stockists in', () => {
    // Transactions 05 · case 01
    const [route] = movementsRoutes

    expect(route!.name).toBe('movimentacoes')
    expect(route!.meta?.roles).toEqual(['admin', 'stockist'])
  })

  it('has no "Minhas movimentações" route: the cook has no movements item (Transactions 21 §6)', () => {
    // Transactions 21 case 07; the old link is the not-found page (router.test.ts)
    expect(movementsRoutes.map((route) => route.path)).toEqual(['movimentacoes', 'movimentacoes/importar'])
    expect(movementsRoutes[0]!.meta?.roles).toEqual(['admin', 'stockist'])
    expect(movementsRoutes[1]!.meta?.roles).toEqual(['admin', 'stockist'])
  })
})
