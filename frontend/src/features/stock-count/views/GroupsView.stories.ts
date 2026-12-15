import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { GROUPS_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { CATEGORIES, GROUPS, page } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { GroupListEntry } from '../types'
import GroupsView from './GroupsView.vue'

const NO_FILTERS = { search: '', categoryId: null, status: null, page: 1 }

function filledClient(groups: GroupListEntry[] | null): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  // null: the list is not cached and the request fails (no API in the Storybook)
  if (groups) client.setQueryData(stockCountKeys.groups(NO_FILTERS), page(groups))
  client.setQueryData(stockCountKeys.categoryOptions, CATEGORIES)
  return client
}

function withRole(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

function useGroupsRoutes(): void {
  const router = useRouter()
  if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
  for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
  void router.replace({ name: GROUPS_ROUTE_NAME })
}

const meta = {
  title: 'StockCount/GroupsView',
  component: GroupsView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof GroupsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(groups: GroupListEntry[] | null, role: Role = 'admin'): Story {
  return {
    decorators: [
      () => {
        withRole(role)
        return {
          components: { BaseTooltipProvider },
          setup: useGroupsRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(groups) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 3 · Grupos de Insumos — Lista (admin). */
export const Lista = screen(GROUPS)
/** Frame 10 · no group yet. */
export const Vazio = screen([])
/** Frame 10 · the list failed. */
export const Erro = screen(null)
/** Frame 13 · the stockist reads the list. */
export const Estoquista = screen(GROUPS, 'stockist')
/** Stock-Count 13 · phone: cards under the fixed search. */
export const Celular = onViewport(Lista, 'phone')
