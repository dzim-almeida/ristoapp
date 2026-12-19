import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, defineComponent } from 'vue'
import { createMemoryHistory, type Router } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import type { AuthResponse, Role } from '@/features/auth/types'
import { supplierRoutes } from '@/features/purchasing/route'
import { createAppRouter, NOT_FOUND_ROUTE_NAME, routes } from '@/router'
import { SUPPLIERS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'
import { useNavigation } from '@/shared/layout/MainLayout/useNavigation'

import { createInventoryRoutes, inventoryRoutes, BASE_UNIT_CHANGE_ROUTE_NAME, GROUP_DETAIL_ROUTE_NAME, GROUPS_ROUTE_NAME, IMPORT_ITEMS_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME, ITEM_DETAIL_ROUTE_NAME } from './route'

// The tests check where the router goes, not what it renders (tdd §5.2)
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/InventoryView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/GroupsView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/GroupDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ItemDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/BaseUnitChangeView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ImportItemsView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SuppliersView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SupplierCreateView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SupplierEditView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/PurchasesView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/auth/views/ForbiddenView.vue', () => ({ default: { render: () => null } }))

function session(role: Role): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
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

describe('device menu (Operational 13 §6)', () => {
  it('has Ler etiqueta, Produções, Lotes e Validade, Insumos and Fichas, in this order, and no Movimentações', () => {
    // case 01
    const device = routes.find((record) => record.path === '/dispositivo')!
    const titles = (device.children ?? [])
      .filter((child) => child.meta?.nav)
      .sort((a, b) => (a.meta!.nav as { order: number }).order - (b.meta!.nav as { order: number }).order)
      .map((child) => child.meta!.title)

    expect(titles).toEqual(['Ler etiqueta', 'Produções', 'Lotes e Validade', 'Insumos', 'Fichas Técnicas'])
    expect(titles).not.toContain('Movimentações')
  })
})

describe('inventory route', () => {
  it('reaches the overview by path and by the parent name', async () => {
    // case 12
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/estoque')
    expect(router.currentRoute.value.name).toBe(INVENTORY_OVERVIEW_ROUTE_NAME)

    await router.push('/')
    await router.push({ name: 'estoque' })
    expect(router.currentRoute.value.name).toBe(INVENTORY_OVERVIEW_ROUTE_NAME)
  })

  it('marks Estoque in the sidebar, the breadcrumb and the tab title', async () => {
    // case 13
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/estoque')

    const { breadcrumb, activeName } = navigation('admin')

    expect(activeName.value).toBe('estoque')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque'])
    expect(document.title).toBe('Estoque · RistoApp')
  })

  it.each(['/estoque', '/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b'])('opens %s for a cook, in query mode', async (path) => {
    // case 01 (Inventory 41 §16): the cook sees Estoque with name, unit and category only (decision 159)
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push(path)

    expect(router.currentRoute.value.name).not.toBe('forbidden')
  })

  it('opens the overview and the item detail for a stockist', async () => {
    // Inventory 34 · case 1
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push('/estoque')
    expect(router.currentRoute.value.name).toBe(INVENTORY_OVERVIEW_ROUTE_NAME)
    await router.push('/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b')
    expect(router.currentRoute.value.name).toBe(ITEM_DETAIL_ROUTE_NAME)
  })

  it.each(['admin', 'stockist', 'cook'] as const)('opens the groups for a %s, inside Estoque', async (role) => {
    // Inventory 48 · case 06
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))
    await router.push('/estoque/grupos')

    const { breadcrumb, activeName } = navigation(role)

    expect(router.currentRoute.value.name).toBe(GROUPS_ROUTE_NAME)
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Grupos'])
    expect(activeName.value).toBe('estoque')
    expect(document.title).toBe('Grupos · RistoApp')
  })

  it.each(['admin', 'stockist', 'cook'] as const)('opens a group detail for a %s, as "Grupo" under Grupos', async (role) => {
    // Inventory 48 · case 07
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))
    await router.push('/estoque/grupos/65fe7946-bb26-4a36-9c59-322acdeb072b')

    const { breadcrumb, activeName } = navigation(role)

    expect(router.currentRoute.value.name).toBe(GROUP_DETAIL_ROUTE_NAME)
    expect(router.currentRoute.value.params.groupId).toBe('65fe7946-bb26-4a36-9c59-322acdeb072b')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Grupos', 'Grupo'])
    expect(breadcrumb.value[2]?.to).toBe('/estoque/grupos')
    expect(activeName.value).toBe('estoque')
    expect(document.title).toBe('Grupo · RistoApp')
  })

  it('no longer has the categories screen', async () => {
    // Inventory 48 · case 08
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/estoque/categorias')

    expect(router.currentRoute.value.name).toBe(NOT_FOUND_ROUTE_NAME)
  })

  it.each(['admin', 'stockist'] as const)('allows the import for a %s', async (role) => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))
    await router.push('/estoque/insumos/importar')
    expect(router.currentRoute.value.name).toBe(IMPORT_ITEMS_ROUTE_NAME)
  })

  it('denies the import to a cook', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))
    await router.push('/estoque/insumos/importar')
    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('opens the item detail for an admin, as "Insumo" in the breadcrumb', async () => {
    // Inventory 08 §5
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b')

    const { breadcrumb } = navigation('admin')

    expect(router.currentRoute.value.name).toBe(ITEM_DETAIL_ROUTE_NAME)
    expect(router.currentRoute.value.params.itemId).toBe('65fe7946-bb26-4a36-9c59-322acdeb072b')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Insumo'])
  })

  it('opens the base unit change for a stockist and denies it to a cook', async () => {
    // Inventory 08 · case 40
    const refresh = vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))
    await router.push('/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b/unidade-base')
    expect(router.currentRoute.value.name).toBe(BASE_UNIT_CHANGE_ROUTE_NAME)

    setActivePinia(createPinia())
    router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
    installAuthGuard(router)
    refresh.mockResolvedValue(session('cook'))
    await router.push('/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b/unidade-base')
    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('supplier routes under Estoque (Purchasing 01 revision 1)', () => {
  it('hangs "fornecedores" under estoque only when the extra children are handed over', () => {
    // case 23
    const childPaths = (records: ReturnType<typeof createInventoryRoutes>) => (records[0]!.children ?? []).map((child) => child.path)

    expect(childPaths(createInventoryRoutes(supplierRoutes))).toContain('fornecedores')
    expect(childPaths(inventoryRoutes)).not.toContain('fornecedores')
    expect(childPaths(inventoryRoutes)).toEqual(childPaths(createInventoryRoutes()))
  })

  it.each(['admin', 'stockist'] as const)('opens the supplier list for a %s, inside Estoque', async (role) => {
    // case 24
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))

    await router.push('/estoque/fornecedores')
    const { breadcrumb, activeName } = navigation(role)

    expect(router.currentRoute.value.name).toBe(SUPPLIERS_ROUTE_NAME)
    // case 25
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Fornecedores'])
    expect(activeName.value).toBe('estoque')
    expect(document.title).toBe('Fornecedores · RistoApp')
  })

  it('keeps the cook out of the suppliers while Estoque stays open to them', async () => {
    // case 24
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/estoque/fornecedores')
    expect(router.currentRoute.value.name).toBe('forbidden')

    await router.push('/estoque')
    expect(router.currentRoute.value.name).toBe(INVENTORY_OVERVIEW_ROUTE_NAME)
    await router.push('/estoque/grupos')
    expect(router.currentRoute.value.name).toBe(GROUPS_ROUTE_NAME)
  })

  it('resolves /compras to the purchase list, without leaving the path (Purchasing 05 · case 27)', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/compras')

    expect(router.currentRoute.value.name).toBe('compras-lista')
    expect(router.currentRoute.value.path).toBe('/compras')
  })

  it('stops the cook at /compras and hides the item from the cook menu (Purchasing 05 · case 26)', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/compras')

    expect(router.currentRoute.value.name).not.toBe('compras-lista')
    expect(router.currentRoute.value.path).not.toBe('/compras')
  })
})

describe('supplier registration route (Purchasing 02)', () => {
  it('opens /estoque/fornecedores/novo for an admin with the breadcrumb of the revision 1, and not for the cook', async () => {
    // Purchasing 02 · case 26
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/estoque/fornecedores/novo')
    const { breadcrumb } = navigation('admin')

    expect(router.currentRoute.value.name).toBe('estoque-fornecedor-novo')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Fornecedores', 'Cadastrar fornecedor'])
    expect(document.title).toBe('Cadastrar fornecedor · RistoApp')
  })

  it('keeps the cook out of the registration page', async () => {
    // Purchasing 02 · case 26
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/estoque/fornecedores/novo')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('supplier edit route (Purchasing 03)', () => {
  const EDIT_PATH = '/estoque/fornecedores/8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'

  it('opens the edit page with the static title "Fornecedor" in the breadcrumb, and "novo" still wins over the id', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push(EDIT_PATH)
    const { breadcrumb } = navigation('stockist')
    expect(router.currentRoute.value.name).toBe('estoque-fornecedor')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Estoque', 'Fornecedores', 'Fornecedor'])

    await router.push('/estoque/fornecedores/novo')
    expect(router.currentRoute.value.name).toBe('estoque-fornecedor-novo')
  })

  it('keeps the cook out of the edit page', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push(EDIT_PATH)

    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})
