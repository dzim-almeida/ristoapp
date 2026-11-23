import { Receipt } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import { salesRoutes } from './route'

describe('sales route', () => {
  it('lets only admins in, between Movimentações and Contagem', () => {
    // Sales 10 · case 04
    const [route] = salesRoutes

    expect(route!.path).toBe('vendas')
    expect(route!.name).toBe('vendas')
    expect(route!.meta).toMatchObject({ title: 'Vendas', roles: ['admin'], nav: { icon: Receipt, order: 35 } })
  })
})
