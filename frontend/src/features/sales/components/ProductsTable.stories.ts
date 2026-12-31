import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'

import { BaseTooltipProvider } from '@/shared/components'

import { salesKeys } from '../constants'
import { linkOf, pairingProduct, pairingProducts, PRODUCT_OPTIONS, RESALE_SUGGESTION } from '../fixtures'
import type { PairingProduct } from '../types'
import ProductsTable from './ProductsTable.vue'

const RECIPE = { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c14', code: 'REC-014', name: 'Pizza de Calabresa G', is_active: true }

/** Every pending row of the longest names the report sends (40 characters), with the three actions. */
function longNames(): PairingProduct[] {
  return pairingProducts().map((product, index) => ({
    ...product,
    name: `PIZZA GIGANTE QUATRO QUEIJOS ESPECIAL ${index + 10}`.slice(0, 40),
    status: 'suggested' as const,
    link: null,
    suggestion: index % 2 === 0 ? RESALE_SUGGESTION : pairingProducts()[0]!.suggestion,
  }))
}

const allLinked = () =>
  pairingProducts().map((product) => ({ ...product, status: 'linked' as const, link: linkOf(product, { recipe: RECIPE }) }))

const inactive = () => [
  pairingProduct({ name: 'ESCONDIDINHO', inactive_recipe: { id: RECIPE.id, code: 'REC-099', name: 'Escondidinho', is_active: false } }),
]

function options() {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(salesKeys.options(''), PRODUCT_OPTIONS)
  return client
}

const meta = {
  title: 'Sales/ProductsTable',
  component: ProductsTable,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
  decorators: [
    () => ({
      components: { BaseTooltipProvider },
      provide: { [VUE_QUERY_CLIENT]: options() },
      template: '<BaseTooltipProvider><div class="w-full max-w-[958px]"><story /></div></BaseTooltipProvider>',
    }),
  ],
  args: { products: pairingProducts(), unreadKeys: [] },
} satisfies Meta<typeof ProductsTable>

export default meta
type Story = StoryObj<typeof meta>

export const ALigar: Story = {}
export const Todos: Story = { args: { initialStatus: null } }
export const Ligados: Story = { args: { products: allLinked(), initialStatus: 'linked' } }
export const Ignorados: Story = { args: { initialStatus: 'ignored' } }
export const Vazio: Story = { args: { products: allLinked(), initialStatus: 'pending' } }
export const SugestaoDeRevenda: Story = { args: { products: [pairingProduct({ name: 'COCA COLA LATA', status: 'suggested', suggestion: RESALE_SUGGESTION })] } }
export const FichaInativa: Story = { args: { products: inactive() } }
export const ValorNaoLido: Story = { args: { unreadKeys: ['2093'] } }
export const NomesLongos: Story = { args: { products: longNames() } }
export const Celular: Story = {
  args: { initialStatus: null },
  parameters: { viewport: { options: { phone: { name: 'Celular', styles: { width: '390px', height: '844px' } } } } },
  globals: { viewport: { value: 'phone', isRotated: false } },
}
