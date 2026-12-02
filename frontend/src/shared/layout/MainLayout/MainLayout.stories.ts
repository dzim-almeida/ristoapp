import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { ArrowLeftRight, Box, ClipboardList, LayoutGrid, Settings, ShoppingCart } from '@lucide/vue'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { expect, userEvent, waitFor, within } from 'storybook/test'
import { computed, defineComponent, h, provide } from 'vue'
import { RouterView, useRoute, useRouter, type RouteRecordRaw } from 'vue-router'

import MainLayout from './MainLayout.vue'
import { HOME_ROUTE_NAME, LOGOUT_ROUTE_NAME } from './navigation'
import { CURRENT_USER, type CurrentUser } from './useCurrentUser'
import { SIDEBAR_STORAGE_KEY } from './useSidebar'
import { NOTIFICATION_SUMMARY_KEY, NOTIFICATIONS_ROUTE_NAME } from './useUnreadNotifications'

// A fictitious page: the title of the route in an <h1>, as every page has (NAV-01 §8)
const FakePage = defineComponent(() => {
  const route = useRoute()
  return () => h('h1', { class: 'font-heading text-2xl font-semibold text-text' }, route.meta.title)
})

// The six routes of NAV-01 §3, fictitious until NAV-01 gives the real ones
const FAKE_ROUTES: RouteRecordRaw[] = [
  {
    path: '/app',
    component: RouterView,
    children: [
      { path: 'painel', name: HOME_ROUTE_NAME, component: FakePage, meta: { title: 'Painel', nav: { icon: LayoutGrid, order: 10 } } },
      { path: 'estoque', name: 'estoque', component: FakePage, meta: { title: 'Estoque', nav: { icon: Box, order: 20 } } },
      { path: 'movimentacoes', name: 'movimentacoes', component: FakePage, meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 } } },
      { path: 'contagem', name: 'contagem', component: FakePage, meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 } } },
      { path: 'compras', name: 'compras', component: FakePage, meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 } } },
      { path: 'configuracoes', name: 'configuracoes', component: FakePage, meta: { title: 'Configurações', nav: { icon: Settings, order: 60 } } },
      // Opened by the bell, outside the menu (Settings 06)
      { path: 'notificacoes', name: NOTIFICATIONS_ROUTE_NAME, component: FakePage, meta: { title: 'Notificações' } },
    ],
  },
  { path: '/sair', name: LOGOUT_ROUTE_NAME, component: FakePage },
]

const USER: CurrentUser = {
  name: 'Carlos André',
  email: 'carlos@ristoapp.com.br',
  role: 'Administrador',
  accessRole: 'admin',
  companyName: 'La Piazza',
}

// Frame sizes of the plan: Figma desktop, tablet (iPad) and phone
const VIEWPORTS = {
  desktop: { name: 'Desktop 1280 × 1024', styles: { width: '1280px', height: '1024px' }, type: 'desktop' },
  tablet: { name: 'Tablet 768 × 1024', styles: { width: '768px', height: '1024px' }, type: 'tablet' },
  phone: { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' },
}

interface LayoutArgs {
  path: string
  user: CurrentUser
  collapsed: boolean
  /** Unread notifications of the bell (Settings 06). */
  unread: number
}

const meta = {
  title: 'Layout/MainLayout',
  parameters: {
    layout: 'fullscreen',
    viewport: { options: VIEWPORTS },
    // Drawer, menu and tooltips are teleported to <body> (UI-02 §12)
    a11y: {
      context: 'body',
      config: { rules: [{ id: 'region', enabled: false }] },
    },
  },
  globals: { viewport: { value: 'desktop', isRotated: false } },
  args: { path: '/app/configuracoes', user: USER, collapsed: false, unread: 0 },
  render: (args) => ({
    setup() {
      const router = useRouter()
      for (const route of FAKE_ROUTES) {
        if (!router.hasRoute(route.name ?? '') && !router.getRoutes().some((r) => r.path === route.path)) {
          router.addRoute(route)
        }
      }
      // The preference is per browser: set it for every story (UI-03 R6)
      try {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, String(args.collapsed))
      } catch {
        // Storage unavailable: the sidebar starts expanded
      }
      provide(CURRENT_USER, computed(() => args.user))
      // The bell summary from the cache: the story never calls the API
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(NOTIFICATION_SUMMARY_KEY, { total: args.unread + 1, unread: args.unread, read: 1 })
      provide(VUE_QUERY_CLIENT, client)
      void router.replace(args.path)
      return () => h(MainLayout)
    },
  }),
} satisfies Meta<LayoutArgs>

export default meta
type Story = StoryObj<typeof meta>

/** Compare side by side with the Figma frame "Layout (Light)" (1280 × 1024). */
export const Desktop: Story = {}

/** Collapsed sidebar (72 px) with the mark in place of the logo; tooltips on the items. */
export const DesktopCollapsed: Story = { args: { collapsed: true } }

/** The bell with two unread notifications: red dot, "Notificações (2 não lidas)" (Settings 06 §4.3). */
export const SinoComNaoLidas: Story = { args: { unread: 2 } }

/** On the notification center: the bell in its active state. */
export const SinoNaCentral: Story = { args: { path: '/app/notificacoes', unread: 2 } }

/** Dashboard: the breadcrumb shows only "Início". */
export const Dashboard: Story = { args: { path: '/app/painel' } }

export const Tablet: Story = { globals: { viewport: { value: 'tablet', isRotated: false } } }

export const TabletDrawerOpen: Story = {
  globals: { viewport: { value: 'tablet', isRotated: false } },
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Abrir menu' }))
    await waitFor(() => expect(within(document.body).getByRole('dialog')).toBeTruthy())
  },
}

/** Below 640 px the header shows only the page title; the footer stacks. */
export const Phone: Story = { globals: { viewport: { value: 'phone', isRotated: false } } }

export const PhoneDrawerOpen: Story = {
  globals: { viewport: { value: 'phone', isRotated: false } },
  play: TabletDrawerOpen.play,
}

/** No name nor restaurant: the card shows only the e-mail; the menu has no role badge. */
export const UserWithoutName: Story = { args: { user: { ...USER, name: '', role: null, companyName: null } } }

export const LongName: Story = {
  args: {
    user: {
      name: 'Maria Aparecida dos Santos Figueiredo Albuquerque',
      email: 'maria.aparecida.figueiredo.albuquerque@restaurante-exemplo.com.br',
      role: 'Administrador',
      accessRole: 'admin',
      companyName: 'Cantina e Trattoria Bella Vista do Alto da Serra',
    },
  },
}

export const UserMenuOpen: Story = {
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: /Menu do usuário/ }))
    await waitFor(() => expect(within(document.body).getByRole('menu')).toBeTruthy())
  },
}
