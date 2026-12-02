import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { computed, h, provide } from 'vue'
import { RouterView, useRouter } from 'vue-router'

import { useAuthStore } from './features/auth/store'
import { routes } from './router'
import MainLayout from './shared/layout/MainLayout/MainLayout.vue'
import { CURRENT_USER, toCurrentUser } from './shared/layout/MainLayout/useCurrentUser'
import { SIDEBAR_STORAGE_KEY } from './shared/layout/MainLayout/useSidebar'

// The real routes of the signed-in area (NAV-01), under /app: the Storybook router
// already has its own "/". Kept at the root of src/, like router.ts, because they
// join shared/ and features/ (decision of NAV-01 revision 3)
const shellChildren = routes.find((route) => route.path === '/')!.children!

/**
 * The app context of main.ts, without data: the sidebar opens the built modules
 * (Estoque, Configurações), which read the session and use queries. Storybook never
 * calls configureSession, so every request fails before leaving the browser and those
 * pages show their load error. Their screens with data live in the feature stories.
 */
function withAppContext(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore(pinia)
  auth.setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  // The layout reads the user as main.ts provides it: the same session, one source
  provide(CURRENT_USER, computed(() => (auth.user ? toCurrentUser(auth.user, auth.role, auth.company?.trade_name ?? null) : null)))
  provide(VUE_QUERY_CLIENT, new QueryClient({ defaultOptions: { queries: { retry: false } } }))
}

const VIEWPORTS = {
  desktop: { name: 'Desktop 1280 × 1024', styles: { width: '1280px', height: '1024px' }, type: 'desktop' },
  phone: { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' },
}

const meta = {
  title: 'Layout/AppShell',
  parameters: {
    layout: 'fullscreen',
    viewport: { options: VIEWPORTS },
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  globals: { viewport: { value: 'desktop', isRotated: false } },
  // A module still under construction: a built one (Estoque) needs its own session and
  // query data, which belong to the stories of its feature
  args: { path: '/app/movimentacoes' },
  render: (args) => ({
    setup() {
      const router = useRouter()
      if (!router.getRoutes().some((route) => route.path === '/app')) {
        router.addRoute({ path: '/app', component: RouterView, children: shellChildren })
      }
      try {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, 'false')
      } catch {
        // Storage unavailable: the sidebar starts expanded anyway
      }
      withAppContext()
      void router.replace(args.path)
      return () => h(MainLayout)
    },
  }),
} satisfies Meta<{ path: string }>

export default meta
type Story = StoryObj<typeof meta>

/** A module that does not exist yet: its icon, "{Módulo} em desenvolvimento" and the way back. */
export const ModuleUnderConstruction: Story = {}

/** The dashboard: the same notice, without "Voltar ao Painel" (NAV-01 D5). */
export const DashboardUnderConstruction: Story = { args: { path: '/app/painel' } }

export const NotFound: Story = { args: { path: '/app/qualquer-coisa' } }

export const ModuleUnderConstructionPhone: Story = {
  globals: { viewport: { value: 'phone', isRotated: false } },
}

export const NotFoundPhone: Story = {
  args: { path: '/app/qualquer-coisa' },
  globals: { viewport: { value: 'phone', isRotated: false } },
}

/** A page of a settings group: the way back, the group, the title, the actions and the tabs (NAV-03). */
export const SettingsGroupPage: Story = { args: { path: '/app/configuracoes/dispositivos' } }

/** The team: a settings page without tabs, with its action next to the title (NAV-03, decision 3). */
export const SettingsTeamPage: Story = { args: { path: '/app/configuracoes/equipe' } }

export const SettingsGroupPagePhone: Story = {
  args: { path: '/app/configuracoes/dispositivos' },
  globals: { viewport: { value: 'phone', isRotated: false } },
}
