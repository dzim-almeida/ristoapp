import { ArrowLeftRight, Box, KeyRound, LayoutGrid, Lock, ShoppingCart, User } from '@lucide/vue'
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, defineComponent, h, nextTick, provide, type Component } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw, type Router } from 'vue-router'

import { http } from '@/shared/api/client'
import logoMarkUrl from '@/shared/assets/brand/logo-mark.svg'
import { BaseTooltipProvider } from '@/shared/components'

import indexHtml from '../../../../index.html?raw'
import AppFooter from './AppFooter.vue'
import AppSidebarContent from './AppSidebarContent.vue'
import AppSidebarUserCard from './AppSidebarUserCard.vue'
import MainLayout from './MainLayout.vue'
import ModuleUnderConstruction from './ModuleUnderConstruction.vue'
import NotFoundView from './NotFoundView.vue'
import { HOME_ROUTE_NAME, LOGOUT_ROUTE_NAME, SETTINGS_ROUTE_NAME } from './navigation'
import { CURRENT_USER, toCurrentUser, type CurrentUser } from './useCurrentUser'
import { useNavigation } from './useNavigation'
import { NOTIFICATIONS_ROUTE_NAME } from './useUnreadNotifications'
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
      // The bell of admin and stockist links to the notification center (Settings 06)
      { path: 'notificacoes', name: NOTIFICATIONS_ROUTE_NAME, component: empty, meta: { title: 'Notificações' } },
      // Configurações and its pages in the user menu, shaped as the real ones (NAV-03)
      {
        path: 'configuracoes',
        component: { template: '<RouterView />' },
        meta: { title: 'Configurações' },
        children: [
          { path: '', name: SETTINGS_ROUTE_NAME, component: empty },
          { path: 'perfil', name: 'perfil', component: empty, meta: { title: 'Meu Perfil', accountMenu: { icon: User, order: 10 } } },
          { path: 'senha', name: 'senha', component: empty, meta: { title: 'Senha e Segurança', accountMenu: { icon: Lock, order: 20 } } },
          {
            path: 'meu-pin',
            name: 'meu-pin',
            component: empty,
            meta: { title: 'Meu PIN', roles: ['cook'], accountMenu: { icon: KeyRound, order: 40 } },
          },
        ],
      },
    ],
  },
  { path: '/login', name: 'login', component: empty, meta: { title: 'Entrar' } },
  { path: '/sair', name: LOGOUT_ROUTE_NAME, component: empty, meta: { public: true } },
]

function fakeRouter(): Router {
  return createRouter({ history: createMemoryHistory(), routes: FAKE_ROUTES })
}

let listeners: ((event: { matches: boolean }) => void)[] = []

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

let mounted: VueWrapper | undefined

afterEach(() => {
  // Unmount before clearing the body: Vue needs the nodes to remove them
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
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
  it('maps the session user, with the role label and the restaurant name', () => {
    // NAV-03 revision 1
    expect(toCurrentUser({ name: 'Carlos André', email: 'carlos@ristoapp.com.br' }, 'admin', 'La Piazza')).toEqual({
      name: 'Carlos André',
      email: 'carlos@ristoapp.com.br',
      role: 'Administrador',
      accessRole: 'admin',
      companyName: 'La Piazza',
    })
  })

  it.each([
    ['stockist', 'Estoquista'],
    ['cook', 'Cozinheiro'],
    [null, null],
  ])('labels the role %s as %s', (accessRole, role) => {
    expect(toCurrentUser({ email: 'ana@ristoapp.com.br' }, accessRole).role).toBe(role)
  })
})

describe('useSidebar', () => {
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

const USER: CurrentUser = {
  name: 'Carlos André',
  email: 'carlos@ristoapp.com.br',
  role: 'Administrador',
  accessRole: 'admin',
  companyName: 'La Piazza',
}

/** Mounts a component with the router, the tooltip provider and the signed-in user, as the app does. */
async function mountWithLayoutContext(
  component: Component,
  { path = '/painel', user = USER, props = {} }: { path?: string; user?: CurrentUser | null; props?: object } = {},
): Promise<Router> {
  const router = fakeRouter()
  await router.push(path)
  const Wrapper = defineComponent(() => () => h(BaseTooltipProvider, null, () => h(component, props)))
  mounted = mount(Wrapper, {
    attachTo: document.body,
    global: {
      // The bell reads the unread count; no request leaves (the fetch is never configured here)
      plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
      provide: { [CURRENT_USER as symbol]: computed(() => user) },
    },
  })
  await flushPromises()
  return router
}

const byText = (selector: string, text: string) =>
  [...document.querySelectorAll<HTMLElement>(selector)].find((element) => element.textContent?.trim() === text)
const navLinks = () => [...document.querySelectorAll<HTMLAnchorElement>('nav[aria-label="Principal"] a')]
const button = (name: string) => document.querySelector<HTMLButtonElement>(`button[aria-label="${name}"]`)
const main = () => document.getElementById('conteudo')
const menuItems = () => [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())

async function openUserMenu(): Promise<void> {
  const trigger = document.querySelector<HTMLButtonElement>('button[aria-label^="Menu do usuário"]')!
  trigger.focus()
  trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
  await flushPromises()
}

describe('MainLayout', () => {
  beforeEach(() => {
    localStorage.clear()
    mockScreen(true)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('marks only the current module as active', async () => {
    // UI-03 case 16 (AppSidebarNav)
    await mountWithLayoutContext(MainLayout, { path: '/compras' })

    const current = navLinks().filter((link) => link.getAttribute('aria-current') === 'page')
    expect(current.map((link) => link.textContent?.trim())).toEqual(['Compras'])
  })

  it('shows the fixed sidebar and a single main navigation on desktop', async () => {
    // UI-03 case 19
    await mountWithLayoutContext(MainLayout)

    expect(document.querySelector('aside[aria-label="Menu lateral"]')).not.toBeNull()
    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(document.querySelectorAll('nav[aria-label="Principal"]')).toHaveLength(1)
  })

  it('collapses the sidebar, with tooltips on the items', async () => {
    // UI-03 case 20
    await mountWithLayoutContext(MainLayout)

    button('Recolher menu')!.click()
    await flushPromises()

    const toggle = button('Expandir menu')!
    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    expect(document.querySelector('aside')!.classList.contains('w-18')).toBe(true)
    navLinks()[1]!.focus()
    await flushPromises()
    expect(document.querySelector('[role="tooltip"]')?.textContent).toBe('Estoque')
  })

  it('uses the drawer below 1024 px', async () => {
    // UI-03 case 21
    mockScreen(false)
    await mountWithLayoutContext(MainLayout)

    expect(document.querySelector('aside')).toBeNull()
    expect(navLinks()).toHaveLength(0)
    const open = button('Abrir menu')!
    expect(open.getAttribute('aria-expanded')).toBe('false')

    open.click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
    expect(navLinks()).toHaveLength(4)
    expect(open.getAttribute('aria-expanded')).toBe('true')
  })

  it('closes the drawer after choosing an item and focuses the content', async () => {
    // UI-03 case 22
    mockScreen(false)
    const router = await mountWithLayoutContext(MainLayout)
    // Focused first, as with the keyboard: the drawer would give the focus back to it
    button('Abrir menu')!.focus()
    button('Abrir menu')!.click()
    await flushPromises()

    byText('nav[aria-label="Principal"] a', 'Compras')!.click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('compras')
    await vi.waitFor(() => expect(document.querySelector('[role="dialog"]')).toBeNull())
    await vi.waitFor(() => expect(document.activeElement).toBe(main()))
    // Reka gives the focus back in a setTimeout: it must not leave the content
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(document.activeElement).toBe(main())
  })

  it('swaps the drawer for the fixed sidebar at 1024 px', async () => {
    // UI-03 case 23
    mockScreen(false)
    await mountWithLayoutContext(MainLayout)
    button('Abrir menu')!.click()
    await flushPromises()

    resizeTo(true)
    await flushPromises()

    await vi.waitFor(() => expect(document.querySelector('[role="dialog"]')).toBeNull())
    expect(document.querySelector('aside[aria-label="Menu lateral"]')).not.toBeNull()
  })

  it('moves the focus to the content on every page change', async () => {
    // UI-03 case 24
    const router = await mountWithLayoutContext(MainLayout)

    await router.push('/estoque')
    await flushPromises()

    expect(document.activeElement).toBe(main())
  })

  it('does not move the focus on the first load', async () => {
    // UI-03 case 25
    await mountWithLayoutContext(MainLayout)

    expect(document.activeElement).not.toBe(main())
  })

  it('starts with the skip link', async () => {
    // UI-03 case 26
    await mountWithLayoutContext(MainLayout)

    const first = document.querySelector('a[href], button, [tabindex]:not([tabindex="-1"])')!
    expect(first.textContent?.trim()).toBe('Pular para o conteúdo')
    expect(first.getAttribute('href')).toBe('#conteudo')
  })

  it('has a disabled bell without a notification dot for the cook', async () => {
    // UI-03 case 27 (AppHeader), changed by Settings 06: admin and stockist get the active bell
    await mountWithLayoutContext(MainLayout, { user: { ...USER, role: 'Cozinheiro', accessRole: 'cook' } })

    const bell = button('Notificações (em breve)')!
    expect(bell.getAttribute('aria-disabled')).toBe('true')
    expect(bell.children).toHaveLength(1) // only the icon
  })

  it('opens the user menu with the name, the e-mail, the role and the account items', async () => {
    // UI-03 case 28, changed by NAV-03 (case 8): no theme selector
    await mountWithLayoutContext(MainLayout)
    await openUserMenu()

    const menu = document.querySelector('[role="menu"]')!
    expect(menu.textContent).toContain('Carlos André')
    expect(menu.textContent).toContain('carlos@ristoapp.com.br')
    expect(menu.querySelector('[data-part="role"]')?.textContent?.trim()).toBe('Administrador')
    expect(menu.querySelectorAll('[role="menuitemradio"]')).toHaveLength(0)
    expect(menuItems()).toEqual(['Meu Perfil', 'Senha e Segurança', 'Configurações', 'Sair'])
    expect(byText('[role="menuitem"]', 'Configurações')!.getAttribute('href')).toBe('/configuracoes')
    expect(byText('[role="menuitem"]', 'Sair')!.getAttribute('href')).toBe('/sair')
  })

  it('adds Meu PIN to the user menu of the cook', async () => {
    // NAV-03 case 8
    await mountWithLayoutContext(MainLayout, { user: { ...USER, role: 'Cozinheiro', accessRole: 'cook' } })
    await openUserMenu()

    expect(menuItems()).toEqual(['Meu Perfil', 'Senha e Segurança', 'Configurações', 'Meu PIN', 'Sair'])
  })

  it('shows the fixed footer', async () => {
    // UI-03 case 31 (AppFooter)
    vi.stubEnv('VITE_TERMS_URL', '/termos.html')
    vi.stubEnv('VITE_SUPPORT_URL', 'https://example.com/suporte')
    await mountWithLayoutContext(AppFooter)

    const footer = document.querySelector('footer')!
    expect(footer.textContent).toContain(`RistoApp Management System © ${new Date().getFullYear()}`)
    expect(byText('footer a', 'Termos')?.getAttribute('href')).toBe('/termos.html')
    expect(footer.textContent).toContain('Ajuda')
    expect(footer.textContent).not.toContain('Servidor Online')
    vi.unstubAllEnvs()
  })
})

describe('AppSidebarUserCard', () => {
  it('shows the initials, the name of the user and the restaurant', async () => {
    // NAV-03 case 7 (decision 8)
    await mountWithLayoutContext(AppSidebarUserCard)

    const card = document.querySelector('[data-part="user-card"]')!
    expect(card.textContent).toContain('CA')
    expect(card.textContent).toContain('Carlos André')
    expect(card.textContent).toContain('La Piazza')
    expect(card.textContent).not.toContain('carlos@ristoapp.com.br')
  })

  it('shows the e-mail without a name and leaves out the missing restaurant', async () => {
    // UI-03 case 29, changed by NAV-03: the second line is the restaurant
    await mountWithLayoutContext(AppSidebarUserCard, { user: { ...USER, name: '', companyName: null } })

    const card = document.querySelector('[data-part="user-card"]')!
    expect(card.textContent?.trim()).toBe('carlos@ristoapp.com.br')
  })
})

describe('AppSidebarContent', () => {
  const logos = () => [...document.querySelectorAll('img[alt="RistoApp"]')]

  it('shows the mark instead of the logo when collapsed', async () => {
    // UI-03 case 32
    await mountWithLayoutContext(AppSidebarContent, { props: { collapsed: true } })

    expect(logos()).toHaveLength(1)
    expect(logos()[0]!.getAttribute('src')).toBe(logoMarkUrl)
    expect(logos()[0]!.getAttribute('width')).toBe('32')
    expect(logos()[0]!.getAttribute('height')).toBe('32')
  })

  it('scrolls only the menu items, between the fixed logo and the user card', async () => {
    // The menu grew past short screens: the logo and the card stay, the items scroll
    await mountWithLayoutContext(AppSidebarContent)

    const scroll = document.querySelector<HTMLElement>('[data-part="sidebar-scroll"]')!
    expect(scroll.classList).toContain('overflow-y-auto')
    expect(scroll.querySelector('nav[aria-label="Principal"]')).not.toBeNull()
    expect(scroll.querySelector('img[alt="RistoApp"]')).toBeNull()
    const footer = document.querySelector('[data-part="sidebar-footer"]')!
    expect(footer.textContent?.trim().length).toBeGreaterThan(0)
    expect(scroll.contains(footer)).toBe(false)
  })

  it('fades the edge only where items are hidden', async () => {
    await mountWithLayoutContext(AppSidebarContent)
    const scroll = document.querySelector<HTMLElement>('[data-part="sidebar-scroll"]')!
    Object.defineProperty(scroll, 'scrollHeight', { value: 600, configurable: true })
    Object.defineProperty(scroll, 'clientHeight', { value: 300, configurable: true })

    scroll.dispatchEvent(new Event('scroll'))
    await nextTick()
    expect([scroll.dataset.fadeTop, scroll.dataset.fadeBottom]).toEqual([undefined, ''])

    scroll.scrollTop = 150
    scroll.dispatchEvent(new Event('scroll'))
    await nextTick()
    expect([scroll.dataset.fadeTop, scroll.dataset.fadeBottom]).toEqual(['', ''])

    scroll.scrollTop = 300
    scroll.dispatchEvent(new Event('scroll'))
    await nextTick()
    expect([scroll.dataset.fadeTop, scroll.dataset.fadeBottom]).toEqual(['', undefined])
  })

  it('shows the full logo when expanded', async () => {
    // UI-03 case 33
    await mountWithLayoutContext(AppSidebarContent)

    expect(logos()).toHaveLength(1)
    expect(logos()[0]!.getAttribute('src')).not.toBe(logoMarkUrl)
    expect(logos()[0]!.getAttribute('width')).toBe('166')
  })
})

describe('ModuleUnderConstruction', () => {
  it('names the module in an h1 and leads back to the dashboard', async () => {
    // NAV-01 case 14
    const router = await mountWithLayoutContext(ModuleUnderConstruction, { path: '/estoque' })

    expect(document.querySelector('h1')?.textContent?.trim()).toBe('Estoque em desenvolvimento')
    // The module icon, the same as the sidebar's
    expect(document.querySelector('[aria-hidden="true"] svg')?.classList.toString()).toContain('lucide-box')
    byText('button', 'Voltar ao Painel')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(HOME_ROUTE_NAME)
  })

  it('has no way back on the dashboard itself', async () => {
    // NAV-01 case 15
    await mountWithLayoutContext(ModuleUnderConstruction, { path: '/painel' })

    expect(document.querySelector('h1')?.textContent?.trim()).toBe('Painel em desenvolvimento')
    expect(byText('button', 'Voltar ao Painel')).toBeUndefined()
  })

  it('falls back to a generic title and warns without meta.title', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await mountWithLayoutContext(ModuleUnderConstruction, { path: '/sem-titulo' })

    expect(document.querySelector('h1')?.textContent?.trim()).toBe('Módulo em desenvolvimento')
    expect(warn).toHaveBeenCalled()
  })
})

describe('NotFoundView', () => {
  it('says the page was not found and leads back to the dashboard', async () => {
    // NAV-01 case 16
    const router = await mountWithLayoutContext(NotFoundView, { path: '/estoque' })

    expect(document.querySelector('h1')?.textContent?.trim()).toBe('Página não encontrada')
    expect(document.body.textContent).toContain('O endereço acessado não existe ou foi alterado.')
    byText('button', 'Voltar ao Painel')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(HOME_ROUTE_NAME)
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

describe('notification bell (Settings 06 §4.3)', () => {
  const summary = (unread: number) => ({ data: { success: true, data: { total: unread + 1, unread, read: 1 } } })
  const bell = () => document.querySelector<HTMLAnchorElement>('a[data-part="bell"]')

  beforeEach(() => mockScreen(true))

  it('links the admin to the center, with the dot and the count in the label', async () => {
    // Case 8
    const get = vi.spyOn(http, 'get').mockResolvedValue(summary(2))
    await mountWithLayoutContext(MainLayout)

    expect(get).toHaveBeenCalledWith('/settings/notifications/summary')
    expect(bell()!.getAttribute('href')).toBe('/notificacoes')
    expect(bell()!.getAttribute('aria-label')).toBe('Notificações (2 não lidas)')
    expect(bell()!.querySelector('[data-part="unread-dot"]')).not.toBeNull()
  })

  it('shows no dot without unread notifications nor when the count fails', async () => {
    vi.spyOn(http, 'get').mockResolvedValueOnce(summary(0))
    await mountWithLayoutContext(MainLayout, { user: { ...USER, role: 'Estoquista', accessRole: 'stockist' } })
    expect(bell()!.getAttribute('aria-label')).toBe('Notificações')
    expect(bell()!.querySelector('[data-part="unread-dot"]')).toBeNull()
    mounted!.unmount()

    vi.spyOn(http, 'get').mockRejectedValueOnce(new Error('offline'))
    await mountWithLayoutContext(MainLayout)
    expect(bell()!.getAttribute('aria-label')).toBe('Notificações')
    expect(bell()!.querySelector('[data-part="unread-dot"]')).toBeNull()
    expect(document.querySelector('[role="alert"]')).toBeNull()
  })

  it('keeps the bell of the cook disabled, without asking for the count', async () => {
    // Case 9
    const get = vi.spyOn(http, 'get')
    await mountWithLayoutContext(MainLayout, { user: { ...USER, role: 'Cozinheiro', accessRole: 'cook' } })

    expect(bell()).toBeNull()
    expect(button('Notificações (em breve)')!.getAttribute('aria-disabled')).toBe('true')
    expect(get).not.toHaveBeenCalled()
  })

  it('shows the bell as active on the center', async () => {
    // Case 10
    vi.spyOn(http, 'get').mockResolvedValue(summary(0))
    await mountWithLayoutContext(MainLayout)
    expect(bell()!.getAttribute('aria-current')).toBeNull()
    mounted!.unmount()

    await mountWithLayoutContext(MainLayout, { path: '/notificacoes' })
    expect(bell()!.getAttribute('aria-current')).toBe('page')
    expect(bell()!.className).toContain('bg-primary-soft')
  })
})
