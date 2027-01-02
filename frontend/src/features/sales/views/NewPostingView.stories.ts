import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { userEvent, waitFor, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { MODE_QUERY, NEW_POSTING_ROUTE_NAME, salesKeys, SALES_ROUTE_NAME } from '../constants'
import {
  importResult,
  linkOf,
  MANUAL_OPTIONS,
  manualLine,
  MISSING_VALUE,
  OVERLAP,
  pairingProducts,
  postingDetail,
  preview,
  previewItem,
  RECIPE_CALABRESA,
  salesStatus,
  VALUE_QUESTION,
} from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { ImportResult, ManualLine, PairingProduct, Preview } from '../types'
import { addDays, computeCounts, computeCoverage, operationalToday } from '../utils'
import NewPostingView from './NewPostingView.vue'

interface Scene {
  imported?: ImportResult
  products?: PairingProduct[]
  preview?: Preview
  /** The column choice of a file refused. */
  refused?: boolean
  manual?: ManualLine[]
}

const linked = () =>
  pairingProducts().map((product) =>
    product.status === 'ignored' ? product : { ...product, status: 'linked' as const, link: linkOf(product, { recipe: RECIPE_CALABRESA }) },
  )

/** The stories never call the API: each scene answers by itself. */
function answer(scene: Scene): void {
  const products = scene.products ?? linked()
  salesService.resolveProducts = async () => ({ products, coverage: computeCoverage(products), counts: computeCounts(products) })
  salesService.previewPosting = async () => scene.preview ?? preview()
  salesService.getStatus = async () => salesStatus({ posted_until: addDays(operationalToday(new Date()), -9) })
  salesService.listClosedDays = async () => []
  salesService.checkPeriod = async () => []
  salesService.searchProductOptions = async () => MANUAL_OPTIONS
  salesService.confirmPosting = async () => {
    const { reversal: _reversal, ...posting } = postingDetail()
    return posting
  }
  salesService.importFile = async () => {
    throw new ApiError(422, 'IMPORT_COLUMNS_NOT_FOUND', 'Não encontramos a coluna de quantidade.', {}, [])
  }
}

function withDraft(scene: Scene): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
  const draft = usePostingDraftStore(pinia)
  const file = new File(['codigo;nome;quantidade'], 'curva_abc_de_vendas_17_11_2026.csv')
  if (scene.imported) draft.setImport(scene.imported, file)
  if (scene.refused) {
    draft.setRefused({
      file,
      headers: ['codigo', 'nome', 'qtde_vendida', 'preco'],
      detected: { code_column: 'codigo', name_column: 'nome' },
    })
  }
  for (const line of [...(scene.manual ?? [])].reverse()) draft.addLine(line)
}

function useSalesRoutes(manual: boolean): void {
  const router = useRouter()
  if (!router.hasRoute(SALES_ROUTE_NAME)) router.addRoute({ path: '/vendas', name: SALES_ROUTE_NAME, component: { render: () => null } })
  if (!router.hasRoute(NEW_POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: { render: () => null } })
  void router.replace({ path: '/vendas/novo', query: manual ? { [MODE_QUERY]: 'manual' } : {} })
}

const meta = {
  title: 'Sales/NewPostingView',
  component: NewPostingView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof NewPostingView>

export default meta
type Story = StoryObj<typeof meta>

function screen(scene: () => Scene): Story {
  return {
    decorators: [
      () => {
        const current = scene()
        answer(current)
        withDraft(current)
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(salesKeys.options(''), MANUAL_OPTIONS)
        return {
          components: { BaseTooltipProvider },
          setup: () => useSalesRoutes(Boolean(current.manual)),
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Before the file: the drop area and the period. */
export const Vazio = screen(() => ({}))
/** Everything linked: two clicks. */
export const Pronto = screen(() => ({ imported: importResult() }))
/** Products to link: the table with its actions, and the button off. */
export const ComPendentes = screen(() => ({ imported: importResult(), products: pairingProducts() }))
/** Every notice at once, in the order of the page. */
export const ComAvisos = screen(() => ({
  imported: importResult({
    skipped: [{ line: 9, code: '9', name: 'Couvert', reason: 'INVALID_QUANTITY', value: 'abc', ambiguous: false }],
    reversed_postings: [{ posting_id: OVERLAP.posting_id, code: OVERLAP.code, confirmed_at: OVERLAP.confirmed_at, reversed_at: OVERLAP.confirmed_at }],
  }),
  preview: preview({
    overlaps: [OVERLAP],
    overlaps_total: 1,
    missing_value: MISSING_VALUE,
    warnings: [{ code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' }],
    items: [previewItem(), previewItem({ item_id: 'x', name: 'Azeite de oliva', unit_cost: null, total_value: '0.00' })],
  }),
}))
/** "Per unit or the total?": nothing else is computed until answered. */
export const Pergunta = screen(() => ({
  imported: importResult({
    columns: { ...importResult().columns, price: 'Valor', total: null, value_confirmed: false },
    value_question: VALUE_QUESTION,
    total_revenue: null,
  }),
}))
/** A file refused for a missing column: the choice opens filled. */
export const ColunasRecusadas = screen(() => ({ refused: true }))

const LINES: ManualLine[] = [
  manualLine(),
  manualLine({ id: 'r9', name: 'Pizza Margherita G', subtitle: 'REC-009 · Pizzas', quantity: '4.000' }),
  manualLine({ kind: 'resale_item', id: 'i1', name: 'Coca-Cola Zero 1 L', subtitle: 'Insumo · Bebidas', quantity: null }),
]

/** The manual entry before adding anything. */
export const Manual = screen(() => ({ manual: [] }))
/** With lines, one still without quantity. */
export const ManualComItens = screen(() => ({ manual: LINES }))

/** After "Lançar vendas": what was posted and what is left to solve. */
export const Resultado: Story = {
  ...screen(() => ({
    imported: importResult({ skipped: [{ line: 9, code: '9', name: 'Couvert', reason: 'INVALID_QUANTITY', value: 'abc', ambiguous: false }] }),
    preview: preview({ overlaps: [OVERLAP], overlaps_total: 1, missing_value: MISSING_VALUE }),
  })),
  play: async ({ canvasElement }) => {
    const launch = await within(canvasElement).findByRole('button', { name: 'Lançar vendas' })
    await waitFor(() => {
      if ((launch as HTMLButtonElement).disabled) throw new Error('the review is not back yet')
    }, { timeout: 4000 })
    await userEvent.click(launch)
    await within(canvasElement).findByRole('button', { name: 'Ver lançamento' })
  },
}
