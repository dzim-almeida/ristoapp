import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { h } from 'vue'

import { operatorsService } from '@/shared/api/operators'
import { BaseTooltipProvider } from '@/shared/components'

import DeviceItemsView from './DeviceItemsView.vue'
import { deviceInventoryService } from './service'

const CARNES = '1d2c3b4a-0000-4000-8000-000000000001'
const BASES = '1d2c3b4a-0000-4000-8000-000000000002'
const MARCOS = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const RAW = {
  id: '3c5d7e9f-1a2b-4c3d-8e9f-0a1b2c3d4e5f',
  name: 'Filé mignon',
  unit: 'kg' as const,
  kind: 'raw' as const,
  category: { id: CARNES, name: 'Carnes' },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  is_resale: false,
}
const SEMI = {
  id: '4d6e8f0a-2b3c-4d5e-9f0a-1b2c3d4e5f60',
  name: 'Fundo de frango',
  unit: 'l' as const,
  kind: 'semi_prepared' as const,
  category: { id: BASES, name: 'Bases' },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  is_resale: false,
}

let wrapper: VueWrapper | undefined

function makeRouter() {
  const page = { render: () => null }
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/dispositivo/insumos', component: page },
      { path: '/dispositivo/producao/lotes', name: 'dispositivo-producao-lotes', component: page },
    ],
  })
}

async function mountView() {
  const router = makeRouter()
  await router.push('/dispositivo/insumos')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DeviceItemsView)) },
    {
      attachTo: document.body,
      global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }], router] },
    },
  )
  await flushPromises()
  return { router }
}

const rowOf = (name: string) => [...document.querySelectorAll<HTMLElement>('[data-part="item-row"]')].find((row) => row.textContent?.includes(name))
const buttonIn = (row: HTMLElement | undefined, label: string) => [...(row?.querySelectorAll<HTMLButtonElement>('button') ?? [])].find((node) => node.textContent?.trim() === label)

beforeEach(() => {
  vi.spyOn(deviceInventoryService, 'categoryOptions').mockResolvedValue([
    { id: CARNES, name: 'Carnes' },
    { id: BASES, name: 'Bases' },
  ])
  vi.spyOn(operatorsService, 'listOperators').mockResolvedValue([{ id: MARCOS, name: 'Marcos Silva' }])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('DeviceItemsView (Operational 13 §10.1)', () => {
  // case 02
  it('lists raw and semi-prepared items with name, unit and category, and no stock', async () => {
    vi.spyOn(deviceInventoryService, 'listItems').mockResolvedValue({ data: [RAW, SEMI], meta: { page: 1, page_size: 100, total_items: 2, total_pages: 1 } })
    await mountView()

    const raw = rowOf('Filé mignon')!
    expect(raw.textContent).toContain('kg')
    expect(raw.textContent).toContain('Carnes')
    expect(buttonIn(raw, 'Registrar perda')).toBeDefined()
    expect(buttonIn(raw, 'Ver lotes')).toBeUndefined()

    const semi = rowOf('Fundo de frango')!
    expect(semi.textContent).toContain('Bases')
    expect(buttonIn(semi, 'Ver lotes')).toBeDefined()
    expect(buttonIn(semi, 'Registrar perda')).toBeUndefined()

    expect(document.body.textContent).not.toMatch(/saldo|estoque atual/i)
  })

  it('shows the group, and an item with no category with no category text', async () => {
    // Inventory 49 · case 39
    vi.spyOn(deviceInventoryService, 'listItems').mockResolvedValue({
      data: [RAW, { ...SEMI, category: null }],
      meta: { page: 1, page_size: 100, total_items: 2, total_pages: 1 },
    })
    await mountView()

    expect(rowOf('Filé mignon')!.textContent).toContain('Geral')
    expect(rowOf('Filé mignon')!.textContent).toContain('Carnes')
    const semi = rowOf('Fundo de frango')!
    expect(semi.textContent).toContain('Geral')
    expect(semi.textContent).not.toContain('Bases')
    expect(semi.textContent).not.toContain('null')
  })

  it('opens the loss dialog from the raw row', async () => {
    vi.spyOn(deviceInventoryService, 'listItems').mockResolvedValue({ data: [RAW, SEMI], meta: { page: 1, page_size: 100, total_items: 2, total_pages: 1 } })
    await mountView()

    buttonIn(rowOf('Filé mignon'), 'Registrar perda')!.click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Declarar perda')
  })

  it('"Ver lotes" of a semi-prepared item goes to the lots of the device, searching by its name', async () => {
    vi.spyOn(deviceInventoryService, 'listItems').mockResolvedValue({ data: [RAW, SEMI], meta: { page: 1, page_size: 100, total_items: 2, total_pages: 1 } })
    const { router } = await mountView()
    const push = vi.spyOn(router, 'push')

    buttonIn(rowOf('Fundo de frango'), 'Ver lotes')!.click()
    await flushPromises()
    expect(push).toHaveBeenLastCalledWith({ name: 'dispositivo-producao-lotes', query: { busca: 'Fundo de frango' } })
  })

  it('says that nothing was found when the search has no item', async () => {
    vi.spyOn(deviceInventoryService, 'listItems').mockResolvedValue({ data: [], meta: { page: 1, page_size: 100, total_items: 0, total_pages: 0 } })
    await mountView()
    expect(document.body.textContent).toContain('Nenhum insumo encontrado.')
  })
})
