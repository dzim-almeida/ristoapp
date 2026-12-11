import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { GROUP_EDIT_ROUTE_NAME, GROUP_NEW_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { CATEGORIES, GROUP_ITEMS, ITEM_OPTIONS, group, groupItem, page } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { Group } from '../types'
import GroupFormView from './GroupFormView.vue'

const WITH_INACTIVE = group({
  items: [...GROUP_ITEMS, groupItem({ item_id: 'a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d', position: 4, name: 'Licor de Pêssego', is_active: false })],
})

function filledClient(edit: Group | null): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  if (edit) client.setQueryData(stockCountKeys.group(edit.id), edit)
  client.setQueryData(stockCountKeys.categoryOptions, CATEGORIES)
  client.setQueryData(stockCountKeys.itemSearch({ search: 'su', categoryId: null, type: null }), page(ITEM_OPTIONS))
  return client
}

function withAdmin(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
}

/** The page reads the id from the route: the story opens the address of the form. */
function useFormRoute(edit: Group | null) {
  return () => {
    const router = useRouter()
    if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
    for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
    void router.replace(edit ? { name: GROUP_EDIT_ROUTE_NAME, params: { groupId: edit.id } } : { name: GROUP_NEW_ROUTE_NAME })
  }
}

const meta = {
  title: 'StockCount/GroupFormView',
  component: GroupFormView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof GroupFormView>

export default meta
type Story = StoryObj<typeof meta>

function screen(edit: Group | null): Story {
  return {
    decorators: [
      () => {
        withAdmin()
        return {
          components: { BaseTooltipProvider },
          setup: useFormRoute(edit),
          provide: { [VUE_QUERY_CLIENT]: filledClient(edit) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 4-2 · Criar, with the empty list. */
export const Criar = screen(null)
/** Frame 5 · Editar, with an inactive item that blocks the save. */
export const EditarComInsumoInativo = screen(WITH_INACTIVE)
/** Frame 4-1 · the add items dialog, searching "su". */
export const Dialogo: Story = {
  ...screen(null),
  play: async ({ canvasElement }) => {
    const [add] = await within(canvasElement).findAllByRole('button', { name: 'Adicionar insumos' })
    await userEvent.click(add!)
    const dialog = await within(document.body).findByRole('dialog', { name: 'Adicionar insumos' })
    await userEvent.type(within(dialog).getByRole('searchbox'), 'su')
    await expect(await within(dialog).findByText('Suco de Laranja 1 L')).toBeVisible()
  },
}
/** Stock-Count 13 · phone: the arrows only, no dragging. */
export const Celular = onViewport(EditarComInsumoInativo, 'phone')
