import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed } from 'vue'
import { createMemoryHistory, RouterView, type Router, type RouteRecordRaw, type RouteLocationNormalized } from 'vue-router'

import { HOME_BY_ROLE } from './features/auth/constants'
import { installAuthGuard } from './features/auth/route'
import { DEVICE_PRODUCTION_HOME_ROUTE_NAME } from './features/production/route'
import { authService } from './features/auth/service'
import { purchaseService, supplierService } from './features/purchasing/service'
import type { AuthResponse } from './features/auth/types'
import { CHUNK_RELOAD_KEY, createAppRouter, NOT_FOUND_ROUTE_NAME, routes, scrollBehavior } from './router'
import { DEVICE_HOME_ROUTE_NAME, HOME_ROUTE_NAME } from './shared/layout/MainLayout/navigation'
import { CURRENT_USER } from './shared/layout/MainLayout/useCurrentUser'
import { useNavigation } from './shared/layout/MainLayout/useNavigation'

const SESSION: AuthResponse = {
  access_token: 'access-1',
  token_type: 'bearer',
  user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
}

function sessionInvalid(): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'SESSION_INVALID', message: 'x', field: null, details: [] } }
  const response = { status: 401, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

const withSession = () => vi.spyOn(authService, 'refresh').mockResolvedValue(SESSION)
const withoutSession = () => vi.spyOn(authService, 'refresh').mockRejectedValue(sessionInvalid())

/** The routes of the signed-in area (children of the MainLayout). */
const shellChildren = () => routes.find((route) => route.path === '/')!.children!
const ROLES = ['admin', 'stockist', 'cook'] as const
const moduleRoutes = () => shellChildren().filter((route) => route.meta?.nav)
/** The sidebar of a role, in its order: the routes without roles and the ones of the role. */
const menu = (role: 'admin' | 'stockist' | 'cook') =>
  moduleRoutes()
    .filter((route) => !route.meta?.roles || route.meta.roles.includes(role))
    .sort((a, b) => a.meta!.nav!.order - b.meta!.nav!.order)

/** Every `component: () => import(...)` of the routes, children included. */
function lazyPages(records: RouteRecordRaw[]): (() => Promise<unknown>)[] {
  return records.flatMap((record) => [
    ...(typeof record.component === 'function' ? [record.component as () => Promise<unknown>] : []),
    ...lazyPages(record.children ?? []),
  ])
}

// The first navigation would compile the real lazy pages inside the 5 s of a test: with
// the whole suite running it timed out now and then (docs/_shared/learn, router tests).
// They are compiled once here, with a time of their own, and the tests keep the real pages
beforeAll(async () => {
  await Promise.all(lazyPages(routes).map((load) => load()))
}, 60_000)

let router: Router
let reload: ReturnType<typeof vi.fn<(path: string) => void>>

beforeEach(() => {
  setActivePinia(createPinia())
  reload = vi.fn()
  router = createAppRouter(createMemoryHistory(), { reload })
  installAuthGuard(router)
  sessionStorage.clear()
})

afterEach(() => {
  vi.restoreAllMocks()
})

const current = () => router.currentRoute.value

describe('routes', () => {
  it('has the nine modules with name, title, icon and an order unique for each role', () => {
    // NAV-01 case 01; Tech-spec 05 adds Fichas Técnicas, Production 04 adds Produções, Sales 10 adds
    // Vendas. Transactions 21 takes out Minhas movimentações: the cook has no movements item (§6)
    const modules = moduleRoutes()

    expect(modules).toHaveLength(9)
    for (const route of modules) {
      expect(route.name).toBeTruthy()
      expect(route.meta?.title).toBeTruthy()
      expect(route.meta?.nav?.icon).toBeTruthy()
    }
    for (const role of ['admin', 'stockist', 'cook'] as const) {
      const orders = menu(role).map((route) => route.meta!.nav!.order)
      expect(new Set(orders).size).toBe(orders.length)
    }
  })

  it('orders the sidebar as in the Figma', () => {
    // NAV-01 case 02; Production 04 · case 14
    const labels = menu('admin').map((route) => route.meta!.title)

    expect(labels).toEqual(['Painel', 'Estoque', 'Fichas Técnicas', 'Produções', 'Movimentações', 'Vendas', 'Contagem', 'Compras', 'Configurações'])
  })

  it('gives the cook Estoque (Inventory 41), Contagem (Stock-Count 57) and no movements item (Transactions 21 §6)', () => {
    // Inventory 41 §6 puts Estoque back in the cook's menu; Transactions 21 takes out "Minhas movimentações"
    expect(menu('cook').map((route) => route.meta!.title)).toEqual(['Estoque', 'Fichas Técnicas', 'Produções', 'Contagem'])
    expect(menu('stockist').map((route) => route.meta!.title)).toContain('Movimentações')
  })

  it('loads every page and the layout on demand', () => {
    // NAV-01 case 03
    const shell = routes.find((route) => route.path === '/')!
    const lazy = [shell, ...shellChildren().filter((route) => 'component' in route && route.name !== HOME_ROUTE_NAME)]

    for (const route of lazy) expect(typeof route.component).toBe('function')
  })

  it('has "/" as HOME_ROUTE_NAME, out of the sidebar', () => {
    // NAV-01 case 04, revised by NAV-03
    const home = shellChildren().find((route) => route.name === HOME_ROUTE_NAME)

    expect(home?.path).toBe('')
    expect(home?.meta?.nav).toBeUndefined()
  })

  it.each(ROLES)('has the home of the %s in their sidebar', (role) => {
    // NAV-03 case 06: protects against renaming a route
    expect(menu(role).map((route) => route.name)).toContain(HOME_BY_ROLE[role])
  })

  it('gives the Painel item to the admin only', () => {
    // NAV-03 case 07
    const withDashboard = ROLES.filter((role) => menu(role).some((route) => route.meta!.title === 'Painel'))

    expect(withDashboard).toEqual(['admin'])
  })
})

describe('router', () => {
  it.each(ROLES)('sends "/" to the home of the %s', async (role) => {
    // NAV-01 case 05, by role since NAV-03
    vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role } })

    await router.push('/')

    expect(current().matched.map((record) => record.name)).toContain(HOME_BY_ROLE[role])
  })

  it('shows "Início › Painel" on the dashboard', async () => {
    // NAV-03 case 08
    withSession()
    await router.push('/')

    const breadcrumb = mount({ setup: () => useNavigation(), render: () => null }, { global: { plugins: [router] } }).vm.breadcrumb

    expect(breadcrumb).toEqual([{ label: 'Início', to: { name: HOME_ROUTE_NAME } }, { label: 'Painel' }])
  })

  it('opens the Painel with the period of the address (Dashboard 15 · case 13)', async () => {
    withSession()

    await router.push('/painel?periodo=ano&ano=2026')

    expect(current()).toMatchObject({ name: 'painel-visao-geral', query: { periodo: 'ano', ano: '2026' } })
    // By the name of the module, as the menu and the breadcrumb do
    await router.push({ name: 'painel', query: { periodo: 'ultimo-ciclo' } })
    expect(current()).toMatchObject({ name: 'painel-visao-geral', query: { periodo: 'ultimo-ciclo' } })
  })

  it.each(['insumos', 'pratos', 'precos', 'fornecedores'])('opens /painel/%s for the admin only (Dashboard 15 · case 13)', async (path) => {
    withSession()
    await router.push(`/painel/${path}`)
    expect(current().name).toBe(`painel-${path}`)

    setActivePinia(createPinia())
    vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role: 'stockist' } })
    const other = createAppRouter(createMemoryHistory(), { reload })
    installAuthGuard(other)
    await other.push(`/painel/${path}`)
    expect(other.currentRoute.value.name).toBe('forbidden')
  })

  it('gives the cook the Contagem item, which opens his counts (Stock-Count 57 · case 07)', async () => {
    // Stock-Count 57 revises the decision 13 of the Stock-Count 07: the cook counts his own cards
    const contagem = moduleRoutes().find((route) => route.meta?.title === 'Contagem')!
    expect(contagem.meta?.roles).toEqual(['admin', 'stockist', 'cook'])
    expect(menu('cook').map((route) => route.meta!.title)).toContain('Contagem')
    vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role: 'cook' } })

    await router.push('/contagem')

    expect(current().path).toBe('/contagem/minhas')
  })

  it.each(['admin', 'stockist', 'cook'] as const)('sends the %s to the not-found page in /minhas-movimentacoes, which is gone', async (role) => {
    // Transactions 21 §6: the old link falls into the not-found page of the app
    vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role } })

    await router.push('/minhas-movimentacoes')

    expect(current().name).toBe(NOT_FOUND_ROUTE_NAME)
  })

  it('opens Contagem on the overview for the stockist', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role: 'stockist' } })

    await router.push('/contagem')

    expect(current().name).toBe('contagem-visao-geral')
  })

  it('sends a module to the login with the way back when there is no session', async () => {
    // NAV-01 case 06
    withoutSession()

    await router.push('/estoque')

    expect(current().name).toBe('login')
    expect(current().query).toEqual({ redirect: '/estoque' })
  })

  it('sends "/" to the login without a way back when there is no session', async () => {
    withoutSession()

    await router.push('/')

    expect(current().name).toBe('login')
    expect(current().query).toEqual({})
  })

  it('takes a signed-in user from the login to the dashboard', async () => {
    // NAV-01 case 07 (the login screen itself: useLogin.test.ts)
    withSession()

    await router.push('/login')

    expect(current().matched.map((record) => record.name)).toContain(HOME_BY_ROLE.admin)
  })

  it('shows the not found page inside the layout for an unknown address', async () => {
    // NAV-01 case 08
    withSession()

    await router.push('/qualquer-coisa')

    expect(current().name).toBe(NOT_FOUND_ROUTE_NAME)
    expect(current().matched[0]!.path).toBe('/')
  })

  it('keeps the login page working', async () => {
    // NAV-01 case 09
    withoutSession()

    await router.push('/login')

    expect(current().name).toBe('login')
  })

  it('sets the tab title of each page', async () => {
    // NAV-01 case 10
    withSession()

    await router.push('/compras')
    expect(document.title).toBe('Compras · RistoApp')

    await router.push('/qualquer-coisa')
    expect(document.title).toBe('Página não encontrada · RistoApp')
  })

  it('titles the public pages the same way', async () => {
    withoutSession()

    await router.push('/login')

    expect(document.title).toBe('Entrar · RistoApp')
  })

  it('restores the position on back and goes to the top otherwise', () => {
    // NAV-01 case 11
    const to = current()
    const saved = { left: 0, top: 480 }

    expect(scrollBehavior(to, to, saved)).toBe(saved)
    expect(scrollBehavior(to, to, null)).toEqual({ top: 0 })
    expect(scrollBehavior({ ...to, hash: '#conteudo' }, to, null)).toEqual({ el: '#conteudo' })
  })

  const at = (path: string) => router.resolve(path) as unknown as RouteLocationNormalized
  const scroll = (from: string, to: string) => scrollBehavior(at(to), at(from), null)

  it.each([
    ['the overview', '/contagem'],
    ['the review', '/contagem/execucoes/e1/conferencia'],
    ['the result', '/contagem/execucoes/e1/resultado'],
    ['the measurement', '/contagem/execucoes/e1/grupos/g1'],
    ['the card of the cook', '/contagem/minhas/e1/cartoes/c1'],
  ])('keeps the position when %s is filtered (NAV-01, Revisão 8)', (_screen, path) => {
    expect(scroll(path, `${path}?grupo=a`)).toBe(false)
    expect(scroll(`${path}?grupo=a`, `${path}?grupo=b`)).toBe(false)
    expect(scroll(`${path}?grupo=a`, path)).toBe(false)
    // A filter from page 2 also drops the page: still the same place
    expect(scroll(`${path}?pagina=2`, `${path}?grupo=a`)).toBe(false)
    // Another page of the same list starts at the top
    expect(scroll(path, `${path}?pagina=2`)).toEqual({ top: 0 })
    expect(scroll(`${path}?grupo=a&pagina=2`, `${path}?grupo=a&pagina=3`)).toEqual({ top: 0 })
  })

  it('goes to the top on another path of the count and on a query change outside the count', () => {
    expect(scroll('/contagem', '/contagem/execucoes/e1/resultado?grupo=a')).toEqual({ top: 0 })
    expect(scroll('/contagem/execucoes/e1/grupos/g1', '/contagem/execucoes/e1/grupos/g2')).toEqual({ top: 0 })
    expect(scroll('/estoque', '/estoque?busca=a')).toEqual({ top: 0 })
    expect(scroll('/movimentacoes?pagina=2', '/movimentacoes?busca=a')).toEqual({ top: 0 })
  })
})

describe('device area', () => {
  it('opens /dispositivo without a user session and never goes to the login', async () => {
    // NAV-02 · case 3
    withoutSession()

    await router.push('/dispositivo')

    // The home of the device is its production overview (Production 19)
    expect(current().name).toBe(DEVICE_PRODUCTION_HOME_ROUTE_NAME)
    expect(current().matched[0]!.name).toBe(DEVICE_HOME_ROUTE_NAME)
    expect(current().meta).toMatchObject({ device: true, public: true })
  })

  it('keeps an unknown device address in the device area', async () => {
    // NAV-02 · case 4
    withoutSession()

    await router.push('/dispositivo/qualquer')

    expect(current().name).toBe(DEVICE_PRODUCTION_HOME_ROUTE_NAME)
    expect(current().matched[0]!.path).toBe('/dispositivo')
  })

  it('keeps the device routes out of the signed-in area', () => {
    expect(shellChildren().some((route) => route.meta?.device)).toBe(false)
  })

  it('orders the device menu as the A01: Ler etiqueta, Produções, Lotes e Validade, Insumos, Fichas Técnicas (no Movimentações)', async () => {
    // Operational 10 · case 29
    const menu = router
      .getRoutes()
      .filter((record) => record.meta.device && record.meta.nav && typeof record.name === 'string')
      .sort((a, b) => a.meta.nav!.order - b.meta.nav!.order)
      .map((record) => record.meta.title)
    expect(menu).toEqual(['Ler etiqueta', 'Produções', 'Lotes e Validade', 'Insumos', 'Fichas Técnicas'])

    // Lotes moved out of Produções; the names did not change (D5)
    withoutSession()
    await router.push('/dispositivo/lotes')
    expect(current().name).toBe('dispositivo-producao-lotes')
  })
})

describe('missing page file after a deploy', () => {
  function addBrokenRoute(): void {
    router.addRoute({
      path: '/quebrada',
      meta: { public: true },
      component: () => Promise.reject(new TypeError('Failed to fetch dynamically imported module: /assets/x.js')),
    })
  }

  it('reloads the address once and marks it', async () => {
    // NAV-01 case 12
    withoutSession()
    addBrokenRoute()

    await router.push('/quebrada').catch(() => {})

    expect(sessionStorage.getItem(CHUNK_RELOAD_KEY)).toBe('1')
    expect(reload).toHaveBeenCalledWith('/quebrada')
  })

  it('does not reload again when it already did', async () => {
    // NAV-01 case 13
    withoutSession()
    addBrokenRoute()
    sessionStorage.setItem(CHUNK_RELOAD_KEY, '1')

    await router.push('/quebrada').catch(() => {})

    expect(reload).not.toHaveBeenCalled()
  })

  it('frees the reload after a page loads', async () => {
    withoutSession()
    sessionStorage.setItem(CHUNK_RELOAD_KEY, '1')

    await router.push('/login')

    expect(sessionStorage.getItem(CHUNK_RELOAD_KEY)).toBeNull()
  })

  it('ignores other navigation errors', async () => {
    withoutSession()
    router.addRoute({
      path: '/erro',
      meta: { public: true },
      component: () => Promise.reject(new Error('Unexpected')),
    })

    await router.push('/erro').catch(() => {})

    expect(reload).not.toHaveBeenCalled()
  })
})

describe('MainLayout with the real routes', () => {
  let mounted: VueWrapper | undefined

  beforeEach(() => {
    // jsdom has no matchMedia: a desktop screen
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: true,
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
    }))
  })

  afterEach(() => {
    mounted?.unmount()
    mounted = undefined
    document.body.innerHTML = ''
    vi.unstubAllGlobals()
  })

  async function open(path: string, accessRole: 'admin' | 'stockist' | null = null): Promise<void> {
    // The purchase list loads its page when it opens and links to 'compras-nova', a route Purchasing 06 adds (Purchasing 05 D9)
    if (!router.hasRoute('compras-nova')) router.addRoute({ path: '/compras/nova', name: 'compras-nova', component: { render: () => null } })
    vi.spyOn(purchaseService, 'listPurchases').mockResolvedValue({ data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } })
    if (accessRole === 'stockist') vi.spyOn(authService, 'refresh').mockResolvedValue({ ...SESSION, company: { ...SESSION.company, role: 'stockist' } })
    else withSession()
    await router.push(path)
    mounted = mount(RouterView, {
      attachTo: document.body,
      global: {
        plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
        provide: { [CURRENT_USER as symbol]: computed(() => ({ ...SESSION.user, role: null, accessRole })) },
      },
    })
    await vi.waitFor(() => expect(document.querySelector('main')).not.toBeNull())
    await vi.waitFor(() => expect(document.querySelector('main h1')).not.toBeNull())
    await flushPromises()
  }

  const activeItems = () =>
    [...document.querySelectorAll('nav[aria-label="Principal"] a[aria-current="page"]')].map((link) =>
      link.textContent?.trim(),
    )
  const breadcrumb = () =>
    [...document.querySelectorAll('nav[aria-label="Caminho de navegação"] li')].map((item) => item.textContent?.trim())

  it('marks the open module in the sidebar and in the breadcrumb', async () => {
    // NAV-01 case 17; Transactions 05 case 18: /movimentacoes is no longer provisional
    await open('/compras', 'admin') // the item is for admin and stockist (Purchasing 05)

    expect(activeItems()).toEqual(['Compras'])
    expect(breadcrumb()).toEqual(['Início', 'Compras'])
    expect(document.querySelector('main h1')?.textContent?.trim()).toBe('Compras') // Purchasing 05: no longer the placeholder
  })

  it('opens the suppliers inside Compras for the stockist, with Compras active (Purchasing 14 · case 17)', async () => {
    vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue({ data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } })

    await open('/compras/fornecedores', 'stockist')

    expect(document.querySelector('main h1')?.textContent?.trim()).toBe('Fornecedores')
    expect(activeItems()).toEqual(['Compras'])
    expect(breadcrumb()).toEqual(['Início', 'Compras', 'Fornecedores'])
    expect(document.title).toBe('Fornecedores · RistoApp')
  })

  it('keeps Painel active in its lists (Dashboard 15 · case 13)', async () => {
    await open('/painel/pratos', 'admin')

    expect(document.querySelector('main h1')?.textContent?.trim()).toBe('Pratos')
    expect(activeItems()).toEqual(['Painel'])
    expect(breadcrumb()).toEqual(['Início', 'Painel', 'Pratos'])
    expect(document.title).toBe('Pratos · RistoApp')
  })

  it('has no active item on the not found page', async () => {
    // NAV-01 case 18
    await open('/qualquer-coisa')

    expect(activeItems()).toEqual([])
    expect(breadcrumb()).toEqual(['Início', 'Página não encontrada'])
  })
})
