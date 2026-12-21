import { ClipboardList } from '@lucide/vue'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import type { RouteLocationNormalized } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'

import {
  EXECUTION_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  NEW_COUNT_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  STOCK_COUNT_ROUTE_NAME,
} from './constants'
import { requireAdmin, stockCountRoutes } from './route'

function signIn(role: Role): void {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
}

beforeEach(() => {
  setActivePinia(createPinia())
})

describe('stock-count route', () => {
  it('opens to admins and stockists and redirects to the overview', () => {
    // Stock-Count 07 · case 01
    const [route] = stockCountRoutes

    expect(route!.path).toBe('contagem')
    expect(route!.name).toBe(STOCK_COUNT_ROUTE_NAME)
    expect(route!.redirect).toEqual({ name: OVERVIEW_ROUTE_NAME })
    expect(route!.meta).toMatchObject({
      title: 'Contagem',
      roles: ['admin', 'stockist'],
      nav: { icon: ClipboardList, order: 40 },
    })
    expect(route!.children?.find((child) => child.name === OVERVIEW_ROUTE_NAME)?.path).toBe('')
  })

  it('lets the admin through requireAdmin and sends the stockist to the overview', () => {
    // Stock-Count 07 · case 02
    const to = {} as RouteLocationNormalized
    const from = {} as RouteLocationNormalized

    signIn('admin')
    expect(requireAdmin(to, from, () => {})).toBe(true)

    signIn('stockist')
    expect(requireAdmin(to, from, () => {})).toEqual({ name: OVERVIEW_ROUTE_NAME })
  })

  it('has no routine or group screens, and opens the new count to both roles', () => {
    // Stock-Count 54 · case 17, Stock-Count 55 · case 35
    const children = stockCountRoutes[0]!.children!
    const names = children.map((child) => child.name)
    const route = (name: string) => children.find((child) => child.name === name)!

    for (const removed of ['contagem-grupos', 'contagem-grupo-novo', 'contagem-grupo-editar', 'contagem-rotina-nova', 'contagem-rotina', 'contagem-rotina-editar']) {
      expect(names).not.toContain(removed)
    }
    expect(route(NEW_COUNT_ROUTE_NAME)).toMatchObject({ path: 'nova', meta: { title: 'Nova Contagem' } })
    expect(names).not.toContain('contagem-avulsa')
    expect(route(NEW_COUNT_ROUTE_NAME).beforeEnter).toBeUndefined()
  })

  it('opens the progress and the measurement to both roles', () => {
    // Stock-Count 10 · case 45
    const children = stockCountRoutes[0]!.children!
    const route = (name: string) => children.find((child) => child.name === name)!

    expect(route(EXECUTION_ROUTE_NAME)).toMatchObject({ path: 'execucoes/:executionId', meta: { title: 'Progresso' } })
    expect(route(MEASURE_ROUTE_NAME)).toMatchObject({ path: 'execucoes/:executionId/grupos/:groupId', meta: { title: 'Medição' } })
    expect(route(EXECUTION_ROUTE_NAME).beforeEnter).toBeUndefined()
    expect(route(MEASURE_ROUTE_NAME).beforeEnter).toBeUndefined()
  })

  it('opens the review only to the admin', () => {
    // Stock-Count 11 · case 40
    const review = stockCountRoutes[0]!.children!.find((child) => child.name === REVIEW_ROUTE_NAME)!
    expect(review).toMatchObject({ path: 'execucoes/:executionId/conferencia', meta: { title: 'Conferência' }, beforeEnter: requireAdmin })
  })

  it('opens the result to both roles', () => {
    // Stock-Count 12 · case 33
    const result = stockCountRoutes[0]!.children!.find((child) => child.name === RESULT_ROUTE_NAME)!
    expect(result).toMatchObject({ path: 'execucoes/:executionId/resultado', meta: { title: 'Resultado' } })
    expect(result.beforeEnter).toBeUndefined()
  })
})

