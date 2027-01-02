import { ClipboardList } from '@lucide/vue'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type RouteLocationNormalized, type RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'

import {
  COOK_CARD_ROUTE_NAME,
  EXECUTION_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  MY_COUNTS_ROUTE_NAME,
  NEW_COUNT_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  STOCK_COUNT_ROUTE_NAME,
} from './constants'
import { requireAdmin, requireCook, requireMember, stockCountRoutes } from './route'

function signIn(role: Role): void {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

beforeEach(() => {
  setActivePinia(createPinia())
})

const stub = { render: () => null }
/** The module routes with stub screens, to run the guards and the redirects without loading the views. */
function guardedRouter() {
  const stubbed = (routes: RouteRecordRaw[]): RouteRecordRaw[] =>
    routes.map((route) => ({ ...route, component: stub, children: route.children ? stubbed(route.children) : undefined }) as RouteRecordRaw)
  return createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: stub, children: stubbed(stockCountRoutes) }] })
}
async function visit(role: Role, path: string): Promise<string> {
  signIn(role)
  const router = guardedRouter()
  await router.push(path)
  return router.currentRoute.value.path
}
const EXECUTION = '/contagem/execucoes/b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const CARD = '/contagem/minhas/b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e/cartoes/3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1'

describe('stock-count route', () => {
  it('opens to admins, stockists and the cook, and redirects by role', () => {
    // Stock-Count 07 · case 01; Stock-Count 57 · case 01
    const [route] = stockCountRoutes

    expect(route!.path).toBe('contagem')
    expect(route!.name).toBe(STOCK_COUNT_ROUTE_NAME)
    expect(route!.meta).toMatchObject({
      title: 'Contagem',
      roles: ['admin', 'stockist', 'cook'],
      nav: { icon: ClipboardList, order: 40 },
    })
    expect(route!.children?.find((child) => child.name === OVERVIEW_ROUTE_NAME)?.path).toBe('')
  })

  it('sends the cook to his counts from /contagem and the others to the overview', async () => {
    // Stock-Count 57 · case 02
    expect(await visit('cook', '/contagem')).toBe('/contagem/minhas')
    expect(await visit('admin', '/contagem')).toBe('/contagem')
    expect(await visit('stockist', '/contagem')).toBe('/contagem')
  })

  it('keeps the cook out of the progress, the measurement, the new count and the result', async () => {
    // Stock-Count 57 · case 03
    for (const path of ['/contagem/nova', EXECUTION, `${EXECUTION}/grupos/todos`, `${EXECUTION}/resultado`]) {
      expect(await visit('cook', path)).toBe('/contagem/minhas')
    }
    expect(await visit('stockist', EXECUTION)).toBe(EXECUTION)
  })

  it('sends the cook to his counts from the review, the report and the CMV', async () => {
    // Stock-Count 57 · case 04
    for (const path of [`${EXECUTION}/conferencia`, `${EXECUTION}/relatorio`, '/contagem/cmv', `/contagem/cmv/ciclos/b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e`]) {
      expect(await visit('cook', path)).toBe('/contagem/minhas')
    }
  })

  it('keeps admin and stockist out of the screens of the cook', async () => {
    // Stock-Count 57 · case 05
    for (const role of ['admin', 'stockist'] as const) {
      expect(await visit(role, '/contagem/minhas')).toBe('/contagem')
      expect(await visit(role, CARD)).toBe('/contagem')
    }
    expect(await visit('cook', CARD)).toBe(CARD)
  })

  it('guards by role', () => {
    // Stock-Count 57 · cases 04 and 06
    const to = {} as RouteLocationNormalized
    const from = {} as RouteLocationNormalized
    signIn('cook')
    expect(requireMember(to, from, () => {})).toEqual({ name: MY_COUNTS_ROUTE_NAME })
    expect(requireAdmin(to, from, () => {})).toEqual({ name: MY_COUNTS_ROUTE_NAME })
    expect(requireCook(to, from, () => {})).toBe(true)
    signIn('stockist')
    expect(requireMember(to, from, () => {})).toBe(true)
    expect(requireCook(to, from, () => {})).toEqual({ name: OVERVIEW_ROUTE_NAME })
  })

  it('names the screens of the cook', () => {
    const children = stockCountRoutes[0]!.children!
    expect(children.find((child) => child.name === MY_COUNTS_ROUTE_NAME)).toMatchObject({ path: 'minhas', meta: { title: 'Minhas contagens' }, beforeEnter: requireCook })
    expect(children.find((child) => child.name === COOK_CARD_ROUTE_NAME)).toMatchObject({
      path: 'minhas/:executionId/cartoes/:cardId',
      meta: { title: 'Grupo da contagem' },
      beforeEnter: requireCook,
    })
  })

  it('lets the admin through requireAdmin and sends the stockist to the overview', () => {
    // Stock-Count 07 · case 02
    const to = {} as RouteLocationNormalized
    const from = {} as RouteLocationNormalized

    signIn('admin')
    expect(requireAdmin(to, from, () => {})).toBe(true)

    signIn('stockist')
    expect(requireAdmin(to, from, () => {})).toEqual({ name: OVERVIEW_ROUTE_NAME })
    // Stock-Count 57 · case 06: the stockist in the CMV goes to the overview, as before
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
    expect(route(NEW_COUNT_ROUTE_NAME).beforeEnter).toBe(requireMember)
  })

  it('opens the progress and the measurement to admin and stockist', () => {
    // Stock-Count 10 · case 45
    const children = stockCountRoutes[0]!.children!
    const route = (name: string) => children.find((child) => child.name === name)!

    expect(route(EXECUTION_ROUTE_NAME)).toMatchObject({ path: 'execucoes/:executionId', meta: { title: 'Progresso' } })
    expect(route(MEASURE_ROUTE_NAME)).toMatchObject({ path: 'execucoes/:executionId/grupos/:groupId', meta: { title: 'Medição' } })
    expect(route(EXECUTION_ROUTE_NAME).beforeEnter).toBe(requireMember)
    expect(route(MEASURE_ROUTE_NAME).beforeEnter).toBe(requireMember)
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
    expect(result.beforeEnter).toBe(requireMember)
  })
})

