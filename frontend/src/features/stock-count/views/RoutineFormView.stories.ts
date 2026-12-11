import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { toPreviewBody, fromRoutine } from '../composables/useRoutineForm'
import { OVERVIEW_ROUTE_NAME, ROUTINE_EDIT_ROUTE_NAME, ROUTINE_NEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { ALL_ITEMS_PREVIEW, ALL_ITEMS_ROUTINE, GROUP_OPTIONS, RESPONSIBLES, ROUTINE_PREVIEW, routineDetail } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { Routine } from '../types'
import RoutineFormView from './RoutineFormView.vue'

const LOCKED = routineDetail({ name: 'Contagem Semanal de Bebidas', modality_locked: true })

function filledClient(edit: Routine | null): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.groupOptions, GROUP_OPTIONS)
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  if (edit) {
    client.setQueryData(stockCountKeys.routine(edit.id), edit)
    client.setQueryData(stockCountKeys.routinePreview(toPreviewBody(fromRoutine(edit, GROUP_OPTIONS))), edit.all_items ? ALL_ITEMS_PREVIEW : ROUTINE_PREVIEW)
  }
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
function useFormRoute(edit: Routine | null) {
  return () => {
    const router = useRouter()
    if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
    for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
    void router.replace(edit ? { name: ROUTINE_EDIT_ROUTE_NAME, params: { routineId: edit.id } } : { name: ROUTINE_NEW_ROUTE_NAME })
  }
}

const meta = {
  title: 'StockCount/RoutineFormView',
  component: RoutineFormView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof RoutineFormView>

export default meta
type Story = StoryObj<typeof meta>

function screen(edit: Routine | null): Story {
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

/** Frame 6 · Rotina — Criar, empty. */
export const Criar = screen(null)
/** Frame 7 · Rotina — Editar, with the locked modality. */
export const Editar = screen(LOCKED)
/** Stock-Count 26 · L01: a routine of all items, with the total of today. */
export const EditarTodosOsInsumos = screen(ALL_ITEMS_ROUTINE)
/** Frame 11 · the errors after a submit of the empty form. */
export const ErrosAoSalvar: Story = {
  ...screen(null),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Salvar rotina' }))
    await expect(await within(canvasElement).findByText('Escolha ao menos um dia da semana.')).toBeVisible()
  },
}
/** Frame 6-1 · the add groups dialog. */
export const AdicionarGrupos: Story = {
  ...screen(LOCKED),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Adicionar grupo' }))
    await expect(await within(document.body).findByRole('dialog', { name: 'Adicionar grupos' })).toBeInTheDocument()
  },
}
/** Stock-Count 13 · tablet: frequency and time side by side, the time zone below. */
export const Tablet = onViewport(Criar, 'tablet')
