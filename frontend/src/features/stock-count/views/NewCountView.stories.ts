import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_COUNT_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { ITEM_GROUP_OPTIONS, RESPONSIBLES, SELECTION_PREVIEW } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import NewCountView from './NewCountView.vue'

const GROUPS = ITEM_GROUP_OPTIONS

function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.itemGroupOptions, GROUPS)
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'item_groups', item_group_ids: GROUPS.map((group) => group.id) }), SELECTION_PREVIEW)
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'item_groups', item_group_ids: [GROUPS[0]!.id] }), {
    item_count: 1240,
    skipped_inactive: 0,
    groups: [{ ...SELECTION_PREVIEW.groups[0]!, item_count: 1240 }],
    too_large: true,
    closing: false,
  })
  client.setQueryData(stockCountKeys.selectionPreview({ scope: 'all' }), { ...SELECTION_PREVIEW, item_count: 212, skipped_inactive: 0, closing: true })
  return client
}

function signIn(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: RESPONSIBLES[2]!.id, name: 'Carla Lima', email: 'carla@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role, is_owner: false },
  })
}

const meta = {
  title: 'StockCount/NewCountView',
  component: NewCountView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof NewCountView>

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
            void router.replace({ name: NEW_COUNT_ROUTE_NAME })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient() },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** "Parcial" by item groups, with the three groups chosen: the cards come from the preview. */
export const Grupos: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    await userEvent.click(await canvas.findByRole('radio', { name: /Parcial/ }))
    for (const group of GROUPS) await userEvent.click(await canvas.findByRole('checkbox', { name: group.name }))
    await expect(await canvas.findByText('3 grupos')).toBeVisible()
  },
}
/** The complete count: every CMV item, one card per item group. */
export const Completa: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    await expect(await within(canvasElement).findByText('212 insumos hoje.')).toBeVisible()
  },
}
/** Frame 19 · a selection over the limit. */
export const GrandeDemais: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    await userEvent.click(await canvas.findByRole('radio', { name: /Parcial/ }))
    await userEvent.click(await canvas.findByRole('checkbox', { name: GROUPS[0]!.name }))
    await expect(await canvas.findByText('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')).toBeVisible()
  },
}
/** The "Insumos" tab, empty search. */
export const Insumos: Story = {
  ...screen('admin'),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    await userEvent.click(await canvas.findByRole('radio', { name: /Parcial/ }))
    await userEvent.click(await canvas.findByRole('radio', { name: 'Insumos' }))
  },
}
/** The stockist: responsible and modality locked, every card "Você" (D4). */
export const Estoquista = screen('stockist')
/** Stock-Count 13 · tablet: the summary at the top. */
export const Tablet = onViewport(Grupos, 'tablet')
/** Stock-Count 13 · phone: the two tabs in one row and the fixed bar. */
export const Celular = onViewport(Grupos, 'phone')
