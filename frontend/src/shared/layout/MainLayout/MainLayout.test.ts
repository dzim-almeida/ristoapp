import { ArrowLeftRight, Box, LayoutGrid, ShoppingCart } from '@lucide/vue'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, nextTick, provide } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw, type Router } from 'vue-router'

import indexHtml from '../../../../index.html?raw'
import { HOME_ROUTE_NAME } from './navigation'
import { toCurrentUser } from './useCurrentUser'
import { useNavigation } from './useNavigation'
import { createSidebar, SIDEBAR_CONTEXT, SIDEBAR_STORAGE_KEY, useSidebar, type SidebarContext } from './useSidebar'

const empty = { render: () => null }

/** Fictitious routes, out of order on purpose (UI-03 §13: the real ones come with NAV-01). */
const FAKE_ROUTES: RouteRecordRaw[] = [
  {
    path: '/',
    component: { template: '<RouterView />' },
    children: [
      { path: 'compras', name: 'compras', component: empty, meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 } } },
      { path: 'painel', name: HOME_ROUTE_NAME, component: empty, meta: { title: 'Painel', nav: { icon: LayoutGrid, order: 10 } } },
      {
        path: 'estoque',
        name: 'estoque',
        component: { template: '<RouterView />' },
        meta: { title: 'Estoque', nav: { icon: Box, order: 20 } },
        children: [{ path: 'itens/:id', name: 'estoque-item', component: empty, meta: { title: 'Item' } }],
      },
      { path: 'movimentacoes', name: 'movimentacoes', component: empty, meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 } } },
      { path: 'sem-titulo', name: 'sem-titulo', component: empty },
    ],
  },
  { path: '/login', name: 'login', component: empty, meta: { title: 'Entrar' } },
]

function fakeRouter(): Router {
  return createRouter({ history: createMemoryHistory(), routes: FAKE_ROUTES })
}

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  vi.restoreAllMocks()
})

/** Runs a composable inside a component with the router installed. */
async function withRouter<T>(path: string, composable: () => T): Promise<{ result: T; router: Router }> {
  const router = fakeRouter()
  await router.push(path)
  let result!: T
  mounted = mount(
    defineComponent({
      setup() {
        result = composable()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  return { result, router }
}

describe('useNavigation', () => {
  it('lists the routes with meta.nav in order', async () => {
    // UI-03 case 12
    const { result } = await withRouter('/painel', useNavigation)

    expect(result.items.value.map((item) => item.label)).toEqual(['Painel', 'Estoque', 'Movimentações', 'Compras'])
    expect(result.items.value[1]).toMatchObject({ name: 'estoque', icon: Box, to: { name: 'estoque' } })
  })

  it('keeps the module active in its child routes', async () => {
    // UI-03 case 13
    const { result } = await withRouter('/estoque/itens/42', useNavigation)

    expect(result.activeName.value).toBe('estoque')
  })

  it('shows only "Início" on the dashboard', async () => {
    // UI-03 case 14
    const { result } = await withRouter('/painel', useNavigation)

    expect(result.breadcrumb.value).toEqual([{ label: 'Início' }])
    expect(result.pageTitle.value).toBe('Início')
  })

  it('goes from "Início" to the current module', async () => {
    // UI-03 case 15
    const { result } = await withRouter('/estoque', useNavigation)

    expect(result.breadcrumb.value).toEqual([{ label: 'Início', to: { name: HOME_ROUTE_NAME } }, { label: 'Estoque' }])
    expect(result.pageTitle.value).toBe('Estoque')
  })

  it('adds every titled level, the last one without a link', async () => {
    const { result } = await withRouter('/estoque/itens/42', useNavigation)

    expect(result.breadcrumb.value).toEqual([
      { label: 'Início', to: { name: HOME_ROUTE_NAME } },
      { label: 'Estoque', to: { name: 'estoque' } },
      { label: 'Item' },
    ])
  })

  it('falls back to "Início" and warns when no route has a title', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    const { result } = await withRouter('/sem-titulo', useNavigation)

    expect(result.breadcrumb.value).toEqual([{ label: 'Início' }])
    expect(result.activeName.value).toBeUndefined()
    expect(warn).toHaveBeenCalled()
  })

  it('follows the route when it changes', async () => {
    const { result, router } = await withRouter('/painel', useNavigation)

    await router.push('/compras')

    expect(result.activeName.value).toBe('compras')
    expect(result.pageTitle.value).toBe('Compras')
  })
})

describe('toCurrentUser', () => {
  it('maps the session user, without a role until the roles module exists', () => {
    expect(toCurrentUser({ name: 'Carlos André', email: 'carlos@ristoapp.com.br' })).toEqual({
      name: 'Carlos André',
      email: 'carlos@ristoapp.com.br',
      role: null,
    })
  })
})

describe('useSidebar', () => {
  let listeners: ((event: { matches: boolean }) => void)[]

  /** jsdom has no matchMedia: each test says whether the screen is a desktop (UI-03 §13). */
  function mockScreen(desktop: boolean): void {
    listeners = []
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: desktop,
      media: query,
      addEventListener: (_: string, listener: (event: { matches: boolean }) => void) => listeners.push(listener),
      removeEventListener: (_: string, listener: (event: { matches: boolean }) => void) => {
        listeners = listeners.filter((item) => item !== listener)
      },
    }))
  }

  function resizeTo(desktop: boolean): void {
    for (const listener of listeners) listener({ matches: desktop })
  }

  beforeEach(() => {
    localStorage.clear()
    mockScreen(true)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  async function mountSidebar(path = '/painel'): Promise<{ sidebar: SidebarContext; router: Router }> {
    const { result, router } = await withRouter(path, () => {
      const sidebar = createSidebar()
      provide(SIDEBAR_CONTEXT, sidebar)
      return sidebar
    })
    return { sidebar: result, router }
  }

  it('keeps the collapsed preference across mounts', async () => {
    // UI-03 case 17
    const first = await mountSidebar()
    first.sidebar.toggle()
    await nextTick()
    expect(first.sidebar.collapsed.value).toBe(true)
    mounted!.unmount()
    mounted = undefined

    const second = await mountSidebar()

    expect(localStorage.getItem(SIDEBAR_STORAGE_KEY)).toBe('true')
    expect(second.sidebar.collapsed.value).toBe(true)
  })

  it('falls back to expanded when the storage throws', async () => {
    // UI-03 case 18
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('SecurityError')
    })
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('SecurityError')
    })

    const { sidebar } = await mountSidebar()
    expect(sidebar.collapsed.value).toBe(false)

    sidebar.toggle()
    await nextTick()
    expect(sidebar.collapsed.value).toBe(true)
  })

  it('opens the drawer instead of collapsing below 1024 px', async () => {
    mockScreen(false)
    const { sidebar } = await mountSidebar()

    expect(sidebar.isDesktop.value).toBe(false)
    sidebar.toggle()

    expect(sidebar.drawerOpen.value).toBe(true)
    expect(sidebar.collapsed.value).toBe(false)
  })

  it('closes the drawer when the route changes', async () => {
    mockScreen(false)
    const { sidebar, router } = await mountSidebar()
    sidebar.toggle()

    await router.push('/compras')
    await flushPromises()

    expect(sidebar.drawerOpen.value).toBe(false)
  })

  it('closes the drawer when the screen reaches 1024 px', async () => {
    mockScreen(false)
    const { sidebar } = await mountSidebar()
    sidebar.toggle()

    resizeTo(true)
    await nextTick()

    expect(sidebar.isDesktop.value).toBe(true)
    expect(sidebar.drawerOpen.value).toBe(false)
  })

  it('stops listening to the screen size when unmounted', async () => {
    await mountSidebar()
    expect(listeners).toHaveLength(1)

    mounted!.unmount()
    mounted = undefined

    expect(listeners).toHaveLength(0)
  })

  it('is shared through provide/inject', async () => {
    const router = fakeRouter()
    await router.push('/painel')
    let created: SidebarContext | undefined
    let injected: SidebarContext | undefined
    const Child = defineComponent({
      setup() {
        injected = useSidebar()
        return () => null
      },
    })

    mounted = mount(
      {
        components: { Child },
        setup() {
          created = createSidebar()
          provide(SIDEBAR_CONTEXT, created)
        },
        template: '<Child />',
      },
      { global: { plugins: [router] } },
    )

    expect(injected).toBe(created)
  })
})

describe('index.html', () => {
  it('links the three browser icons and no template icon', () => {
    // UI-03 case 34
    expect(indexHtml).toContain('<link rel="icon" href="/favicon.ico" sizes="32x32" />')
    expect(indexHtml).toContain('<link rel="icon" href="/favicon.svg" type="image/svg+xml" />')
    expect(indexHtml).toContain('<link rel="apple-touch-icon" href="/apple-touch-icon.png" />')
    expect(indexHtml).not.toContain('vite.svg')
  })
})
