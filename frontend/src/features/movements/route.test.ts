import { describe, expect, it } from 'vitest'

import { MY_MOVEMENTS_ROUTE_NAME, movementsRoutes } from './route'

describe('movements route', () => {
  it('lets only admins and stockists in', () => {
    // Transactions 05 · case 01
    const [route] = movementsRoutes

    expect(route!.name).toBe('movimentacoes')
    expect(route!.meta?.roles).toEqual(['admin', 'stockist'])
  })

  it('opens "Minhas movimentações" to the cook only, in the place of Movimentações', () => {
    // Inventory 34 · case 3
    const mine = movementsRoutes.find((route) => route.name === MY_MOVEMENTS_ROUTE_NAME)!

    expect(mine.path).toBe('minhas-movimentacoes')
    expect(mine.meta?.roles).toEqual(['cook'])
    expect(mine.meta?.title).toBe('Minhas movimentações')
    expect(mine.meta?.nav?.order).toBe(movementsRoutes[0]!.meta?.nav?.order)
  })
})
