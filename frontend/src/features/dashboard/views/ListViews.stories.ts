import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import type { Component } from 'vue'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { ALL_DISHES, ALL_ITEMS, ALL_PRICES, ALL_SUPPLIERS, EMPTY_PERIODS, NOVEMBER_CMV, NOVEMBER_PERIODS, NOVEMBER_PURCHASES } from '../test-support/fixtures'
import type { ItemRow, Paginated, Periods } from '../types'
import DishesListView from './DishesListView.vue'
import ItemsListView from './ItemsListView.vue'
import PricesListView from './PricesListView.vue'
import SuppliersListView from './SuppliersListView.vue'

const meta = { title: 'Dashboard/ListViews', component: ItemsListView, parameters: { layout: 'fullscreen' } } satisfies Meta<typeof ItemsListView>
export default meta
type Story = StoryObj<typeof meta>

const GROUPS = NOVEMBER_CMV.groups!.rows
/** Frame 11: name, group, stock, purchases, final stock, CMV, percent. */
const ITEMS: [string, number, string, string, string, string, string][] = [
  ['Filé mignon', 0, '2600', '5600', '2500', '5700', '13.2'], ['Picanha', 0, '2100', '5400', '2000', '5500', '12.8'], ['Camarão médio', 0, '900', '3000', '900', '3000', '7.0'],
  ['Peito de frango', 0, '700', '2400', '700', '2400', '5.6'], ['Cerveja long neck', 1, '900', '2400', '950', '2350', '5.5'], ['Muçarela', 3, '400', '2300', '400', '2300', '5.3'],
  ['Costela bovina', 0, '600', '1400', '600', '1400', '3.2'], ['Vinho tinto da casa', 1, '1100', '1500', '1200', '1400', '3.2'], ['Refrigerante lata', 1, '600', '1200', '650', '1150', '2.7'],
  ['Creme de leite', 3, '300', '1000', '280', '1020', '2.4'], ['Linguiça toscana', 0, '300', '900', '250', '950', '2.2'], ['Parmesão', 3, '500', '900', '520', '880', '2.0'],
  ['Tomate', 2, '100', '770', '90', '780', '1.8'], ['Alface americana', 2, '120', '780', '130', '770', '1.8'], ['Azeite extravirgem', 4, '500', '700', '480', '720', '1.7'],
  ['Arroz arbóreo', 4, '450', '650', '460', '640', '1.5'], ['Batata', 2, '110', '620', '110', '620', '1.4'], ['Água mineral', 1, '300', '600', '330', '570', '1.3'],
  ['Manteiga', 3, '250', '560', '240', '570', '1.3'], ['Cebola', 2, '90', '480', '80', '490', '1.1'],
] // prettier-ignore
const FRAME_11: Paginated<ItemRow> = {
  meta: { page: 1, page_size: 20, total_items: 186, total_pages: 10 },
  data: ITEMS.map(([name, group, opening_value, purchases_value, closing_value, cmv, cmv_percent], index) => ({
    ...ALL_ITEMS.data[0]!, item: { id: `00000000-0000-4000-8000-0000000007${String(index).padStart(2, '0')}`, name }, group: GROUPS[group]!.group,
    opening_value, purchases_value, closing_value, cmv, cmv_percent,
  })),
} // prettier-ignore

interface Page {
  view: Component
  /** The filters in the address. */
  query?: Record<string, string>
  items?: Paginated<ItemRow> | 'loading' | 'error'
  periods?: Periods
}
function screen({ view, query = {}, items = FRAME_11, periods = NOVEMBER_PERIODS }: Page): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider, Page: view },
        setup() {
          const router = useRouter()
          for (const name of Object.values(ROUTES)) {
            if (!router.hasRoute(name)) router.addRoute({ path: `/story/${name}/:id*`, name, component: { render: () => null } })
          }
          void router.replace({ query })
          Object.assign(dashboardService, {
            getPeriods: async () => periods,
            getCmv: async () => NOVEMBER_CMV,
            getPurchases: async () => NOVEMBER_PURCHASES,
            getItems: async () => {
              if (items === 'loading') return new Promise(() => {})
              if (items === 'error') throw new Error('story')
              return items
            },
            getDishes: async () => ALL_DISHES,
            getPrices: async () => ALL_PRICES,
            getSuppliers: async () => ALL_SUPPLIERS,
          })
        },
        provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { retry: false } } }) },
        template: '<BaseTooltipProvider><div class="min-h-screen bg-app-background p-4 sm:p-6 lg:p-8"><Page /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** Frame 11. */
export const Items = screen({ view: ItemsListView })
/** An item with a cost adjustment, one counted too much and one of the preparations: the account of each one adds up. */
export const ItemsWithNotes = screen({
  view: ItemsListView,
  items: {
    ...FRAME_11,
    data: [
      { ...FRAME_11.data[0]!, cost_adjustments_value: '300.00', cmv: '6000.00' },
      { ...FRAME_11.data[5]!, purchases_value: '300.00', closing_value: '850.00', cmv: '-150.00', cmv_percent: '-0.3' },
      { ...FRAME_11.data[6]!, ...GROUPS[5]!, item: { id: '00000000-0000-4000-8000-000000000799', name: 'Molho da casa' } },
    ],
  },
})
/** Frame 11-1. */
export const Groups = screen({ view: ItemsListView, query: { ver: 'grupos' } })
export const Dishes = screen({ view: DishesListView })
export const Prices = screen({ view: PricesListView })
export const Suppliers = screen({ view: SuppliersListView })
export const Loading = screen({ view: ItemsListView, items: 'loading' })
export const Failed = screen({ view: ItemsListView, items: 'error' })
export const NothingFound = screen({ view: ItemsListView, query: { busca: 'xyz' }, items: { data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } } })
export const EmptyMonth = screen({ view: ItemsListView, periods: EMPTY_PERIODS })
