import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import type { ConservationMode, Paginated } from '../types'
import ConservationModesView from './ConservationModesView.vue'

const created = '2026-11-05T12:00:00Z'

// The suggested modes and one of the company, one inactive (fictitious data, decision 52)
const MODES: ConservationMode[] = [
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
    name: 'Refrigerado',
    temperature_range: 'até 4 °C',
    default_shelf_life: { value: 3, unit: 'days', hours: 72 },
    max_shelf_life: { value: 5, unit: 'days', hours: 120 },
    is_active: true,
    recipe_count: 18,
    created_at: created,
    updated_at: created,
  },
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42',
    name: 'Congelado',
    temperature_range: '−18 °C ou menos',
    default_shelf_life: { value: 30, unit: 'days', hours: 720 },
    max_shelf_life: null,
    is_active: true,
    recipe_count: 6,
    created_at: created,
    updated_at: created,
  },
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d43',
    name: 'Quente',
    temperature_range: 'acima de 60 °C',
    default_shelf_life: { value: 4, unit: 'hours', hours: 4 },
    max_shelf_life: { value: 6, unit: 'hours', hours: 6 },
    is_active: true,
    recipe_count: 2,
    created_at: created,
    updated_at: created,
  },
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d44',
    name: 'Sob vácuo refrigerado',
    temperature_range: 'até 4 °C, embalado',
    default_shelf_life: { value: 5, unit: 'days', hours: 120 },
    max_shelf_life: { value: 5, unit: 'days', hours: 120 },
    is_active: false,
    recipe_count: 1,
    created_at: created,
    updated_at: created,
  },
]

/** A query client already holding the data: the story never calls the API. */
function filledClient(modes: ConservationMode[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const page: Paginated<ConservationMode> = {
    data: modes,
    meta: { page: 1, page_size: 20, total_items: modes.length, total_pages: 1 },
  }
  client.setQueryData(recipeKeys.conservationModes({ search: '', status: null, page: 1 }), page)
  client.setQueryData(
    recipeKeys.conservationModeOptions,
    modes.filter((mode) => mode.is_active),
  )
  return client
}

/** The page resolves the recipes overview (its "Voltar" button). */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/modos-conservacao', 'fichas-tecnicas-modos-conservacao'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/ConservationModesView',
  component: ConservationModesView,
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof ConservationModesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(modes: ConservationMode[]): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRecipesRoutes,
        provide: { [VUE_QUERY_CLIENT]: filledClient(modes) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

export const Modes = screen(MODES)
export const Empty = screen([])
