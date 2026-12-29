import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import { RECIPE_GROUPS } from '../schemas/category.schema'
import type { Paginated, RecipeCategory, RecipeGroup } from '../types'
import RecipeCategoriesView from './RecipeCategoriesView.vue'

const created = '2026-10-21T15:00:00Z'

// The six suggested categories, one of them inactive and one in both groups (fictitious data)
const CATEGORIES: RecipeCategory[] = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Entradas', is_active: true, recipe_count: 5, groups: ['dish'], created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Pratos Principais', is_active: true, recipe_count: 12, groups: ['dish'], created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Massas', is_active: true, recipe_count: 4, groups: ['dish', 'production'], created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Sobremesas', is_active: true, recipe_count: 6, groups: ['dish'], created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d75', name: 'Bases, Molhos & Caldos', is_active: true, recipe_count: 9, groups: ['production'], created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d76', name: 'Bebidas', is_active: false, recipe_count: 0, groups: ['dish'], created_at: created, updated_at: created },
]

interface Scenario {
  categories: RecipeCategory[]
  /** The tab: Pratos by default. */
  group?: RecipeGroup
  /** How many categories each group holds (the limit of 15 is read from them). */
  counts?: Record<RecipeGroup, number>
}

/** A query client already holding the data: the story never calls the API. */
function filledClient({ categories, group = 'dish', counts = { dish: 5, production: 2 } }: Scenario): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const inGroup = categories.filter((category) => category.groups.includes(group))
  const page: Paginated<RecipeCategory> = {
    data: inGroup,
    meta: { page: 1, page_size: 20, total_items: inGroup.length, total_pages: 1 },
  }
  client.setQueryData(recipeKeys.categories({ group, search: '', status: null, page: 1 }), page)
  for (const key of RECIPE_GROUPS) client.setQueryData([...recipeKeys.groupCounts, key], counts[key])
  client.setQueryData(recipeKeys.linkable(group, ''), categories.filter((category) => category.is_active && !category.groups.includes(group)))
  return client
}

/** The page resolves the recipes overview (its "Voltar" button): without the route it breaks on "No match". */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/categorias', 'fichas-tecnicas-categorias'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/RecipeCategoriesView',
  component: RecipeCategoriesView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipeCategoriesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(scenario: Scenario, openDialog?: string): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup() {
          useRecipesRoutes()
          // Storybook cannot set the first URL: the tab goes through the router
          if (scenario.group === 'production') void useRouter().replace({ query: { grupo: 'producao' } })
        },
        provide: { [VUE_QUERY_CLIENT]: filledClient(scenario) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
    play: openDialog
      ? async ({ canvasElement }) => {
          const button = [...canvasElement.querySelectorAll('button')].find((candidate) => candidate.textContent?.trim() === openDialog)
          button?.click()
        }
      : undefined,
  }
}

export const Full = screen({ categories: CATEGORIES })
/** Production tab: the category in both groups says "Também em Pratos". */
export const Production = screen({ categories: CATEGORIES, group: 'production' })
/** A company with no category in any group: the suggested ones are offered. */
export const Empty = screen({ categories: [], counts: { dish: 0, production: 0 } })
/** The group has none but the company has: "Nenhuma categoria em Produção". */
export const EmptyGroup = screen({ categories: [CATEGORIES[0]!], group: 'production', counts: { dish: 1, production: 0 } })
/** 15 of 15: chip, warning and the two buttons disabled. */
export const LimitReached = screen({ categories: CATEGORIES, counts: { dish: 15, production: 2 } })
export const DialogOpen = screen({ categories: CATEGORIES }, 'Nova Categoria')
export const LinkDialogOpen = screen({ categories: CATEGORIES, group: 'production' }, 'Vincular existente')
