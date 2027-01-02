import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { LOT, LOT_LABELS, LOTS, LOTS_SUMMARY, lotCookItem, page, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import LotsView from './LotsView.vue'

const CATEGORY = '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'

let wrapper: VueWrapper | undefined
let router: Router
let host: ReturnType<typeof registerLabelReadingHost> | undefined

/** The admin of the app: the write actions of the menu show (Production 23 §1.5). */
function adminSession() {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role: 'admin', is_owner: false },
  })
}

async function mountView(path = '/producao/lotes') {
  adminSession()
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

    const headers = wrapper!.findAll('thead th').map((cell) => cell.text())
    expect(headers[0]).toBe('Lote')
    expect(headers).not.toContain('Lote / Fabricação')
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

  it('offers the detail on every lot; "Descartar vencido" on an expired one and "Registrar perda" on the others (Production 23 cases 06 to 08)', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()
    const rows = wrapper!.findAll('tbody tr')

    const expired = await menuItems(rows[0]!)
    expect(expired.map((item) => item.textContent?.trim())).toEqual(['Ver detalhes', 'Descartar vencido'])
    expect(expired[0]!.getAttribute('href')).toBe(`/producao/lotes/${LOTS[0]!.id}`)
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()

    const expiring = await menuItems(rows[1]!)
    expect(expiring.map((item) => item.textContent?.trim())).toEqual(['Ver detalhes', 'Registrar perda'])
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
  })

  it('discards an expired lot from its row with its justification (Production 23 case 08)', async () => {
    const list = vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    const discard = vi.spyOn(productionService, 'discardLot').mockResolvedValue({ ...LOT, id: LOTS[0]!.id, code: 'OP-2026-079', balance: '0.000', status: 'depleted' })
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[0]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('O lote inteiro sai do estoque como perda por validade.')
    const listsBefore = list.mock.calls.length
    // Under ten characters the justification is refused, without a call
    const area = dialog.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Curto'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Descartar vencido')!.click()
    await flushPromises()
    expect(discard).not.toHaveBeenCalled()

    area.value = 'Venceu na geladeira do fundo'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Descartar vencido')!.click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(LOTS[0]!.id, { justification: 'Venceu na geladeira do fundo' })
    expect(wrapper!.get('[data-part="discarded-notice"]').text()).toBe('Lote OP-2026-079 descartado: perda de 5 L lançada.')
    expect(list.mock.calls.length).toBeGreaterThan(listsBefore)
  })

  it('registers the loss of a whole lot with the cause and the justification, without portions (Production 23 case 07)', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.spyOn(productionService, 'getLot').mockResolvedValue({ ...LOT, portioning: 'whole' } as never)
    const loss = vi.spyOn(productionService, 'registerLotLoss').mockResolvedValue({ ...LOT, id: LOTS[1]!.id, code: 'OP-2026-083' } as never)
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[1]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('O pote inteiro sai do estoque.')
    ;[...dialog.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim() === 'Estragou')!.click()
    const area = dialog.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Azedou na geladeira'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Confirmar perda')!.click()
    await flushPromises()

    expect(loss).toHaveBeenCalledWith(LOTS[1]!.id, { cause: 'spoiled', justification: 'Azedou na geladeira' })
    expect(wrapper!.get('[data-part="discarded-notice"]').text()).toBe('Perda registrada no lote OP-2026-083.')
  })

  it('registers the loss of two labels of a portioned lot, with the portion numbers (Production 23 case 06)', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.spyOn(productionService, 'getLot').mockResolvedValue({ ...LOT, portioning: 'portions' } as never)
    vi.spyOn(productionService, 'getLotLabels').mockResolvedValue(LOT_LABELS)
    const loss = vi.spyOn(productionService, 'registerLotLoss').mockResolvedValue({ ...LOT, id: LOTS[1]!.id, code: 'OP-2026-083' } as never)
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[1]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="dialog"]')!
    const boxes = [...dialog.querySelectorAll<HTMLInputElement>('[data-part="portions"] input')]
    expect(boxes.length).toBeGreaterThanOrEqual(2)
    boxes[0]!.click()
    boxes[1]!.click()
    await flushPromises()
    ;[...dialog.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim() === 'Contaminação')!.click()
    const area = dialog.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Caiu fora da embalagem'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Confirmar perda')!.click()
    await flushPromises()

    const body = loss.mock.calls[0]![1] as { portion_numbers?: number[] }
    expect(body).toEqual({ cause: 'contamination', justification: 'Caiu fora da embalagem', portion_numbers: [expect.any(Number), expect.any(Number)] })
    expect(body.portion_numbers?.[0]).not.toBe(body.portion_numbers?.[1])
  })

  it('keeps the dialog open with the reason when the discard is refused', async () => {
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.spyOn(productionService, 'discardLot').mockRejectedValue(new ApiError(409, 'LOT_NOT_EXPIRED', 'O lote ainda não venceu.'))
    await mountView()

    const items = await menuItems(wrapper!.findAll('tbody tr')[0]!)
    items[1]!.click()
    await flushPromises()
    const dialog = document.body.querySelector<HTMLElement>('[role="dialog"]')!
    const area = dialog.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Venceu na geladeira do fundo'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Descartar vencido')!.click()
    await flushPromises()

    expect(document.body.querySelector('[role="dialog"]')!.textContent).toContain('O lote ainda não venceu.')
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
