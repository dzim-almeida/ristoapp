import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { AD_HOC_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { CATEGORIES, GROUP_OPTIONS, RESPONSIBLES, SELECTION_PREVIEW } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import AdHocView from './AdHocView.vue'

const GROUPS = [
  ...GROUP_OPTIONS,
  { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Carnes e Aves', description: null, item_count: 8 },
]

function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.categoryOptions, CATEGORIES)
  client.setQueryData(stockCountKeys.groupOptions, GROUPS)
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'groups', group_ids: GROUPS.map((group) => group.id) }), SELECTION_PREVIEW)
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'all' }), { item_count: 212, skipped_inactive: 0, groups: [], too_large: false })
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'categories', category_ids: [CATEGORIES[0]!.id] }), {
    item_count: 1240,
    skipped_inactive: 0,
    groups: [],
    too_large: true,
  })
  return client
}

function signIn(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: RESPONSIBLES[2]!.id, name: 'Carla Lima', email: 'carla@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

const meta = {
  title: 'StockCount/AdHocView',
  component: AdHocView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof AdHocView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role): Story {
  return {
    decorators: [
      () => {
        signIn(role)
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
            void router.replace({ name: AD_HOC_ROUTE_NAME })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient() },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 14 · Grupos, with the three groups chosen. */
export const Grupos: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    for (const group of GROUPS) await userEvent.click(await canvas.findByRole('checkbox', { name: group.name }))
    await expect(await canvas.findByText('3 insumos aparecem em mais de um grupo e entram uma vez.')).toBeVisible()
  },
}
/** Frame 14-1 · Todos os insumos. */
export const Todos: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('radio', { name: 'Todos os insumos' }))
    await expect(await within(canvasElement).findByText('212 insumos ativos')).toBeVisible()
  },
}
/** Frame 19 · a selection over the limit (Categorias). */
export const GrandeDemais: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    await userEvent.click(await canvas.findByRole('radio', { name: 'Categorias' }))
    await userEvent.click(await canvas.findByRole('checkbox', { name: CATEGORIES[0]!.name }))
    await expect(await canvas.findByText('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')).toBeVisible()
  },
}
/** Frame 14 · Itens, empty search. */
export const Itens: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('radio', { name: 'Itens' }))
  },
}
/** The stockist: responsible and modality locked (D4). */
export const Estoquista = screen('stockist')
/** Stock-Count 13 · tablet: the summary at the top. */
export const Tablet = onViewport(Grupos, 'tablet')
/** Stock-Count 13 · phone: the four scopes in 2×2 and the fixed bar. */
export const Celular = onViewport(Grupos, 'phone')
