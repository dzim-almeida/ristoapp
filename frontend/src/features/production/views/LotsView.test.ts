import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { LOT, LOTS, LOTS_SUMMARY, lotCookItem, page, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import LotsView from './LotsView.vue'

const CATEGORY = '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'

let wrapper: VueWrapper | undefined
let router: Router
let host: ReturnType<typeof registerLabelReadingHost> | undefined

async function mountView(path = '/producao/lotes') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([routePath, name]) => ({ path: routePath, name, component: { render: () => null } })),
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(LotsView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-04T12:00:00Z'))
  vi.spyOn(productionService, 'getLotsSummary').mockResolvedValue(LOTS_SUMMARY)
  vi.spyOn(productionService, 'listItemCategoryOptions').mockResolvedValue([{ id: CATEGORY, name: 'Molhos' }])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('LotsView', () => {
  it('marks the current tab and links the two sections', async () => {
    // case 1
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const tabs = wrapper!.get('nav[aria-label="Seções de Produções"]')
    const current = tabs.get('[aria-current="page"]')
    expect(current.text()).toBe('Lotes e Validade')
    expect(tabs.findAll('a').map((link) => link.attributes('href'))).toEqual(['/producao', '/producao/lotes'])
  })

  it('lists the lots with the status, the relative expiry, the balance bar and "Menor prazo"', async () => {
    // case 2
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const rows = wrapper!.findAll('tbody tr')
    expect(rows).toHaveLength(3)
    expect(rows[0]!.text()).toContain('OP-2026-079')
    expect(rows[0]!.text()).toContain('Vencido')
    expect(rows[0]!.get('[data-part="expiry-text"]').text()).toBe('venceu há 2 h')
    expect(rows[0]!.get('[data-part="balance-bar"]').attributes('style')).toContain('width: 50%')
    expect(rows[0]!.text()).toContain('de 10 L · 5 etiquetas')
    expect(rows[1]!.text()).toContain('Vence em breve')
    expect(rows[1]!.get('[data-part="expiry-text"]').text()).toBe('vence em 16 h')
    expect(rows[2]!.get('[data-part="expiry-text"]').text()).toBe('vence em 2 dias')
    expect(rows[2]!.get('[data-part="shorter-expiry"]').text()).toBe('Menor prazo')
    expect(rows[2]!.text()).toContain('Refrigerado · até 4 °C')
    expect(rows[2]!.text()).toContain('5,5 L')
    expect(wrapper!.text()).toContain('Ordenado por validade (PVPS): o lote que vence primeiro sai primeiro.')
  })

  it('reads and writes the filters in the URL and shows "Exibindo 1 a N de N lotes"', async () => {
    // case 3
    const list = vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView(`/producao/lotes?situacao=vencido&categoria=${CATEGORY}&busca=molho`)

    expect(list).toHaveBeenLastCalledWith({ search: 'molho', status: 'expired', categoryId: CATEGORY, page: 1 })
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 3 de 3 lotes')

    const status = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por situação')!
    status.vm.$emit('update:modelValue', 'expiring')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ situacao: 'vence-em-breve', categoria: CATEGORY, busca: 'molho' })
  })

  it('shows the alert of the expired lots and filters them', async () => {
    // case 4
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const alert = wrapper!.get('[data-part="expired-alert"]')
    expect(alert.text()).toContain('2 lotes vencidos ainda têm saldo')
    await alert.get('button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ situacao: 'vencido' })
  })

  it('hides the alerts when there is nothing to tell', async () => {
    // case 4
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue({ ...LOTS_SUMMARY, expired_with_balance_count: 0 })
    await mountView()

    expect(wrapper!.find('[data-part="expired-alert"]').exists()).toBe(false)
  })

  it('shows the three summary cards', async () => {
    // case 5
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const cards = wrapper!.findAll('[data-part="lots-summary"] > li')
    expect(cards.map((card) => card.text())).toEqual(['Lotes válidos7', 'Vencem em 24 h2', 'Vencidos com saldo2'])
  })
})

describe('LotsView after the review (Production 14)', () => {
  async function menuItems(row: ReturnType<VueWrapper['find']>): Promise<HTMLElement[]> {
    await row.get('button[aria-label^="Ações para o lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
  }

  it('offers the detail on every lot and the discard only on an expired one with balance', async () => {
    // case 4
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()
    const rows = wrapper!.findAll('tbody tr')

    const expired = await menuItems(rows[0]!)
    expect(expired.map((item) => item.textContent?.trim())).toEqual(['Ver detalhes', 'Descartar lote'])
    expect(expired[0]!.getAttribute('href')).toBe(`/producao/lotes/${LOTS[0]!.id}`)
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
  })

  it('discards an expired lot from its row, through the loss dialog', async () => {
    // case 8
    const list = vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    const discard = vi.spyOn(productionService, 'discardLot').mockResolvedValue({ ...LOT, id: LOTS[0]!.id, code: 'OP-2026-079', balance: '0.000', status: 'depleted' })
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[0]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Descartar o lote OP-2026-079?')
    expect(dialog.textContent).toContain('Lançar perda de 5 L com o motivo "Validade vencida"?')
    const listsBefore = list.mock.calls.length
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Descartar lote')!.click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(LOTS[0]!.id)
    expect(wrapper!.get('[data-part="discarded-notice"]').text()).toBe('Lote OP-2026-079 descartado: perda de 5 L lançada.')
    expect(list.mock.calls.length).toBeGreaterThan(listsBefore)
  })

  it('keeps the dialog open with the reason when the discard is refused', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.spyOn(productionService, 'discardLot').mockRejectedValue(new ApiError(409, 'LOT_NOT_EXPIRED', 'O lote ainda não venceu.'))
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[0]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="alertdialog"]')!
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Descartar lote')!.click()
    await flushPromises()

    expect(document.body.querySelector('[role="alertdialog"]')!.textContent).toContain('O lote ainda não venceu.')
    expect(wrapper!.find('[data-part="discarded-notice"]').exists()).toBe(false)
  })

  it('has no notice of balance without lot nor the separation (Production 21)', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    expect(wrapper!.find('[data-part="unlotted-alert"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Separar insumo')
  })
})

describe('LotsView without stock (Production 21)', () => {
  it('shows the admin the balance in kg and the cook the portions only', async () => {
    // case 21
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page([LOTS[0]!, lotCookItem({ labels_in_stock: 3, portion_count: 4 })]))
    await mountView()

    const [manager, cook] = wrapper!.findAll('tbody tr')
    expect(manager!.text()).toContain('5 L')
    expect(manager!.find('[data-part="lot-portions"]').exists()).toBe(false)
    expect(cook!.get('[data-part="lot-portions"]').text()).toBe('3 de 4 porções de 2 L')
    expect(cook!.find('[data-part="balance-bar"]').exists()).toBe(false)
  })

  it('lists the cook "Porções" with a bar of the portions and no "Responsável", as the D01 (Production 21 Revisão 5)', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page([lotCookItem({ labels_in_stock: 3, portion_count: 4 })]))
    await mountView()

    const headers = wrapper!.findAll('thead th').map((cell) => cell.text())
    expect(headers).toContain('Porções')
    expect(headers).not.toContain('Saldo')
    expect(headers).not.toContain('Responsável')
    expect(wrapper!.get('[data-part="portions-bar"]').attributes('style')).toContain('width: 75%')
  })

  it('reads a label through the bridge without a request; without a host the button is gone', async () => {
    // case 22
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Ler etiqueta')).toBe(false)
    wrapper!.unmount()

    host = registerLabelReadingHost()
    await mountView()
    await wrapper!.findAll('button').find((node) => node.text() === 'Ler etiqueta')!.trigger('click')

    expect(host.pending.value).toEqual({ request: null })
  })
})
