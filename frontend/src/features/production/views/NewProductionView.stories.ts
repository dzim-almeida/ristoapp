import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import OrderPreviewTable from '../components/OrderPreviewTable.vue'
import SelectedRecipeCard from '../components/SelectedRecipeCard.vue'
import { CHOSEN_MASSA, CHOSEN_MOLHO, lotRef, preview, previewItem, PRODUCTION_TEST_ROUTES } from '../fixtures'
import type { OrderPreview } from '../types'
import NewProductionView from './NewProductionView.vue'

function withSession(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'cook', is_owner: false },
  })
}

function useProductionRoutes(): void {
  const router = useRouter()
  for (const [path, name] of PRODUCTION_TEST_ROUTES) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/NewProductionView',
  component: NewProductionView,
  parameters: {
    layout: 'padded',
    // The suggestions are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof NewProductionView>

export default meta
type Story = StoryObj<typeof meta>

/** The page as it opens: nothing chosen, confirm off (the selection lives in the page). */
export const Empty: Story = {
  decorators: [
    () => {
      withSession()
      return {
        components: { BaseTooltipProvider },
        setup: useProductionRoutes,
        provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { retry: false } } }) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
}

const SEMI = { ...previewItem('caldo').item, kind: 'semi_prepared' as const, unit: 'l' as const }

const SELECTIONS: Record<'withLots' | 'withoutLots', OrderPreview> = {
  withLots: preview([
    previewItem('caldo', {
      item: SEMI,
      required_quantity: '2.000',
      use_first: [lotRef('OP-2026-077', '2026-11-05T12:00:00Z', '77'), lotRef('OP-2026-081', '2026-11-06T12:00:00Z', '81')],
    }),
    previewItem('tomate', { required_quantity: '9.000' }),
    previewItem('alho', { required_quantity: '0.150' }),
  ]),
  withoutLots: preview([previewItem('caldo', { item: SEMI, required_quantity: '2.000' }), previewItem('tomate', { required_quantity: '60.000' })]),
}

/** The cards and the "Insumos" table of a selection (Production 21 M02): no balance, the lots to use first. */
function selection(kind: keyof typeof SELECTIONS): Story {
  return {
    render: () => ({
      components: { SelectedRecipeCard, OrderPreviewTable },
      setup: () => ({
        lines: [
          { recipe: CHOSEN_MOLHO, quantity: '3', recipeError: null, quantityError: null },
          { recipe: CHOSEN_MASSA, quantity: '1', recipeError: null, quantityError: null },
        ],
        preview: SELECTIONS[kind],
      }),
      template: `
        <div class="mx-auto flex max-w-[1024px] flex-col gap-6 bg-app-background p-8">
          <ul class="flex flex-col gap-3">
            <li v-for="line in lines" :key="line.recipe.id"><SelectedRecipeCard :line="line" /></li>
          </ul>
          <OrderPreviewTable :preview="preview" />
        </div>`,
    }),
  }
}

export const SelectionWithLots = selection('withLots')
export const SelectionWithoutLots = selection('withoutLots')
