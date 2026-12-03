import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import CancelLossDialog from '../components/CancelLossDialog.vue'
import DeclaredLossDialog from '../components/DeclaredLossDialog.vue'
import { myMovement } from '../fixtures'
import { movementsService } from '../service'
import type { MyMovement, Paginated } from '../types'
import MyMovementsView from './MyMovementsView.vue'

const LOSS_ID = '7a1b2c3d-4e5f-4a6b-8c7d-0000000000b1'
const at = (day: number, hour: number) => new Date(2026, 11, day, hour, 10).toISOString()

let router: Router
let wrapper: VueWrapper | undefined
let host: ReturnType<typeof registerLabelReadingHost> | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

const mine = (rows: MyMovement[], meta: Partial<Paginated<MyMovement>['meta']> = {}): Paginated<MyMovement> => ({
  data: rows,
  meta: { page: 1, page_size: 50, total_items: rows.length, total_pages: rows.length ? 1 : 0, ...meta },
})

async function mountView(path = '/minhas-movimentacoes') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook' },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/minhas-movimentacoes', name: 'minhas-movimentacoes', component: { render: () => null } },
      { path: '/producao/lotes', name: 'producao-lotes', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MyMovementsView)) },
    {
      attachTo: document.body,
      global: {
        plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
      },
    },
  )
  await flushPromises()
  return wrapper
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
const menuItem = (text: string) =>
  [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes(text))

async function openMenu(itemName: string) {
  await wrapper!.get(`button[aria-label="Ações para ${itemName}"]`).trigger('keydown', { key: 'Enter' })
  await flushPromises()
}

async function choose(itemName: string, entry: string) {
  await openMenu(itemName)
  menuItem(entry)!.click()
  await flushPromises()
}

const READING = myMovement({ occurred_at: at(3, 14) })
const LOSS = myMovement({
  id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a9',
  kind: 'declared_loss',
  item: { id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000c1', name: 'Leite integral', unit: 'l' },
  quantity: '2.000',
  lot_code: null,
  label: null,
  use_id: null,
  loss_id: LOSS_ID,
  cause: 'spoiled',
  can_edit: true,
  occurred_at: at(2, 9),
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date(2026, 11, 3, 18))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  vi.useRealTimers()
  vi.restoreAllMocks()
  document.body.innerHTML = ''
})

describe('MyMovementsView (Inventory 34)', () => {
  it('shows the title, the two buttons and the days in the order of the API', async () => {
    // Case 9
    host = registerLabelReadingHost()
    vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING, LOSS]))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Minhas movimentações')
    expect(wrapper!.text()).toContain('O que você registrou nos últimos 7 dias.')
    expect(button('Declarar perda')).toBeDefined()
    expect(button('Ler etiqueta')).toBeDefined()
    expect(wrapper!.findAll('[data-part="day-group"] h2').map((node) => node.text())).toEqual(['Hoje, 03/12', 'Ontem, 02/12'])
  })

  it('writes the badge and the texts of the six kinds', async () => {
    // Case 10
    const rows = [
      READING,
      myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a2', kind: 'label_return', occurred_at: at(3, 13) }),
      myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a3', kind: 'label_leftover', occurred_at: at(3, 12) }),
      myMovement({
        id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a4',
        kind: 'production',
        lot_code: null,
        label: null,
        reference_code: 'OP-2026-091',
        quantity: '5.000',
        occurred_at: at(3, 11),
      }),
      { ...LOSS, occurred_at: at(3, 10) },
      myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a6', kind: 'discard', label: null, occurred_at: at(3, 9) }),
    ]
    vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine(rows))

    await mountView()

    const lines = wrapper!.findAll('[data-part="my-movement-row"]').map((row) => row.text())
    expect(lines[0]).toContain('Leitura')
    expect(lines[0]).toContain('Molho de Tomate Rústico · Porção 3 de 10')
    expect(lines[0]).toContain('OP-2026-084')
    expect(lines[0]).toContain('0,5 kg')
    expect(lines[1]).toContain('Devolução')
    expect(lines[2]).toContain('Sobra')
    expect(lines[3]).toContain('Produção concluída')
    expect(lines[3]).toContain('OP-2026-091')
    expect(lines[4]).toContain('Perda declarada')
    expect(lines[4]).toContain('Estragou')
    expect(lines[4]).toContain('2 L')
    expect(lines[5]).toContain('Descarte')
    expect(lines[5]).not.toContain('Porção')
  })

  it('offers the menu of a reading and of an editable loss, and none on a loss that cannot change', async () => {
    // Case 11
    host = registerLabelReadingHost()
    const fixed = { ...LOSS, id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a7', item: { ...LOSS.item, name: 'Ovos' }, can_edit: false }
    vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING, LOSS, fixed]))

    await mountView()

    await openMenu('Molho de Tomate Rústico')
    expect(menuItem('Ver lote')).toBeDefined()
    expect(menuItem('Devolver')).toBeDefined()
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()

    await openMenu('Leite integral')
    expect(menuItem('Corrigir perda')).toBeDefined()
    expect(menuItem('Cancelar a declaração')).toBeDefined()

    expect(wrapper!.find('button[aria-label="Ações para Ovos"]').exists()).toBe(false)
  })

  it('"Devolver" asks the bridge for the label and reloads once something changed', async () => {
    // Case 12
    host = registerLabelReadingHost()
    const list = vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING]))
    await mountView()

    await choose('Molho de Tomate Rústico', 'Devolver')

    expect(host.pending.value?.request).toEqual({ lotCode: 'OP-2026-084', portionLabel: 'Porção 3 de 10' })
    host.settle({ status: 'closed', changed: true })
    await flushPromises()
    expect(list).toHaveBeenCalledTimes(2)
  })

  it('hides "Ler etiqueta" and "Devolver" without a host', async () => {
    // Case 13
    vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING]))

    await mountView()

    expect(button('Ler etiqueta')).toBeUndefined()
    await openMenu('Molho de Tomate Rústico')
    expect(menuItem('Ver lote')).toBeDefined()
    expect(menuItem('Devolver')).toBeUndefined()
  })

  it('"Declarar perda" opens the dialog; the save shows the notice and reloads', async () => {
    // Case 14
    const list = vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING]))
    await mountView()

    await button('Declarar perda')!.trigger('click')
    const dialog = wrapper!.findComponent(DeclaredLossDialog)
    expect(dialog.props('open')).toBe(true)
    expect(dialog.props('request')).toEqual({ mode: 'declare' })

    dialog.vm.$emit('saved', { id: LOSS_ID, item: LOSS.item, quantity: '2.000', unit: 'l' }, 'declare')
    await flushPromises()

    expect(wrapper!.text()).toContain('Perda declarada: 2 L de Leite integral.')
    expect(list).toHaveBeenCalledTimes(2)
  })

  it('"Corrigir perda" opens the dialog on the draft; "Cancelar a declaração" opens the cancel dialog', async () => {
    // Case 15
    const list = vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([LOSS]))
    await mountView()

    await choose('Leite integral', 'Corrigir perda')
    const dialog = wrapper!.findComponent(DeclaredLossDialog)
    expect(dialog.props('open')).toBe(true)
    expect(dialog.props('request')).toMatchObject({
      mode: 'edit',
      loss: { id: LOSS_ID, quantity: '2.000', cause: 'spoiled', createdAt: LOSS.occurred_at, countCode: null },
    })
    dialog.vm.$emit('update:open', false)
    await flushPromises()

    await choose('Leite integral', 'Cancelar a declaração')
    const cancel = wrapper!.findComponent(CancelLossDialog)
    expect(cancel.props('open')).toBe(true)
    expect(cancel.props('loss')).toMatchObject({ id: LOSS_ID, quantity: '2.000', unit: 'l', item: { name: 'Leite integral' } })

    cancel.vm.$emit('cancelled', cancel.props('loss'))
    await flushPromises()
    expect(wrapper!.text()).toContain('Perda cancelada.')
    expect(list).toHaveBeenCalledTimes(2)
  })

  it('shows loading, the error with "Tentar de novo" and the empty state', async () => {
    // Case 16
    let resolve!: (value: Paginated<MyMovement>) => void
    const list = vi
      .spyOn(movementsService, 'listMyMovements')
      .mockReturnValueOnce(new Promise((done) => (resolve = done)))
      .mockRejectedValueOnce(new Error('boom'))
      .mockResolvedValue(mine([]))

    await mountView()
    expect(wrapper!.find('[data-part="loading"]').exists()).toBe(true)
    resolve(mine([READING]))
    await flushPromises()
    expect(wrapper!.find('[data-part="loading"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as movimentações.')
    await button('Tentar de novo')!.trigger('click')
    await flushPromises()

    expect(list).toHaveBeenCalledTimes(3)
    expect(wrapper!.get('[data-part="empty"]').text()).toContain('Você não registrou nada nos últimos 7 dias.')
  })

  it('asks the page of the URL, and shows no pagination with one page', async () => {
    // Case 17
    const list = vi
      .spyOn(movementsService, 'listMyMovements')
      .mockResolvedValueOnce(mine([READING], { page: 2, total_items: 60, total_pages: 2 }))
      .mockResolvedValue(mine([READING]))

    await mountView('/minhas-movimentacoes?pagina=2')
    expect(list).toHaveBeenCalledWith(2)
    expect(wrapper!.findComponent({ name: 'BasePagination' }).exists()).toBe(true)
    wrapper!.unmount()

    await mountView()
    expect(list).toHaveBeenLastCalledWith(1)
    expect(wrapper!.findComponent({ name: 'BasePagination' }).exists()).toBe(false)
  })

  it('"Ver lote" goes to the lots with the code in the search', async () => {
    // Case 18
    vi.spyOn(movementsService, 'listMyMovements').mockResolvedValue(mine([READING]))
    await mountView()

    await choose('Molho de Tomate Rústico', 'Ver lote')

    expect(router.currentRoute.value.name).toBe('producao-lotes')
    expect(router.currentRoute.value.query).toEqual({ busca: 'OP-2026-084' })
  })
})
