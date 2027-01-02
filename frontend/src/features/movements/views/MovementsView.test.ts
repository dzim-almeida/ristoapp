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

import MovementDrawer from '../components/MovementDrawer.vue'
import { MANUAL_MOVEMENT_GONE } from '../constants'
import { COUNT_CONSUMPTION, OUTGOING, PRODUCTION_OUTPUT, SALE_CONSUMPTION, SUMMARY, movement, movementItem, page } from '../fixtures'
import { movementsService } from '../service'
import ImportMovementsView from './ImportMovementsView.vue'
import MovementsView from './MovementsView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountMovementsView(path = '/movimentacoes', role: Role = 'admin', state?: { movementImportNotice: string }) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
      { path: '/movimentacoes/importar', name: 'movimentacoes-importar', component: { render: () => null } },
      { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
    ],
  })
  await router.push(path)
  if (state) router.options.history.replace(path, state)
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
const newButton = () => wrapper!.findAll('button').find((node) => node.text() === 'Nova movimentação')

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
    expect(wrapper!.text()).toContain('Acompanhe as entradas, as saídas, as perdas e os ajustes do estoque')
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

  it.each<Role>(['admin', 'stockist'])('opens "Nova movimentação" for the %s (Transactions 21 · case 06)', async (role) => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView('/movimentacoes', role)

    await newButton()!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Nova movimentação')
    // The four kinds in the drawer; no tab and no "Declarar perda" button in the page
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Ajuste')
    expect(wrapper!.find('[role="tablist"]').exists()).toBe(false)
    expect(button('Declarar perda')).toBeUndefined()
  })

  it('gives the cook no "Nova movimentação" and no tab (Transactions 21 · case 06)', async () => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView('/movimentacoes', 'cook')

    expect(newButton()).toBeUndefined()
    expect(wrapper!.find('[role="radiogroup"][aria-label="Tipo de movimentação"]').exists()).toBe(false)
    expect(wrapper!.find('[role="tablist"]').exists()).toBe(false)
  })

  it('says "Entrada registrada." and names the cut when it was received before it', async () => {
    // Transactions 20 · case 03 (the wording: utils.test.ts)
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView()
    await newButton()!.trigger('click')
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

  it('reviews a spreadsheet and confirms only the selected valid rows', async () => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    const post = vi.spyOn(http, 'post')
      .mockResolvedValueOnce({ data: { data: {
        headers: ['Tipo'], mapping: { type: 'Tipo' }, missing: [], file_hash: 'reviewed',
        rows: [
          { line: 2, status: 'valid', values: { type: 'Entrada', item: 'Farinha', quantity: '2', unit: 'kg' }, errors: [] },
          { line: 3, status: 'invalid', values: { type: 'Ajuste', item: 'Farinha' }, errors: ['Tipo não permitido.'] },
        ],
      } } })
      .mockResolvedValueOnce({ data: { data: { created: 1 } } })
    await mountMovementsView()
    await wrapper!.findAll('button').find((button) => button.text() === 'Importar movimentações')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('movimentacoes-importar')
    wrapper!.unmount()
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ImportMovementsView)) }, {
      attachTo: document.body,
      global: { plugins: [router, VueQueryPlugin] },
    })
    const view = wrapper.element
    const input = view.querySelector('input[type="file"]')!
    Object.defineProperty(input, 'files', { value: [new File(['Tipo'], 'movimentos.csv')] })
    input.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(view.textContent).toContain('Tipo não permitido.')
    const button = (label: string) => [...view.querySelectorAll('button')].find((node) => node.textContent?.trim() === label)!
    button('Selecionar válidas').click()
    await flushPromises()
    button('Cadastrar 1 movimentação').click()
    await flushPromises()
    expect(post.mock.calls[1]?.[0]).toBe('/inventory/movements/import/confirm')
    expect((post.mock.calls[1]?.[1] as FormData).get('lines')).toBe('[2]')
    expect(router.currentRoute.value.name).toBe('movimentacoes')
    expect(router.options.history.state.movementImportNotice).toBe('1 movimentação importada.')
  })

  it('shows the import notice once and clears it from the history', async () => {
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
    await mountMovementsView('/movimentacoes', 'admin', { movementImportNotice: '2 movimentações importadas.' })
    expect(wrapper!.text()).toContain('2 movimentações importadas.')
    expect(router.options.history.state.movementImportNotice).toBeUndefined()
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

      // Sales 43 (decision 267): the sales stopped writing off; only old records have this origin
      expect(filterSelect('Filtrar por origem').props('options')).toContainEqual({ value: 'sales', label: 'Vendas (antigas)' })

      filterSelect('Filtrar por origem').vm.$emit('update:modelValue', 'sales')
      await flushPromises()

      expect(list.mock.calls.at(-1)![0]).toMatchObject({ origin: 'sales' })
      expect(router.currentRoute.value.query).toMatchObject({ origem: 'vendas' })
    })

    it('filters by the purchase origin and writes it in the URL', async () => {
      // Transactions 22 · case 02
      const list = vi.spyOn(movementsService, 'listMovements').mockResolvedValue(page([]))
      await mountMovementsView()

      filterSelect('Filtrar por origem').vm.$emit('update:modelValue', 'purchasing')
      await flushPromises()

      expect(list.mock.calls.at(-1)![0]).toMatchObject({ origin: 'purchasing' })
      expect(router.currentRoute.value.query).toMatchObject({ origem: 'compras' })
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
