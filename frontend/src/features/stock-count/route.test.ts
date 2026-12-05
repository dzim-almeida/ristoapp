import { ClipboardList } from '@lucide/vue'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import type { RouteLocationNormalized } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'

import {
  AD_HOC_ROUTE_NAME,
  EXECUTION_ROUTE_NAME,
  GROUP_EDIT_ROUTE_NAME,
  GROUP_NEW_ROUTE_NAME,
  GROUPS_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  ROUTINE_EDIT_ROUTE_NAME,
  ROUTINE_NEW_ROUTE_NAME,
  ROUTINE_ROUTE_NAME,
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

  it('opens the groups list to both roles and the forms only to the admin', () => {
    // Stock-Count 08 · case 29
    const children = stockCountRoutes[0]!.children!
    const route = (name: string) => children.find((child) => child.name === name)!

    expect(route(GROUPS_ROUTE_NAME)).toMatchObject({ path: 'grupos', meta: { title: 'Grupos de Insumos' } })
    expect(route(GROUPS_ROUTE_NAME).beforeEnter).toBeUndefined()
    expect(route(GROUP_NEW_ROUTE_NAME)).toMatchObject({ path: 'grupos/novo', meta: { title: 'Criar Grupo' }, beforeEnter: requireAdmin })
    expect(route(GROUP_EDIT_ROUTE_NAME)).toMatchObject({ path: 'grupos/:groupId', meta: { title: 'Editar Grupo' }, beforeEnter: requireAdmin })
  })

  it('opens the routine detail and the ad hoc count to both roles, the routine forms only to the admin', () => {
    // Stock-Count 09 · case 41
    const children = stockCountRoutes[0]!.children!
    const route = (name: string) => children.find((child) => child.name === name)!

    expect(route(ROUTINE_NEW_ROUTE_NAME)).toMatchObject({ path: 'rotinas/nova', meta: { title: 'Nova Rotina' }, beforeEnter: requireAdmin })
    expect(route(ROUTINE_ROUTE_NAME)).toMatchObject({ path: 'rotinas/:routineId', meta: { title: 'Rotina' } })
    expect(route(ROUTINE_ROUTE_NAME).beforeEnter).toBeUndefined()
    expect(route(ROUTINE_EDIT_ROUTE_NAME)).toMatchObject({
      path: 'rotinas/:routineId/editar',
      meta: { title: 'Editar Rotina' },
      beforeEnter: requireAdmin,
    })
    expect(route(AD_HOC_ROUTE_NAME)).toMatchObject({ path: 'avulsa', meta: { title: 'Contagem Avulsa' } })
    expect(route(AD_HOC_ROUTE_NAME).beforeEnter).toBeUndefined()
    // The static segment comes before the parameter
    expect(children.findIndex((child) => child.name === ROUTINE_NEW_ROUTE_NAME)).toBeLessThan(
      children.findIndex((child) => child.name === ROUTINE_ROUTE_NAME),
    )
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

