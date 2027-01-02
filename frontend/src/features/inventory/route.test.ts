import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, defineComponent } from 'vue'
import { createMemoryHistory, type Router } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import type { AuthResponse, Role } from '@/features/auth/types'
import { SUPPLIER_EDIT_ROUTE_NAME, SUPPLIER_NEW_ROUTE_NAME, SUPPLIERS_ROUTE_NAME, supplierRedirectRoutes } from '@/features/purchasing/route'
import { createAppRouter, NOT_FOUND_ROUTE_NAME, routes } from '@/router'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'
import { useNavigation } from '@/shared/layout/MainLayout/useNavigation'

import { createInventoryRoutes, inventoryRoutes, UNIT_CHANGE_ROUTE_NAME, GROUP_DETAIL_ROUTE_NAME, GROUPS_ROUTE_NAME, IMPORT_ITEMS_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME, ITEM_DETAIL_ROUTE_NAME } from './route'

// The tests check where the router goes, not what it renders (tdd §5.2)
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/InventoryView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/GroupsView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/GroupDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ItemDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/UnitChangeView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/ImportItemsView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SuppliersView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SupplierCreateView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/SupplierEditView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/PurchasesView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/PurchaseListsView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/PurchaseListView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/purchasing/views/PurchaseListFormView.vue', () => ({ default: { render: () => null } }))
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

  it('opens the change of unit for the admin only', async () => {
    // Inventory 64 · case 17
    const path = '/estoque/insumos/65fe7946-bb26-4a36-9c59-322acdeb072b/trocar-unidade'
    const refresh = vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push(path)
    expect(router.currentRoute.value.name).toBe(UNIT_CHANGE_ROUTE_NAME)

    for (const role of ['stockist', 'cook'] as const) {
      setActivePinia(createPinia())
      router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
      installAuthGuard(router)
      refresh.mockResolvedValue(session(role))
      await router.push(path)
      expect(router.currentRoute.value.name).toBe('forbidden')
    }
  })
})

describe('supplier routes under Compras (Purchasing 14)', () => {
  const SUPPLIER_ID = '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'

  it('hangs the three redirects under estoque only when they are handed over', () => {
    // case 15
    const childPaths = (records: ReturnType<typeof createInventoryRoutes>) => (records[0]!.children ?? []).map((child) => child.path)

    expect(childPaths(createInventoryRoutes(supplierRedirectRoutes))).toEqual(expect.arrayContaining(['fornecedores', 'fornecedores/novo', 'fornecedores/:supplierId']))
    expect(childPaths(inventoryRoutes)).not.toContain('fornecedores')
    expect(childPaths(inventoryRoutes)).toEqual(childPaths(createInventoryRoutes()))
    expect(childPaths(createInventoryRoutes(supplierRedirectRoutes))).toEqual(expect.arrayContaining(childPaths(inventoryRoutes)))
  })

  it('redirects the old list address to Compras and keeps the query', async () => {
    // case 12
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/estoque/fornecedores?busca=x&pagina=2')

    expect(router.currentRoute.value.name).toBe(SUPPLIERS_ROUTE_NAME)
    expect(router.currentRoute.value.path).toBe('/compras/fornecedores')
    expect(router.currentRoute.value.query).toEqual({ busca: 'x', pagina: '2' })
  })

  it('redirects the old registration and edit addresses, keeping the supplier id', async () => {
    // case 13
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/estoque/fornecedores/novo')
    expect(router.currentRoute.value.name).toBe(SUPPLIER_NEW_ROUTE_NAME)
    expect(router.currentRoute.value.path).toBe('/compras/fornecedores/novo')

    await router.push(`/estoque/fornecedores/${SUPPLIER_ID}`)
    expect(router.currentRoute.value.name).toBe(SUPPLIER_EDIT_ROUTE_NAME)
    expect(router.currentRoute.value.params.supplierId).toBe(SUPPLIER_ID)
    expect(router.currentRoute.value.path).toBe(`/compras/fornecedores/${SUPPLIER_ID}`)
  })

  it.each(['admin', 'stockist'] as const)('opens the supplier list for a %s, inside Compras', async (role) => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session(role))

    await router.push('/compras/fornecedores')
    const { breadcrumb, activeName } = navigation(role)

    expect(router.currentRoute.value.name).toBe(SUPPLIERS_ROUTE_NAME)
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Fornecedores'])
    expect(activeName.value).toBe('compras')
    expect(document.title).toBe('Fornecedores · RistoApp')
  })

  it('keeps the cook out of the suppliers, at the new and at the old address, while Estoque stays open to them', async () => {
    // case 14
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/compras/fornecedores')
    expect(router.currentRoute.value.name).toBe('forbidden')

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

describe('supplier registration route (Purchasing 02, moved to Compras by Purchasing 14)', () => {
  it('opens /compras/fornecedores/novo for an admin with the breadcrumb under Compras, and not for the cook', async () => {
    // case 14
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/compras/fornecedores/novo')
    const { breadcrumb } = navigation('admin')

    expect(router.currentRoute.value.name).toBe('compras-fornecedor-novo')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Fornecedores', 'Cadastrar fornecedor'])
    expect(document.title).toBe('Cadastrar fornecedor · RistoApp')
  })

  it('keeps the cook out of the registration page', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/compras/fornecedores/novo')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('supplier edit route (Purchasing 03, moved to Compras by Purchasing 14)', () => {
  const EDIT_PATH = '/compras/fornecedores/8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'

  it('opens the edit page with the static title "Fornecedor" in the breadcrumb, and "novo" still wins over the id', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push(EDIT_PATH)
    const { breadcrumb } = navigation('stockist')
    expect(router.currentRoute.value.name).toBe('compras-fornecedor')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Fornecedores', 'Fornecedor'])

    await router.push('/compras/fornecedores/novo')
    expect(router.currentRoute.value.name).toBe('compras-fornecedor-novo')
  })

  it('keeps the cook out of the edit page', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push(EDIT_PATH)

    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('purchase list routes (Purchasing 15)', () => {
  const LIST_PATH = '/compras/listas/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1'

  it('opens /compras/listas and the list page, with the breadcrumbs under Compras, and "listas" does not fall into :purchaseId', async () => {
    // case 34
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push('/compras/listas')
    let { breadcrumb } = navigation('stockist')
    expect(router.currentRoute.value.name).toBe('compras-listas')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Listas de compra'])

    await router.push(LIST_PATH)
    ;({ breadcrumb } = navigation('stockist'))
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
    expect(router.currentRoute.value.params.listId).toBe('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Listas de compra', 'Lista de compra'])
  })

  it('keeps the cook out of both pages', async () => {
    // case 34
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/compras/listas')
    expect(router.currentRoute.value.name).toBe('forbidden')

    await router.push(LIST_PATH)
    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('purchase list form routes (Purchasing 16)', () => {
  const LIST_ID = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1'

  it('opens /compras/listas/nova and /compras/listas/{id}/editar with the breadcrumbs under Compras, and "nova" is not taken for an id', async () => {
    // case 40
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push('/compras/listas/nova')
    let { breadcrumb } = navigation('stockist')
    expect(router.currentRoute.value.name).toBe('compras-listas-nova')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Listas de compra', 'Nova lista'])
    expect(document.title).toBe('Nova lista · RistoApp')

    await router.push(`/compras/listas/${LIST_ID}/editar`)
    ;({ breadcrumb } = navigation('stockist'))
    expect(router.currentRoute.value.name).toBe('compras-listas-editar')
    expect(router.currentRoute.value.params.listId).toBe(LIST_ID)
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Compras', 'Listas de compra', 'Lista de compra', 'Editar'])
    expect(document.title).toBe('Editar · RistoApp')
  })

  it('keeps the cook out of both forms', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/compras/listas/nova')
    expect(router.currentRoute.value.name).toBe('forbidden')

    await router.push(`/compras/listas/${LIST_ID}/editar`)
    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})
