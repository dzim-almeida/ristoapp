import { describe, expect, it } from 'vitest'

import { movementsRoutes } from './route'

describe('movements route', () => {
  it('lets only admins and stockists in', () => {
    // Transactions 05 · case 01
    const [route] = movementsRoutes

    expect(route!.name).toBe('movimentacoes')
    expect(route!.meta?.roles).toEqual(['admin', 'stockist'])
  })
})
