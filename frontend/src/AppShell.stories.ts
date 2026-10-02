import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { computed, h, provide } from 'vue'
import { RouterView, useRouter } from 'vue-router'

import { routes } from './router'
import MainLayout from './shared/layout/MainLayout/MainLayout.vue'
import { CURRENT_USER, type CurrentUser } from './shared/layout/MainLayout/useCurrentUser'
import { SIDEBAR_STORAGE_KEY } from './shared/layout/MainLayout/useSidebar'

// The real routes of the signed-in area (NAV-01), under /app: the Storybook router
// already has its own "/". Kept at the root of src/, like router.ts, because they
// join shared/ and features/ (decision of NAV-01 revision 3)
const shellChildren = routes.find((route) => route.path === '/')!.children!

const USER: CurrentUser = { name: 'Carlos André', email: 'carlos@ristoapp.com.br', role: null, accessRole: 'admin' }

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
  args: { path: '/app/estoque' },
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
      provide(CURRENT_USER, computed(() => USER))
      void router.replace(args.path)
      return () => h(MainLayout)
    },
  }),
} satisfies Meta<{ path: string }>

export default meta
type Story = StoryObj<typeof meta>

/** A module that does not exist yet: its icon, "{Módulo} em desenvolvimento" and the way back. */
export const InventoryUnderConstruction: Story = {}

/** The dashboard: the same notice, without "Voltar ao Painel" (NAV-01 D5). */
export const DashboardUnderConstruction: Story = { args: { path: '/app/painel' } }

export const NotFound: Story = { args: { path: '/app/qualquer-coisa' } }

export const InventoryUnderConstructionPhone: Story = {
  globals: { viewport: { value: 'phone', isRotated: false } },
}

export const NotFoundPhone: Story = {
  args: { path: '/app/qualquer-coisa' },
  globals: { viewport: { value: 'phone', isRotated: false } },
}
