import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { authRoutes, installAuthGuard } from './route'
import { authService } from './service'
import { useAuthStore } from './store'
import type { AuthResponse, Role } from './types'

const stub = { render: () => null }

function makeRouter(): Router {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: stub },
      { path: '/login', name: 'login', component: stub, meta: { guestOnly: true, title: 'Entrar' } },
      { path: '/cadastro', name: 'register', component: stub, meta: { guestOnly: true } },
      { path: '/acesso-negado', name: 'forbidden', component: stub },
      { path: '/estoque', name: 'stock', component: stub, meta: { title: 'Estoque' } },
      { path: '/admin', name: 'admin', component: stub, meta: { roles: ['admin'] } },
      {
        path: '/relatorios',
        meta: { roles: ['admin'] },
        children: [{ path: 'cmv', name: 'reports-cmv', component: stub }],
      },
    ],
  })
  installAuthGuard(router)
  return router
}

function authResponse(role: Role = 'admin'): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  }
}

function sessionInvalid(): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'SESSION_INVALID', message: 'x', field: null, details: [] } }
  const response = { status: 401, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

/** Session found by the refresh of the first navigation (page just opened). */
const withSession = (role: Role = 'admin') =>
  vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse(role))
const withoutSession = () => vi.spyOn(authService, 'refresh').mockRejectedValue(sessionInvalid())
const offline = () =>
  vi.spyOn(authService, 'refresh').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))

let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  router = makeRouter()
})

afterEach(() => {
  vi.restoreAllMocks()
})

const current = () => router.currentRoute.value

describe('authRoutes', () => {
  it('opens login and registration only without a session, and protects the rest', () => {
    const meta = Object.fromEntries(authRoutes.map((route) => [route.name, route.meta]))

    expect(meta.login).toMatchObject({ guestOnly: true, title: 'Entrar' })
    expect(meta.register).toMatchObject({ guestOnly: true, title: 'Cadastro' })
    expect(meta.forbidden).toEqual({ title: 'Acesso negado' })
  })
})

describe('installAuthGuard', () => {
  it('sends a protected route to the login with a redirect when there is no session', async () => {
    // case 07
    withoutSession()

    await router.push('/estoque')

    expect(current().name).toBe('login')
    expect(current().query).toEqual({ redirect: '/estoque' })
  })

  it('sends home to the login without a redirect', async () => {
    // case 08
    withoutSession()

    await router.push('/')

    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
  })

  it('lets a visitor open the registration', async () => {
    // case 09 — also the first navigation after F5: the session check must not move away
    withoutSession()

    await router.push('/cadastro')
    await flushPromises()

    expect(current().name).toBe('register')
  })

  it.each([
    ['case 10: no redirect', '/login', '/'],
    ['case 11: internal redirect', '/login?redirect=/estoque', '/estoque'],
    ['case 12: external redirect', '/login?redirect=https://x.com', '/'],
    ['protocol-relative redirect', '/login?redirect=//site-falso.com', '/'],
    ['registration', '/cadastro', '/'],
  ])('takes a logged-in user away from the guest pages (%s)', async (_name, target, expected) => {
    withSession()

    await router.push(target)

    expect(current().fullPath).toBe(expected)
  })

  it('shows "access denied" to a role outside the route roles', async () => {
    // case 13
    withSession('cook')

    await router.push('/admin')

    expect(current().name).toBe('forbidden')
  })

  it('lets an allowed role in', async () => {
    // case 14
    withSession('admin')

    await router.push('/admin')

    expect(current().name).toBe('admin')
  })

  it('applies the roles of a parent route to its children', async () => {
    // case 15
    withSession('stockist')

    await router.push('/relatorios/cmv')

    expect(current().name).toBe('forbidden')
  })

  it('protects a route without meta', async () => {
    // case 16
    withoutSession()

    await router.push('/acesso-negado')

    expect(current().name).toBe('login')
  })

  it('lets the navigation through when offline', async () => {
    // case 17
    offline()

    await router.push('/estoque')

    expect(current().name).toBe('stock')
    expect(useAuthStore().bootstrapError).toBe('offline')
  })

  it('sends to the login when the session drops on a protected route', async () => {
    // case 18
    withSession()
    await router.push('/estoque')

    useAuthStore().clearSession()
    await flushPromises()

    expect(current().name).toBe('login')
    expect(current().query).toEqual({ redirect: '/estoque' })
  })

  it('sends to the login without a redirect when the session drops at home', async () => {
    withSession()
    await router.push('/')

    useAuthStore().clearSession()
    await flushPromises()

    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
  })

  it('stays on a public route when the session drops', async () => {
    // case 19
    withoutSession()
    await router.push('/cadastro')
    const auth = useAuthStore()
    auth.setSession(authResponse())

    auth.clearSession()
    await flushPromises()

    expect(current().name).toBe('register')
  })

  it('sets the tab title', async () => {
    // case 20
    withoutSession()

    await router.push('/login')
    expect(document.title).toBe('Entrar | RistoApp')

    await router.push('/cadastro')
    expect(document.title).toBe('RistoApp')
  })

  it('makes one refresh call for many navigations right after the page opens', async () => {
    const refresh = withSession()

    await Promise.allSettled([router.push('/estoque'), router.push('/admin'), router.push('/')])
    await router.push('/estoque')

    expect(refresh).toHaveBeenCalledOnce()
    expect(current().name).toBe('stock')
  })

  it('never uses the next() callback', async () => {
    const guards = [] as ((...args: unknown[]) => unknown)[]
    vi.spyOn(router, 'beforeEach').mockImplementation((guard) => {
      guards.push(guard as (...args: unknown[]) => unknown)
      return () => {}
    })

    installAuthGuard(router)

    expect(guards.map((guard) => guard.length)).toEqual([1])
  })
})
