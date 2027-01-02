import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, defineComponent } from 'vue'
import { createMemoryHistory, type Router } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import type { AuthResponse, Role } from '@/features/auth/types'
import { createAppRouter } from '@/router'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'
import { useNavigation } from '@/shared/layout/MainLayout/useNavigation'

import {
  CONSERVATION_MODES_ROUTE_NAME,
  RECIPE_CATEGORIES_ROUTE_NAME,
  RECIPE_EDIT_ROUTE_NAME,
  RECIPE_IMPORT_ROUTE_NAME,
  RECIPE_NEW_ROUTE_NAME,
  RECIPE_ROUTE_NAME,
  RECIPES_OVERVIEW_ROUTE_NAME,
  RECIPES_ROUTE_NAME,
  recipesRoutes,
} from './route'

// The tests check where the router goes, not what it renders (tdd §5.2)
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/RecipesView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/RecipeCategoriesView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ConservationModesView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ImportRecipesView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/RecipeDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/RecipeFormView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/auth/views/ForbiddenView.vue', () => ({ default: { render: () => null } }))

function session(role: Role): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  }
}

let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
  installAuthGuard(router)
})

afterEach(() => {
  vi.restoreAllMocks()
})

function navigation(accessRole: string) {
  let result!: ReturnType<typeof useNavigation>
  mount(
    defineComponent({
      setup() {
        result = useNavigation()
        return () => null
      },
    }),
    {
      global: {
        plugins: [router],
        provide: { [CURRENT_USER as symbol]: computed(() => ({ name: 'Rafael', email: 'r@r.com', role: null, accessRole })) },
      },
    },
  )
  return result
}

describe('recipes routes', () => {
  it('declares the parent with the menu item and the admin-only categories', () => {
    // case 01
    const [parent] = recipesRoutes
    expect(parent!.name).toBe(RECIPES_ROUTE_NAME)
    expect(parent!.meta?.title).toBe('Fichas Técnicas')
    expect(parent!.meta?.nav?.order).toBe(25)
    expect(parent!.meta?.roles).toBeUndefined()
    const categories = parent!.children!.find((child) => child.name === RECIPE_CATEGORIES_ROUTE_NAME)!
    expect(categories.path).toBe('categorias')
    expect(categories.meta?.roles).toEqual(['admin'])
  })

  it('opens the overview at /fichas-tecnicas and by the parent name', async () => {
    // case 02
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/fichas-tecnicas')
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)

    await router.push('/')
    await router.push({ name: RECIPES_ROUTE_NAME })
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  })

  it('puts "Fichas Técnicas" between Estoque and Movimentações for a stockist', async () => {
    // case 03
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))
    await router.push('/fichas-tecnicas')

    const { items, activeName } = navigation('stockist')

    const labels = items.value.map((item) => item.label)
    // Produções sits between Fichas Técnicas and Movimentações (Production 04, decision 29)
    expect(labels.slice(labels.indexOf('Estoque'), labels.indexOf('Estoque') + 4)).toEqual([
      'Estoque',
      'Fichas Técnicas',
      'Produções',
      'Movimentações',
    ])
    expect(activeName.value).toBe(RECIPES_ROUTE_NAME)
  })

  it('opens the categories for an admin, inside Fichas Técnicas', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/fichas-tecnicas/categorias')

    const { breadcrumb, activeName } = navigation('admin')

    expect(router.currentRoute.value.name).toBe(RECIPE_CATEGORIES_ROUTE_NAME)
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Fichas Técnicas', 'Categorias'])
    expect(activeName.value).toBe(RECIPES_ROUTE_NAME)
  })

  it.each(['stockist', 'cook'] as const)('denies the categories to a %s', async (role) => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))

    await router.push('/fichas-tecnicas/categorias')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('opens the conservation modes for an admin, inside Fichas Técnicas', async () => {
    // Tech-spec 11 case 1
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/fichas-tecnicas/modos-conservacao')

    const { breadcrumb, activeName } = navigation('admin')
    expect(router.currentRoute.value.name).toBe(CONSERVATION_MODES_ROUTE_NAME)
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Fichas Técnicas', 'Modos de conservação'])
    expect(activeName.value).toBe(RECIPES_ROUTE_NAME)
  })

  it.each(['stockist', 'cook'] as const)('denies the conservation modes to a %s', async (role) => {
    // Tech-spec 11 case 1
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))
    await router.push('/fichas-tecnicas/modos-conservacao')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('opens the new recipe for a stockist and denies it to a cook', async () => {
    // Tech-spec 07 §5
    const refresh = vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))
    await router.push('/fichas-tecnicas/nova')
    expect(router.currentRoute.value.name).toBe(RECIPE_NEW_ROUTE_NAME)

    setActivePinia(createPinia())
    router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
    installAuthGuard(router)
    refresh.mockResolvedValue(session('cook'))
    await router.push('/fichas-tecnicas/nova')
    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('names the import "Importar fichas" and denies it to a cook (Tech-spec 29)', () => {
    const page = recipesRoutes[0]!.children!.find((route) => route.name === RECIPE_IMPORT_ROUTE_NAME)

    expect(page?.meta).toMatchObject({ title: 'Importar fichas', roles: ['admin', 'stockist'] })
  })

  it('opens a recipe for a cook, as "Ficha Técnica" in the breadcrumb', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))
    await router.push('/fichas-tecnicas/11111111-1111-4111-8111-111111111111')

    const { breadcrumb } = navigation('cook')

    expect(router.currentRoute.value.name).toBe(RECIPE_ROUTE_NAME)
    expect(router.currentRoute.value.params.recipeId).toBe('11111111-1111-4111-8111-111111111111')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Fichas Técnicas', 'Ficha Técnica'])
  })

  // Tech-spec 38 · case 14
  it('keeps the name the other modules link to on the detail', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))
    await router.push({ name: 'ficha-tecnica', params: { recipeId: '11111111-1111-4111-8111-111111111111' } })

    expect(router.currentRoute.value.path).toBe('/fichas-tecnicas/11111111-1111-4111-8111-111111111111')
  })

  it.each(['admin', 'stockist'] as const)('opens the edition to a %s, as "Editar ficha" beside the detail', async (role) => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))
    await router.push('/fichas-tecnicas/11111111-1111-4111-8111-111111111111/editar')

    expect(router.currentRoute.value.name).toBe(RECIPE_EDIT_ROUTE_NAME)
    expect(navigation(role).breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Fichas Técnicas', 'Editar ficha'])
  })

  it('denies the edition to a cook', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))
    await router.push('/fichas-tecnicas/11111111-1111-4111-8111-111111111111/editar')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('never reads "nova" and "importar" as a recipe', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/fichas-tecnicas/nova')
    expect(router.currentRoute.value.name).toBe(RECIPE_NEW_ROUTE_NAME)
    await router.push('/fichas-tecnicas/importar')
    expect(router.currentRoute.value.name).toBe(RECIPE_IMPORT_ROUTE_NAME)
  })
})
