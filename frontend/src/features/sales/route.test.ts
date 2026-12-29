import { Receipt } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { salesRoutes } from './route'

describe('sales route', () => {
  it('lets only admins in, between Movimentações and Contagem', () => {
    // Sales 10 · case 04
    const [route] = salesRoutes

    expect(route!.path).toBe('vendas')
    expect(route!.name).toBe('vendas')
    expect(route!.meta).toMatchObject({ title: 'Vendas', roles: ['admin'], nav: { icon: Receipt, order: 35 } })
  })

  it('sends the old shortfalls link to the history with the notice', async () => {
    // Sales 21 · case 16
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/', component: { render: () => null }, children: salesRoutes }],
    })

    await router.push('/vendas/divergencias')

    expect(router.currentRoute.value.name).toBe('vendas-historico')
    expect(router.currentRoute.value.query).toEqual({ aviso: 'divergencias' })
  })
})
