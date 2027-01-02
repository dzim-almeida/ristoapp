import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, ITEMS_PAGE_SIZE, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { executionInProgress, executionItem, ITEM_LABELS, page, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { Execution, ExecutionItem } from '../types'
import MeasureView from './MeasureView.vue'

const SELF = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André' }
const savedAt = new Date(Date.now() - 10 * 60 * 1000).toISOString()

const ITEMS: ExecutionItem[] = [
  executionItem(),
  executionItem({
    id: '5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e',
    position: 2,
    item: { ...executionItem().item, id: 'c3d4e5f6-a7b8-4c9d-8e0f-1a2b3c4d5e6f', name: 'Vodka Importada 1 L', sku: 'BEB-004' },
    measurements: [{ ...executionItem().measurements[1]!, quantity: '0.000' }],
    total: '0.000',
  }),
  PENDING_ITEM,
  executionItem({
    id: '6c7d8e9f-0a1b-4c2d-8e3f-4a5b6c7d8e9f',
    position: 4,
    item: { ...executionItem().item, id: 'd4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70', name: 'Gin London Dry 750 ml', sku: 'BEB-006' },
    status: 'excluded',
    measurements: [],
    total: null,
    excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: savedAt },
  }),
]

function filledClient(execution: Execution, items: ExecutionItem[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.execution(execution.id), execution)
  const query = { groupId: execution.groups[1]!.id, status: null, search: '', page: 1, pageSize: ITEMS_PAGE_SIZE }
  client.setQueryData(stockCountKeys.items(execution.id, query), page(items))
  client.setQueryData(stockCountKeys.itemLabels(execution.id, SEMI_ITEM.id), ITEM_LABELS)
  return client
}

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { ...SELF, email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

const meta = {
  title: 'StockCount/MeasureView',
  component: MeasureView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof MeasureView>

export default meta
type Story = StoryObj<typeof meta>

function screen(execution: Execution, items: ExecutionItem[] = ITEMS): Story {
  return {
    decorators: [
      () => {
        signIn()
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            if (!router.hasRoute(EXECUTION_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId', name: EXECUTION_ROUTE_NAME, component: { render: () => null } })
            if (!router.hasRoute(MEASURE_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/grupos/:groupId', name: MEASURE_ROUTE_NAME, component: { render: () => null } })
            void router.replace({ name: MEASURE_ROUTE_NAME, params: { executionId: execution.id, groupId: execution.groups[1]!.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(execution, items) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 16 · Medição — Contagem cega. */
export const MedicaoCega = screen(executionInProgress({ responsible: SELF, last_saved_at: savedAt }))
/** Frame 17 · Medição — Contagem aberta, the expected balance on each item. */
export const MedicaoAberta = screen(
  executionInProgress({ responsible: SELF, modality: 'open', last_saved_at: savedAt }),
  ITEMS.map((item) => (item.status === 'excluded' ? item : { ...item, expected: '48.000' })),
)
/** Frame 18 · typing: the total of the client and the waiting save. */
export const EstadosDeSalvamento: Story = {
  ...screen(executionInProgress({ responsible: SELF, last_saved_at: savedAt })),
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement)
    const [quantity] = await canvas.findAllByRole('textbox', { name: 'Quantidade de Farinha de Trigo' })
    await userEvent.type(quantity!, '2')
    await expect(await canvas.findByText('2 kg')).toBeInTheDocument()
  },
}
/** E05b · a semi-prepared item with its labels: the chips, the used one and "Sem lote" (Stock-Count 19). */
export const MedicaoComEtiquetas = screen(executionInProgress({ responsible: SELF, last_saved_at: savedAt }), [SEMI_ITEM, ...ITEMS])
/** Frame 19 · the sent count, read only. */
export const Enviada = screen(executionInProgress({ responsible: SELF, status: 'awaiting_validation', last_saved_at: savedAt }))
/** Stock-Count 13 · phone: the folded card and the save state fixed at the top. */
export const Celular = onViewport(MedicaoCega, 'phone')
/** Stock-Count 13 · tablet: the folded card and the measurements under the name. */
export const Tablet = onViewport(MedicaoCega, 'tablet')
