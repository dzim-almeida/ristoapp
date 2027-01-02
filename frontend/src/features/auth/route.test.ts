import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type RouteRecordRaw, type Router } from 'vue-router'

import { LOGOUT_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import { authRoutes, installAuthGuard } from './route'
import { authService } from './service'
import { useAuthStore } from './store'
import type { AuthResponse, Role } from './types'

const stub = { render: () => null }

function makeRouter(): Router {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'inicio', component: stub },
      {
        path: '/painel',
        name: 'painel',
        redirect: { name: 'painel-visao-geral' },
        meta: { roles: ['admin'] },
        children: [
          { path: '', name: 'painel-visao-geral', component: stub },
          { path: 'pratos', name: 'painel-pratos', component: stub },
        ],
      },
      { path: '/producao', name: 'producao', component: stub },
      { path: '/login', name: 'login', component: stub, meta: { guestOnly: true, title: 'Entrar' } },
      { path: '/cadastro', name: 'register', component: stub, meta: { guestOnly: true } },
      { path: '/acesso-negado', name: 'forbidden', component: stub },
      authRoutes.find((route) => route.name === LOGOUT_ROUTE_NAME)!,
      // The real route with its beforeEnter; the lazy view would load the whole screen
      { ...authRoutes.find((route) => route.name === 'change-password')!, component: stub } as RouteRecordRaw,
      { ...authRoutes.find((route) => route.name === 'recover-password')!, component: stub } as RouteRecordRaw,
      { path: '/estoque', name: 'estoque', component: stub, meta: { title: 'Estoque' } },
      { path: '/admin', name: 'admin', component: stub, meta: { roles: ['admin'] } },
      {
        path: '/relatorios',
        meta: { roles: ['admin'] },
        children: [{ path: 'cmv', name: 'reports-cmv', component: stub }],
      },
      // A child narrower than its parent (Inventory 34: Estoque for admin and stockist, Categorias admin only)
      {
        path: '/insumos',
        meta: { roles: ['admin', 'stockist'] },
        children: [
          { path: '', name: 'items', component: stub },
          { path: 'categorias', name: 'items-categories', component: stub, meta: { roles: ['admin'] } },
        ],
      },
      // The shared device (operational decision 34): no user session there
      {
        path: '/dispositivo',
        meta: { device: true, public: true },
        children: [{ path: 'producao', name: 'device-production', component: stub, meta: { device: true, public: true } }],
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
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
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

  it('has a public logout route for the user menu (UI-03 revision 3)', () => {
    const logout = authRoutes.find((route) => route.name === LOGOUT_ROUTE_NAME)

    expect(logout?.path).toBe('/sair')
    expect(logout?.meta).toMatchObject({ public: true })
  })
})

describe('logout route', () => {
  it('ends the session and goes to the login without a redirect', async () => {
    withSession()
    const logout = vi.spyOn(authService, 'logout').mockResolvedValue()
    await router.push('/estoque')
    expect(current().name).toBe('estoque')

    await router.push({ name: LOGOUT_ROUTE_NAME })
    await flushPromises()

    expect(logout).toHaveBeenCalledOnce()
    expect(useAuthStore().isAuthenticated).toBe(false)
    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
  })

  it('does not let the session watch send the user back to the page they left', async () => {
    // The session drops while the navigation to /sair is still pending: the guard's
    // watch must not turn it into /login?redirect=/estoque
    withSession()
    vi.spyOn(authService, 'logout').mockImplementation(() => new Promise((resolve) => setTimeout(resolve, 20)))
    await router.push('/estoque')
    const replace = vi.spyOn(router, 'replace')

    await router.push({ name: LOGOUT_ROUTE_NAME })
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 30))
    expect(replace).not.toHaveBeenCalled()
    await flushPromises()

    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
  })

  it('goes to the login without a session, with no redirect back to the logout', async () => {
    withoutSession()
    vi.spyOn(authService, 'logout').mockResolvedValue()

    await router.push('/sair')
    await flushPromises()

    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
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
    ['case 10: no redirect', '/login', '/painel'],
    ['case 11: internal redirect', '/login?redirect=/estoque', '/estoque'],
    ['case 12: external redirect', '/login?redirect=https://x.com', '/painel'],
    ['protocol-relative redirect', '/login?redirect=//site-falso.com', '/painel'],
    ['registration', '/cadastro', '/painel'],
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

  // Inventory 34: the roles were joined, so the parent's widened the child's
  it.each([
    ['stockist', '/insumos', 'items'],
    ['stockist', '/insumos/categorias', 'forbidden'],
    ['cook', '/insumos', 'forbidden'],
    ['admin', '/insumos/categorias', 'items-categories'],
  ] as const)('asks every route of the path: %s in %s ends in %s', async (role, path, expected) => {
    withSession(role)

    await router.push(path)

    expect(current().name).toBe(expected)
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

    expect(current().name).toBe('estoque')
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

  it('comes back to the dashboard when the session drops there', async () => {
    withSession()
    await router.push('/')

    useAuthStore().clearSession()
    await flushPromises()

    expect(current().name).toBe('login')
    expect(current().query).toEqual({ redirect: '/painel' })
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

  it('never opens nor reads the user session on a device route', async () => {
    // Operational decision 34: the device area does not call the refresh, even with a session cookie
    const refresh = withSession()

    await router.push('/dispositivo/producao')

    expect(refresh).not.toHaveBeenCalled()
    expect(current().name).toBe('device-production')
    expect(useAuthStore().isAuthenticated).toBe(false)
  })

  it('opens the session when leaving the device area for the app', async () => {
    const refresh = withSession()
    await router.push('/dispositivo/producao')

    await router.push('/estoque')

    expect(refresh).toHaveBeenCalledOnce()
    expect(current().name).toBe('estoque')
  })

  it('makes one refresh call for many navigations right after the page opens', async () => {
    const refresh = withSession()

    await Promise.allSettled([router.push('/estoque'), router.push('/admin'), router.push('/')])
    await router.push('/estoque')

    expect(refresh).toHaveBeenCalledOnce()
    expect(current().name).toBe('estoque')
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

describe('home by role (NAV-03)', () => {
  const HOMES = [
    ['admin', 'painel-visao-geral'],
    ['stockist', 'estoque'],
    ['cook', 'producao'],
  ] as const

  it.each(HOMES)('opens "/" of the %s on %s', async (role, home) => {
    // case 01
    withSession(role)

    await router.push('/')

    expect(current().name).toBe(home)
  })

  it.each(HOMES)('takes the signed-in %s from the login to %s, unless a page is waiting', async (role, home) => {
    // case 02
    withSession(role)

    await router.push('/login')
    expect(current().name).toBe(home)

    await router.push('/login?redirect=/insumos')
    expect(current().name).toBe(role === 'cook' ? 'forbidden' : 'items')
  })

  it('sends "/" without a session to the login, with no redirect', async () => {
    // case 03
    withoutSession()

    await router.push('/')

    expect(current().fullPath).toBe('/login')
  })

  it.each([
    ['stockist', 'estoque'],
    ['cook', 'producao'],
  ] as const)('sends the %s from the dashboard to their home, and denies the other admin pages', async (role, home) => {
    // case 04
    withSession(role)

    await router.push('/painel')
    expect(current().name).toBe(home)

    // Dashboard 15 · case 13: only the first page was everyone's; the lists inside it are denied
    await router.push('/painel/pratos')
    expect(current().name).toBe('forbidden')

    await router.push('/admin')
    expect(current().name).toBe('forbidden')
  })

  it('opens the home of the role once the connection is back', async () => {
    // case 05 — App.vue repeats the navigation to the same address
    const refresh = offline()
    await router.push('/')
    expect(current().fullPath).toBe('/')

    refresh.mockResolvedValue(authResponse('cook'))
    await router.replace({ path: '/', force: true })

    expect(current().name).toBe('producao')
  })
})

describe('change-password route (Spec 15 §8.1)', () => {
  const step = { next_step: 'change_password' as const, challenge_token: 'step-token', expires_in: 600 }

  it('sends to the login without a step', async () => {
    // case 37
    withoutSession()

    await router.push('/nova-senha')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('passes the redirect on to the login', async () => {
    // case 38
    withoutSession()

    await router.push('/nova-senha?redirect=/estoque')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query).toEqual({ redirect: '/estoque' })
  })

  it('opens with a valid step and no session', async () => {
    // case 39
    withoutSession()
    await router.push('/login')
    useAuthStore().startPasswordChallenge(step, 'f@ristoapp.com.br')

    await router.push('/nova-senha')

    expect(router.currentRoute.value.name).toBe('change-password')
    expect(router.currentRoute.value.meta.title).toBe('Crie sua senha')
  })

  it('sends a signed-in user to the dashboard', async () => {
    // case 40
    withSession()

    await router.push('/nova-senha')

    expect(router.currentRoute.value.name).toBe('painel-visao-geral')
  })
})

describe('recover-password route (Auth 21)', () => {
  it('is open without a session, with its own title', async () => {
    // Auth 21 · case 43 (the title and the guestOnly meta; the h1 is in PasswordResetView.test.ts)
    withoutSession()

    await router.push('/recuperar-senha')
    await flushPromises()

    expect(current().name).toBe('recover-password')
    expect(current().meta.title).toBe('Recuperar senha')
    expect(authRoutes.find((route) => route.name === 'recover-password')?.meta).toMatchObject({ guestOnly: true })
  })

  it('sends a signed-in user to the dashboard', async () => {
    // Auth 21 · case 44
    withSession()

    await router.push('/recuperar-senha')
    await flushPromises()

    expect(current().name).toBe('painel-visao-geral')
  })
})
