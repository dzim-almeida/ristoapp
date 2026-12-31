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

  it.each(['/vendas/novo/pareamento', '/vendas/novo/conferencia'])('sends %s to the one page', async (path) => {
    // Sales 37 · case 19 (D5)
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/', component: { render: () => null }, children: salesRoutes }],
    })

    await router.push(path)

    expect(router.currentRoute.value.name).toBe('vendas-novo')
    expect(router.currentRoute.value.path).toBe('/vendas/novo')
  })

  it('keeps the whole module for the admin, the new posting included', () => {
    // Sales 37 · case 19: the guard of the parent applies to every child
    const [route] = salesRoutes
    expect(route!.meta).toMatchObject({ roles: ['admin'] })
    expect(route!.children!.every((child) => !child.meta?.roles)).toBe(true)
  })
})
