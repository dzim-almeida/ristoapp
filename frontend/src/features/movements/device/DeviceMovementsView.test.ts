import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { operatorsService } from '@/shared/api/operators'
import { BaseChipGroup, BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { myMovement } from '../fixtures'
import type { MyMovement, Paginated } from '../types'
import DeviceMovementsView from './DeviceMovementsView.vue'
import { deviceMovementsService } from './service'

let router: Router
let wrapper: VueWrapper | undefined
let host: ReturnType<typeof registerLabelReadingHost> | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

const rows = (data: MyMovement[]): Paginated<MyMovement> => ({
  data,
  meta: { page: 1, page_size: 50, total_items: data.length, total_pages: data.length ? 1 : 0 },
})

const READING = myMovement()
const BRUNO = myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-000000000002', actor_name: 'Bruno Lima', kind: 'label_return', use_id: null })

async function mountView(path = '/dispositivo/movimentacoes') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/dispositivo/movimentacoes', name: 'dispositivo-movimentacoes', component: { render: () => null } },
      { path: '/dispositivo/lotes', name: 'dispositivo-producao-lotes', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DeviceMovementsView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

async function choose(itemName: string, entry: string) {
  await wrapper!.get(`button[aria-label="Ações para ${itemName}"]`).trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes(entry))!.click()
  await flushPromises()
}

beforeEach(() => {
  vi.spyOn(operatorsService, 'listOperators').mockResolvedValue([
    { id: '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Ana Souza' },
    { id: '1f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Bruno Lima' },
  ])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('DeviceMovementsView (Operational 10 §11.8)', () => {
  it('lists the last 12 hours with "Quem" and filters by the chip of the cook', async () => {
    // case 23
    const list = vi.spyOn(deviceMovementsService, 'listKitchenMovements').mockResolvedValue(rows([READING, BRUNO]))
    await mountView()

    expect(wrapper!.text()).toContain('O que a cozinha fez nas últimas 12 horas.')
    expect(wrapper!.text()).toContain('Quem')
    expect(wrapper!.findAll('[data-part="actor"]').map((cell) => cell.text())).toEqual(['AS Ana Souza', 'BL Bruno Lima'])
    expect(wrapper!.find('[data-part="day-group"]').exists()).toBe(false)
    expect(wrapper!.text()).toContain('"Devolver" abre a leitura da etiqueta. Consultar não pede PIN.')
    expect(list).toHaveBeenCalledWith({ actorName: null, page: 1 })

    wrapper!.findComponent(BaseChipGroup).vm.$emit('update:modelValue', ['', 'Bruno Lima'])
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ quem: 'Bruno Lima' })
    expect(list).toHaveBeenLastCalledWith({ actorName: 'Bruno Lima', page: 1 })
  })

  it('"Devolver" opens the reading by the label; "Ver lote" goes to the lots of the device', async () => {
    // case 24
    vi.spyOn(deviceMovementsService, 'listKitchenMovements').mockResolvedValue(rows([READING]))
    host = registerLabelReadingHost()
    await mountView()

    await choose(READING.item.name, 'Devolver')
    expect(host.pending.value?.request).toEqual({ lotCode: 'OP-2026-084', portionLabel: 'Porção 3 de 10' })
    host.settle({ status: 'closed', changed: false })
    await flushPromises()

    await choose(READING.item.name, 'Ver lote')
    expect(router.currentRoute.value.name).toBe('dispositivo-producao-lotes')
    expect(router.currentRoute.value.query).toEqual({ busca: 'OP-2026-084' })
  })

  it('offers "Corrigir perda" to any cook: the PIN tells the author', async () => {
    const loss = myMovement({ kind: 'declared_loss', loss_id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000b1', cause: 'spoiled', use_id: null, can_edit: null })
    vi.spyOn(deviceMovementsService, 'listKitchenMovements').mockResolvedValue(rows([loss]))
    vi.spyOn(deviceMovementsService, 'searchItems').mockResolvedValue([])
    await mountView()

    await choose(loss.item.name, 'Corrigir perda')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Corrigir perda declarada')
  })

  it('shows the states of B10: loading, empty and error with "Tentar de novo"', async () => {
    // case 25
    let resolve!: (value: Paginated<MyMovement>) => void
    const list = vi.spyOn(deviceMovementsService, 'listKitchenMovements').mockReturnValueOnce(new Promise((done) => (resolve = done)))
    await mountView()
    expect(wrapper!.find('[data-part="loading"]').exists()).toBe(true)
    resolve(rows([]))
    await flushPromises()
    expect(wrapper!.find('[data-part="empty"]').text()).toContain('Nada foi registrado nas últimas 12 horas.')
    wrapper!.unmount()

    list.mockRejectedValueOnce(new ApiError(500, 'INTERNAL_ERROR', 'Falhou.')).mockResolvedValueOnce(rows([READING]))
    await mountView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as movimentações.')
    await wrapper!.findAll('button').find((node) => node.text() === 'Tentar de novo')!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('[data-part="my-movement-row"]')).toHaveLength(1)
  })
})
