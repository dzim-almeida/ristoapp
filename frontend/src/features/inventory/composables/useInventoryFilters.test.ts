import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { inventoryService } from '../service'
import type { InventoryFilters } from '../types'
import { useInventoryFilters } from './useInventoryFilters'

const UUID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

let router: Router

async function setup(path = '/estoque') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useInventoryFilters>
  mount(
    defineComponent({
      setup() {
        api = useInventoryFilters()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  const replace = vi.spyOn(router, 'replace')
  return { api, replace }
}

describe('useInventoryFilters', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('waits 300 ms before the search reaches the URL, and Enter applies at once', async () => {
    // case 15
    const { api, replace } = await setup('/estoque?pagina=3')

    api.setSearch('tomate')
    await vi.advanceTimersByTimeAsync(299)
    expect(replace).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'tomate' } })

    api.setSearch('milho')
    await api.applySearch()
    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'milho' } })
  })

  it('applies the selects at once and goes back to page 1', async () => {
    // case 16
    const { api, replace } = await setup('/estoque?pagina=2')

    await api.setCategory(UUID)
    await api.setStatus('inactive')
    await api.setLevel('critical')

    expect(replace).toHaveBeenLastCalledWith({ query: { categoria: UUID, status: 'inactive', nivel: 'critical' } })
  })

  it('starts with every status and keeps "active" in the URL when chosen', async () => {
    // Revision 3: the status filter starts at "Todos os status"
    const { api, replace } = await setup('/estoque')
    expect(api.filters.value.status).toBe('all')
    expect(api.hasActiveFilters.value).toBe(false)

    await api.setStatus('active')
    expect(replace).toHaveBeenLastCalledWith({ query: { status: 'active' } })
  })

  it('writes the kind and goes back to page 1, outside the active filters', async () => {
    // Inventory 13 · case 06
    const { api, replace } = await setup('/estoque?pagina=3')

    await api.setKind('semi_prepared')

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'semi-preparado' } })
  })

  it('writes the resale filter on page 1 and drops it for the semi-prepared view', async () => {
    // Inventory 25 · case 06
    const { api, replace } = await setup('/estoque?pagina=3')

    await api.setResale('sim')
    expect(replace).toHaveBeenLastCalledWith({ query: { revenda: 'sim' } })
    expect(api.hasActiveFilters.value).toBe(true)

    await api.setKind('semi_prepared')
    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'semi-preparado' } })
  })

  it('drops the category when the kind changes', async () => {
    // Inventory 21 · case 3
    const { api, replace } = await setup('/estoque?categoria=0b0b0b0b-0000-4000-8000-000000000001')

    await api.setKind('semi_prepared')

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'semi-preparado' } })
  })

  it('writes the groups on page 1 and counts them as an active filter', async () => {
    // Inventory 49 · case 05
    const { api, replace } = await setup('/estoque?pagina=3')

    await api.setGroups([UUID])

    expect(replace).toHaveBeenLastCalledWith({ query: { grupo: [UUID] } })
    expect(api.hasActiveFilters.value).toBe(true)
  })

  it('drops the groups when the semi-prepared view is chosen, and keeps them on "clear" except the kind', async () => {
    // Inventory 49 · case 06
    const { api, replace } = await setup(`/estoque?grupo=${UUID}`)

    await api.setKind('semi_prepared')
    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'semi-preparado' } })
  })

  it('clears the groups with the other filters and keeps the kind', async () => {
    // Inventory 49 · case 06
    const { api, replace } = await setup(`/estoque?tipo=bruto&grupo=${UUID}`)

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'bruto' } })
  })

  it('keeps the kind when the filters are cleared', async () => {
    // Inventory 13 · D2: the kind is a view, not a filter of the bar
    const { api, replace } = await setup('/estoque?tipo=bruto&busca=a')
    expect(api.hasActiveFilters.value).toBe(true)

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'bruto' } })
    expect(api.hasActiveFilters.value).toBe(false)
  })

  it('clears every filter', async () => {
    // case 18
    const { api, replace } = await setup(`/estoque?busca=a&categoria=${UUID}&status=all&nivel=low&pagina=2`)

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: {} })
    expect(api.hasActiveFilters.value).toBe(false)
  })
})

describe('inventoryService.listItems', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
    mock.onGet('/inventory/items').reply(200, {
      success: true,
      data: [],
      meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 },
    })
  })

  afterEach(() => {
    mock.restore()
  })

  const DEFAULTS: InventoryFilters = { search: '', categoryId: null, groupIds: [], status: 'all', level: null, kind: null, resale: null, page: 1 }

  it('sorts by severity only with a level', async () => {
    // case 19
    await inventoryService.listItems({ ...DEFAULTS, level: 'below_minimum' })
    await inventoryService.listItems(DEFAULTS)

    // "all" is sent: absent, the API lists the active items only
    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 20, status: 'all', stock_level: 'below_minimum', sort: 'stock_level' })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 20, status: 'all' })
  })

  it('sends the kind only when chosen', async () => {
    // Inventory 13 · case 02
    await inventoryService.listItems({ ...DEFAULTS, kind: 'semi_prepared' })

    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 20, status: 'all', kind: 'semi_prepared' })
  })

  it('sends only the filled filters, never the default status', async () => {
    // case 20
    await inventoryService.listItems({ ...DEFAULTS, search: '  milho ', categoryId: UUID, status: 'inactive', page: 2 })

    expect(mock.history.get[0]!.params).toEqual({
      page: 2,
      page_size: 20,
      search: 'milho',
      category_id: UUID,
      status: 'inactive',
    })
  })

  it('sends every group as a repeated group_id', async () => {
    // Inventory 49 · case 07
    const OTHER = '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f'
    await inventoryService.listItems({ ...DEFAULTS, groupIds: [UUID, OTHER] })

    const url = http.getUri(mock.history.get[0]!)
    expect(url).toContain(`group_id=${UUID}&group_id=${OTHER}`)
    expect(url).not.toContain('group_id[]')
  })

  it('sends the groups of the cards and none when there is no group', async () => {
    // Inventory 49 · case 07
    mock.onGet('/inventory/items/summary').reply(200, {
      success: true,
      data: { total_stock_value: null, active_items: 0, below_minimum: 0, active_categories: 0 },
    })
    await inventoryService.getSummary(null, [UUID])
    await inventoryService.getSummary(null, [])

    expect(http.getUri(mock.history.get[0]!)).toContain(`group_id=${UUID}`)
    expect(http.getUri(mock.history.get[1]!)).not.toContain('group_id')
  })

  it('sends group_id and a null category on the registration, and null clears the category on an update', async () => {
    // Inventory 49 · case 08
    mock.onPost('/inventory/items').reply(422, { success: false, error: { code: 'X', message: 'x' } })
    mock.onPatch(/\/inventory\/items\/.+/).reply(422, { success: false, error: { code: 'X', message: 'x' } })
    const payload = { name: 'A', group_id: UUID, category_id: null } as unknown as Parameters<typeof inventoryService.createItem>[0]

    await inventoryService.createItem(payload).catch(() => undefined)
    await inventoryService.updateItem(UUID, { group_id: UUID, category_id: null }).catch(() => undefined)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'A', group_id: UUID, category_id: null })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ group_id: UUID, category_id: null })
  })
})
