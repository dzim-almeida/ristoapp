import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import DeclaredLossDialog from '../components/DeclaredLossDialog.vue'
import MovementDrawer from '../components/MovementDrawer.vue'
import { MANUAL_MOVEMENT_GONE } from '../constants'
import {
  COUNT_CONSUMPTION,
  LOSSES_SUMMARY,
  OUTGOING,
  PRODUCTION_OUTPUT,
  SALE_CONSUMPTION,
  SUMMARY,
  declaredLoss,
  movement,
  movementItem,
  page,
} from '../fixtures'
import { declaredLossesService, movementsService } from '../service'
import type { DeclaredLoss, Paginated } from '../types'
import MovementsView from './MovementsView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountMovementsView(path = '/movimentacoes', role: Role = 'admin') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
      { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementsView)) },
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

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!
const lossesPage = (losses: DeclaredLoss[]): Paginated<DeclaredLoss> => ({
  data: losses,
  meta: { page: 1, page_size: 20, total_items: losses.length, total_pages: losses.length ? 1 : 0 },
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(movementsService, 'getSummary').mockResolvedValue(SUMMARY)
  vi.spyOn(movementsService, 'listCategoryOptions').mockResolvedValue([{ id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Carnes' }])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('MovementsView', () => {
  it('renders the cards, the count and the rows, without the header and the help card', async () => {
    // Transactions 05 · case 14
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([movement(), OUTGOING]))

    await mountMovementsView()

    expect(wrapper!.get('h1').text()).toBe('Movimentações')
    expect(wrapper!.text()).toContain('Acompanhe as entradas do estoque e o que a contagem, as etiquetas e a produção registraram.')
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 1.500,00')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 2 de 2 movimentações')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(2)
    // Transactions 10 · case 03: no explanatory header and no help card; the card keeps its name
    expect(wrapper!.findComponent({ name: 'BaseSectionHeader' }).exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Como realizar um estorno?')
    expect(wrapper!.find('[aria-label="Histórico de movimentações"]').exists()).toBe(true)
  })

  it('asks the API with the month in the browser and the filters of the URL', async () => {
    const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))

    await mountMovementsView('/movimentacoes?tipo=descarte&busca=file')

    const query = list.mock.calls[0]![0]
    expect(query).toMatchObject({ type: 'waste', itemKind: null, search: 'file', page: 1 })
    expect(new Date(query.period.createdFrom).getDate()).toBe(1)
  })

  it('asks the API the exact instants of the dashboard period, with the reversals of the type', async () => {
    // Transactions 21 · cases 5 and 13
    const reversal = movement({
      id: '4f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c',
      code: 'MV-4F2A9C1B',
      movement_type: 'reversal',
      quantity: '-15.000',
      total_value: '-1500.00',
      reversal_of: { id: '3f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c', code: 'MV-3F2A9C1B' },
      is_reversible: false,
    })
    const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([movement(), reversal]))

    await mountMovementsView('/movimentacoes?tipo=entrada&periodo=painel&de=2026-11-23T07:00:00.000Z&ate=2026-11-30T07:00:00.000Z')

    const query = list.mock.calls[0]![0]
    expect(query).toMatchObject({ type: 'purchase', includeReversals: true, period: { createdFrom: '2026-11-23T07:00:00.000Z', createdTo: '2026-11-30T07:00:00.000Z' } })
    expect(movementsService.getSummary).toHaveBeenCalledWith({ createdFrom: '2026-11-23T07:00:00.000Z', createdTo: '2026-11-30T07:00:00.000Z' })
    expect(wrapper!.findAll('tbody tr')).toHaveLength(2)
    expect(wrapper!.text()).toContain('MV-4F2A9C1B')
    expect(wrapper!.get('[data-part="panel-period"]').text()).toContain('Período do painel')
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('Entradas no período')
  })

  it('asks "Saída sem leitura" as the count consumption of a semi-prepared item', async () => {
    // Transactions 20 · case 06
    const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))

    await mountMovementsView('/movimentacoes?tipo=saida-sem-leitura&origem=vendas')

    expect(list.mock.calls[0]![0]).toMatchObject({ type: 'count_consumption', itemKind: 'semi_prepared', origin: 'sales' })
  })

  it('tells an empty period from empty filters', async () => {
    // Transactions 05 · case 15
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))

    await mountMovementsView()
    expect(wrapper!.text()).toContain('Nenhuma movimentação neste período.')
    wrapper!.unmount()

    await mountMovementsView('/movimentacoes?tipo=descarte')
    expect(wrapper!.text()).toContain('Nenhuma movimentação encontrada com esses filtros.')
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Limpar filtros')).toBe(true)
  })

  it('shows the error and tries again', async () => {
    // Transactions 05 · case 16
    const list = vi.spyOn(movementsService, 'listMovements').mockRejectedValue(new Error('rede'))

    await mountMovementsView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as movimentações.')

    list.mockResolvedValue(page([movement()]))
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(list).toHaveBeenCalledTimes(2)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(1)
  })

  it('shows the calendar for "Personalizado" and writes the period in the URL', async () => {
    // Transactions 05 · case 17
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView('/movimentacoes?periodo=personalizado&de=2026-10-01&ate=2026-10-13')

    const picker = wrapper!.find('button[aria-haspopup="dialog"]')
    expect(picker.exists()).toBe(true)
    const name = picker.attributes('aria-labelledby')!.split(' ').map((id) => document.getElementById(id)?.textContent)
    expect(name).toEqual(['Período personalizado', '01/10/2026 – 13/10/2026'])

    await picker.trigger('click')
    await flushPromises()
    const day = (text: string) =>
      [...document.querySelectorAll<HTMLElement>('[data-reka-calendar-cell-trigger]')].find(
        (cell) => cell.textContent?.trim() === text && !cell.hasAttribute('data-outside-view'),
      )!
    day('5').click()
    await flushPromises()
    day('9').dispatchEvent(new MouseEvent('mouseenter'))
    day('9').click()
    await flushPromises()

    expect(router.currentRoute.value.query).toMatchObject({ periodo: 'personalizado', de: '2026-10-05', ate: '2026-10-09' })
  })

  it('opens the details panel from the row menu', async () => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([movement()]))
    await mountMovementsView()

    await wrapper!.get('button[aria-label="Ações para MV-3F2A9C1B"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const item = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes('Ver detalhes'))!
    item.click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Detalhes do lançamento')
  })

  it.each<Role>(['admin', 'stockist'])('opens "Nova Entrada" and "Declarar perda" for the %s', async (role) => {
    // Transactions 06 · case 19; buttons of Transactions 20 §5.1
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView('/movimentacoes', role)

    await button('Nova Entrada').trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Nova Entrada')
    wrapper!.findComponent(MovementDrawer).vm.$emit('update:open', false)
    await flushPromises()

    await button('Declarar perda').trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('A perda só explica a diferença.')
  })

  it('says "Entrada registrada." and names the cut when it was received before it', async () => {
    // Transactions 20 · case 03 (the wording: utils.test.ts)
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView()
    await button('Nova Entrada').trigger('click')
    await flushPromises()

    const drawer = wrapper!.findComponent(MovementDrawer)
    drawer.vm.$emit('update:open', false)
    drawer.vm.$emit('created', movement(), null)
    await flushPromises()
    expect(wrapper!.get('[role="alert"], [role="status"]').text()).toBe('Entrada registrada.')

    drawer.vm.$emit(
      'created',
      movement({ effective_at: new Date(2026, 10, 28, 10, 0).toISOString() }),
      new Date(2026, 10, 29, 23, 0).toISOString(),
    )
    await flushPromises()
    expect(wrapper!.text()).toContain('Ela foi recebida antes do corte de 29/11')
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('says what was declared or corrected (Transactions 20 §5.5)', async () => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView()
    const dialog = wrapper!.findComponent(DeclaredLossDialog)
    const saved = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', item: { id: movementItem().id, name: 'Tomate', unit: 'kg' }, quantity: '2.000', unit: 'kg' }

    dialog.vm.$emit('saved', saved, 'declare')
    await flushPromises()
    expect(wrapper!.text()).toContain('Perda declarada: 2 kg de Tomate.')

    dialog.vm.$emit('saved', { ...saved, quantity: '1.500' }, 'edit')
    await flushPromises()
    expect(wrapper!.text()).toContain('Perda corrigida: 1,5 kg de Tomate.')
  })

  it('reverses from the row menu and says so', async () => {
    // Transactions 07 · case 13
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([OUTGOING]))
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(
      movementItem({ id: OUTGOING.item.id, stock: '50.500', average_cost: '92.4041', last_purchase_cost: '100.0000' }),
    )
    const reverse = vi
      .spyOn(movementsService, 'reverseMovement')
      .mockResolvedValue(movement({ movement_type: 'reversal', reversal_of: { id: OUTGOING.id, code: OUTGOING.code } }))
    await mountMovementsView()

    await wrapper!.get('button[aria-label="Ações para MV-7A1B2C3D"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes('Estornar'))!.click()
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    const reason = dialog.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Saída lançada em duplicidade.'
    reason.dispatchEvent(new Event('input'))
    const password = dialog.querySelector<HTMLInputElement>('input[name="password"]')!
    password.value = 'Senha@2026'
    password.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Confirmar estorno')!.click()
    await flushPromises()

    expect(reverse).toHaveBeenCalledWith(OUTGOING.id, { reason: 'Saída lançada em duplicidade.', password: 'Senha@2026' })
    expect(wrapper!.text()).toContain('Estorno de MV-7A1B2C3D registrado.')
  })

  describe('sale lines (Transactions 17)', () => {
    const filterSelect = (label: string) =>
      wrapper!.findAllComponents(BaseSelect).find((component) => component.props('label') === label)!

    it('renders manual, production and sale lines from the API without a contract error', async () => {
      // Transactions 17 · case 14: the real parse of the service runs
      configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
      const mock = new MockAdapter(http)
      mock.onGet('/inventory/movements').reply(200, { success: true, ...page([movement(), PRODUCTION_OUTPUT, SALE_CONSUMPTION, COUNT_CONSUMPTION]) })

      try {
        await mountMovementsView()

        expect(wrapper!.findAll('tbody tr')).toHaveLength(4)
        expect(wrapper!.text()).toContain('Consumo da contagem')
        expect(wrapper!.text()).toContain('Consumo de vendas')
        expect(wrapper!.text()).toContain('Entrada de produção')
        expect(wrapper!.text()).not.toContain('Não foi possível carregar as movimentações.')
      } finally {
        mock.restore()
      }
    })

    it('filters by the sales origin and writes it in the URL', async () => {
      // Transactions 17 · case 15
      const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
      await mountMovementsView()

      filterSelect('Filtrar por origem').vm.$emit('update:modelValue', 'sales')
      await flushPromises()

      expect(list.mock.calls.at(-1)![0]).toMatchObject({ origin: 'sales' })
      expect(router.currentRoute.value.query).toMatchObject({ origem: 'vendas' })
    })

    it('filters by a new type and writes it in the URL', async () => {
      // Transactions 17 · case 16; the types of Transactions 20 §6.2
      const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
      await mountMovementsView()

      filterSelect('Filtrar por tipo').vm.$emit('update:modelValue', 'consumo-producao')
      await flushPromises()

      expect(list.mock.calls.at(-1)![0]).toMatchObject({ type: 'production_use', origin: 'production' })
      expect(router.currentRoute.value.query).toMatchObject({ tipo: 'consumo-producao' })
    })
  })
})

describe('MovementsView with the old shortcuts (Transactions 19 and 20 · case 04)', () => {
  const SHORTCUT = `novo=ajuste&insumo=${movementItem().id}&sentido=reducao&quantidade=7&motivo=Contagem%20CT-0031`
  const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')

  beforeEach(() => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([movement()], { page: 2, total_items: 41, total_pages: 3 }))
  })

  it('opens nothing on ?novo=ajuste, says why and keeps the other parameters', async () => {
    await mountMovementsView(`/movimentacoes?${SHORTCUT}&busca=file&pagina=2`)

    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain(MANUAL_MOVEMENT_GONE)
    expect(router.currentRoute.value.query).toEqual({ busca: 'file', pagina: '2' })
  })

  it('says nothing to the cook and still cleans the URL', async () => {
    await mountMovementsView(`/movimentacoes?${SHORTCUT}`, 'cook')

    expect(dialog()).toBeNull()
    expect(wrapper!.text()).not.toContain(MANUAL_MOVEMENT_GONE)
    expect(router.currentRoute.value.query).toEqual({})
  })
})

describe('MovementsView tabs (Transactions 20 · case 07)', () => {
  beforeEach(() => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    vi.spyOn(declaredLossesService, 'listLosses').mockResolvedValue(lossesPage([declaredLoss()]))
    vi.spyOn(declaredLossesService, 'getSummary').mockResolvedValue(LOSSES_SUMMARY)
  })

  // H01: the tabs are the segmented control of the inventory (brand tone), not underlined tabs
  const tab = (name: string) => wrapper!.findAll('[role="radio"]').find((node) => node.text() === name)!

  it('opens the losses tab from the URL', async () => {
    await mountMovementsView('/movimentacoes?aba=perdas')

    expect(tab('Perdas declaradas').attributes('aria-checked')).toBe('true')
    expect(wrapper!.find('[role="tab"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="losses-banner"]').exists()).toBe(true)
    // J-2 (H01): the subtitle follows the tab
    expect(wrapper!.get('header p.text-text-muted').text()).toBe('Acompanhe as entradas do estoque e as perdas declaradas.')
    expect(wrapper!.find('[aria-label="Histórico de movimentações"]').exists()).toBe(false)
  })

  it('asks the losses of the dashboard period and cause', async () => {
    // Transactions 21 · case 6
    await mountMovementsView('/movimentacoes?aba=perdas&perda-periodo=painel&perda-de=2026-11-23T07:00:00.000Z&perda-ate=2026-11-30T07:00:00.000Z&causa=spoiled')

    expect(declaredLossesService.listLosses).toHaveBeenLastCalledWith(
      expect.objectContaining({ occurredFrom: '2026-11-23T07:00:00.000Z', occurredTo: '2026-11-30T07:00:00.000Z', cause: 'spoiled' }),
    )
    expect(wrapper!.get('[data-part="panel-period"]').text()).toContain('Período do painel: 23/11, 04:00 a 30/11, 04:00')
  })

  it('keeps the dashboard period of each tab when switching', async () => {
    // Transactions 21 · case 10 (regression of Transactions 20 · case 07)
    const movementsKeys = { periodo: 'painel', de: '2026-11-23T07:00:00.000Z', ate: '2026-11-30T07:00:00.000Z' }
    const lossesKeys = { 'perda-periodo': 'painel', 'perda-de': '2026-11-23T07:00:00.000Z', 'perda-ate': '2026-11-30T07:00:00.000Z' }
    await mountMovementsView(`/movimentacoes?${new URLSearchParams({ ...movementsKeys, ...lossesKeys })}`)

    await tab('Perdas declaradas').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ ...movementsKeys, ...lossesKeys, aba: 'perdas' })

    await tab('Movimentações').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ ...movementsKeys, ...lossesKeys })
  })

  it('switches tabs keeping the filters of each one', async () => {
    await mountMovementsView('/movimentacoes?tipo=entrada&causa=spoiled')

    await tab('Perdas declaradas').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ tipo: 'entrada', causa: 'spoiled', aba: 'perdas' })
    expect(declaredLossesService.listLosses).toHaveBeenCalledWith(expect.objectContaining({ cause: 'spoiled' }))

    await tab('Movimentações').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ tipo: 'entrada', causa: 'spoiled' })
  })
})
