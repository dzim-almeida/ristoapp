import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import ProductsTable from '../components/ProductsTable.vue'
import { NEW_POSTING_ROUTE_NAME, salesKeys } from '../constants'
import { importResult, linkOf, pairingProduct, pairingProducts, PRODUCT_OPTIONS } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PairingProduct } from '../types'
import { computeCounts, computeCoverage } from '../utils'
import PairingView from './PairingView.vue'

/** Twelve pending products, three of them without value, as the frame's first page. */
function withoutValueOnTop(): PairingProduct[] {
  return Array.from({ length: 12 }, (_, index) =>
    pairingProduct({
      code: `00${1540 + index}`,
      key: `${1540 + index}`,
      name: index < 3 ? `RODIZIO ITEM ${index + 1}` : `PRATO DO CARDAPIO ${index}`,
      no_value: index < 3,
      unit_price: index < 3 ? null : '30.00',
      revenue: index < 3 ? null : `${(400 - index * 20).toFixed(2)}`,
    }),
  )
}

const allPaired = () =>
  pairingProducts().map((product) =>
    product.status === 'ignored' ? product : { ...product, status: 'linked' as const, link: linkOf(product, { recipe: { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c14', code: 'REC-014', name: 'Pizza de Calabresa G', is_active: true } }) },
  )

function setup(products: PairingProduct[]) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  usePostingDraftStore(pinia).setImport(importResult(), new File(['x'], 'curva.csv'))
  // The story never calls the API: the resolve answers the products of the story
  salesService.resolveProducts = async () => ({ products, coverage: computeCoverage(products), counts: computeCounts(products) })
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(salesKeys.options(''), PRODUCT_OPTIONS)
  return client
}

function useRoutes(): void {
  const router = useRouter()
  if (!router.hasRoute(NEW_POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: { render: () => null } })
}

const meta = {
  title: 'Sales/PairingView',
  component: PairingView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof PairingView>

export default meta
type Story = StoryObj<typeof meta>

function screen(products: () => PairingProduct[]): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRoutes,
        provide: { [VUE_QUERY_CLIENT]: setup(products()) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** The rows of the frame 649:2: suggestions, an item to mark, markers. */
export const Pendentes = screen(pairingProducts)
/** The products without value grouped on top, ten per page. */
export const SemValorNoTopo = screen(withoutValueOnTop)
/** Nothing pending: "Continuar" is on. */
export const TudoPareado = screen(allPaired)
/** The linked ones, with "Trocar" and "Desfazer". */
export const Pareados: Story = {
  render: () => ({
    components: { ProductsTable, BaseTooltipProvider },
    setup: () => ({ products: allPaired() }),
    template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><ProductsTable :products="products" initial-status="linked" /></div></BaseTooltipProvider>',
  }),
  decorators: [
    () => ({ provide: { [VUE_QUERY_CLIENT]: setup(allPaired()) }, template: '<story />' }),
  ],
}
