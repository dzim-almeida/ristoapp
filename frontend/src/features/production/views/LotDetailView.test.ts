import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { labelUse, LOT, LOT_FOR_COOK, LOT_ID, LOT_LABELS, LOT_ORDER, LOT_MOVEMENTS, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import LotDetailView from './LotDetailView.vue'

let wrapper: VueWrapper | undefined
let router: Router
let print: ReturnType<typeof vi.fn>
let host: ReturnType<typeof registerLabelReadingHost> | undefined

async function mountView(role: Role = 'admin', query = '') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([routePath, name]) => ({ path: routePath, name, component: { render: () => null } })),
  })
  await router.push(`/producao/lotes/${LOT_ID}${query}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(LotDetailView, { lotId: LOT_ID })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === text)
const labelRows = () => wrapper!.get('[aria-labelledby="lot-labels-title"]').findAll('tbody tr')

/** Opens the "Ações" menu of a label and gives its items. */
async function rowMenu(label: string) {
  await wrapper!.get(`button[aria-label="Ações para ${label}"]`).trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
}
const menuItem = (items: HTMLElement[], text: string) => items.find((item) => item.textContent?.trim().startsWith(text))

/** The print opens; the browser's dialog closes at once. */
async function settlePrint() {
  await flushPromises()
  window.dispatchEvent(new Event('afterprint'))
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(productionService, 'getLot').mockResolvedValue(LOT)
  vi.spyOn(productionService, 'getLotLabels').mockResolvedValue(LOT_LABELS)
  vi.spyOn(productionService, 'getOrder').mockResolvedValue(LOT_ORDER)
  vi.spyOn(productionService, 'listLotMovements').mockResolvedValue(LOT_MOVEMENTS)
  vi.spyOn(productionService, 'listLotLabelUses').mockResolvedValue([])
  print = vi.fn()
  vi.stubGlobal('print', print)
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('LotDetailView', () => {
  it('shows the cards, the details and the QR of the lot with its code to copy', async () => {
    // case 6
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Molho de Tomate Base')
    expect(wrapper!.get('[data-part="lot-header"]').text()).toContain('OP-2026-084')
    expect(wrapper!.get('[data-part="lot-header"]').text()).toContain('Válido')
    const summary = wrapper!.get('[data-part="lot-summary"]').text()
    expect(summary).toContain('5,5 L')
    expect(wrapper!.get('[data-part="lot-portions"]').text()).toBe('3 de 4 porções de 2 L e 1 sobra de 1,5 L')
    expect(summary).toContain('Refrigerado')
    expect(summary).toContain('até 4 °C · prazo de 3 dias')
    expect(summary).toContain('4 × 2 L')
    expect(summary).toContain('+ restante de 1,5 L · 5 etiquetas')
    expect(wrapper!.get('[data-part="lot-qr"]').attributes('data-value')).toBe(`${window.location.origin}/l/${LOT_ID}`)
    expect(button('Copiar código')).toBeDefined()
  })

  it('lists the labels with their status and "—" without any reading', async () => {
    // case 8
    await mountView()

    const rows = labelRows()
    expect(rows).toHaveLength(5)
    expect(wrapper!.get('[aria-labelledby="lot-labels-title"]').findAll('thead th').map((cell) => cell.text())).toEqual([
      'Etiqueta',
      'Quantidade',
      'Situação',
      'Última leitura',
      'Ações',
    ])
    expect(rows[0]!.text()).toContain('Usada')
    expect(rows[1]!.text()).toContain('Guardada')
    expect(rows[1]!.get('[data-part="last-use"]').text()).toBe('—')
  })

  it('records and prints every printable label, one page each, with the company of the session', async () => {
    // case 9
    const record = vi.spyOn(productionService, 'registerLabelPrints').mockResolvedValue(LOT_LABELS)
    await mountView()

    await button('Imprimir Todas')!.trigger('click')
    await flushPromises()

    expect(record).toHaveBeenCalledWith(LOT_ID, LOT_LABELS.labels.slice(1).map((label) => label.portion_id))
    expect(print).toHaveBeenCalledTimes(1)
    const pages = document.querySelectorAll('.label-print-page')
    expect(pages).toHaveLength(4)
    expect(pages[0]!.textContent).toContain('MOLHO DE TOMATE BASE - 2 L')
    expect(pages[0]!.textContent).toContain('Restaurante Bella Massa')
    expect(pages[3]!.textContent).toContain('Restante')
    await settlePrint()
  })

  it('disables the print of a used portion with the reason', async () => {
    // case 10
    await mountView()

    const printUsed = menuItem(await rowMenu('Porção 1 de 4'), 'Reimprimir')!
    expect(printUsed.textContent?.trim()).toBe('Reimprimir: Esta porção não está mais no estoque.')
    expect(printUsed.getAttribute('aria-disabled') ?? printUsed.getAttribute('data-disabled')).not.toBeNull()
  })

  it('shows LOT_EXPIRED and prints nothing', async () => {
    // case 11
    const message = 'Este lote venceu. Descarte-o em vez de imprimir.'
    vi.spyOn(productionService, 'registerLabelPrints').mockRejectedValue(new ApiError(409, 'LOT_EXPIRED', message))
    await mountView()

    menuItem(await rowMenu('Porção 2 de 4'), 'Reimprimir')!.click()
    await flushPromises()

    expect(wrapper!.get('[data-part="print-error"]').text()).toBe(message)
    expect(print).not.toHaveBeenCalled()
  })

  it('prints every label when it opens with ?imprimir=todas', async () => {
    // case 12
    const record = vi.spyOn(productionService, 'registerLabelPrints').mockResolvedValue(LOT_LABELS)
    await mountView('admin', '?imprimir=todas')
    await flushPromises()

    expect(record).toHaveBeenCalledTimes(1)
    expect(print).toHaveBeenCalledTimes(1)
    expect(router.currentRoute.value.query).toEqual({})
    await settlePrint()
  })

  it('discards an expired lot with its justification; a valid one has no discard (Production 23 case 08)', async () => {
    await mountView()
    await wrapper!.get('button[aria-label="Mais ações do lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(document.body.textContent).not.toContain('Descartar vencido')
    wrapper!.unmount()

    vi.mocked(productionService.getLot).mockResolvedValue({ ...LOT, status: 'expired', balance: '3.000' })
    const discard = vi.spyOn(productionService, 'discardLot').mockResolvedValue({ ...LOT, status: 'depleted', balance: '0.000' })
    await mountView()
    await wrapper!.get('button[aria-label="Mais ações do lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Descartar vencido'))!.click()
    await flushPromises()

    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('O lote inteiro sai do estoque como perda por validade.')
    const area = dialog.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Venceu na câmara fria'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Descartar vencido')!.click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(LOT_ID, { justification: 'Venceu na câmara fria' })
    expect(wrapper!.text()).toContain('Lote OP-2026-084 descartado.')
  })

  it('lists the recipe inputs from the order: the raw without lot, the semi with the lots read (Production 21 Revisão 5)', async () => {
    // case 7
    await mountView()

    expect(productionService.getOrder).toHaveBeenCalledWith(LOT.reference_id)
    const section = wrapper!.get('[aria-labelledby="lot-inputs-title"]')
    expect(section.text()).toContain('Insumos da ficha')
    const rows = section.findAll('tbody tr')
    expect(rows[0]!.text()).toContain('Tomate Italiano')
    expect(rows[0]!.get('[data-part="origin-lot"]').text()).toBe('Sem lote')
    expect(rows[1]!.get('[data-part="input-kind"]').text()).toBe('Produzido')
    const origins = rows[1]!.findAll('[data-part="origin-lot"]')
    expect(origins[0]!.text()).toContain('OP-2026-077')
    expect(origins[1]!.text()).toBe('Sem lote')
  })

  it('neither asks nor shows the history of the lot to the cook (Production 21 Revisão 5)', async () => {
    // GET lots/{id}/movements is the writers' (Inventory 33 D1): the cook got a 403 and an empty table
    vi.mocked(productionService.getLot).mockResolvedValue(LOT_FOR_COOK)
    await mountView('cook')

    expect(productionService.listLotMovements).not.toHaveBeenCalled()
    expect(wrapper!.find('[aria-labelledby="lot-movements-title"]').exists()).toBe(false)
  })

  it('lists the history with "Consumo em OP" and the balance of the lot', async () => {
    // case 15
    await mountView()

    const rows = wrapper!.get('[aria-labelledby="lot-movements-title"]').findAll('tbody tr')
    expect(rows[0]!.text()).toContain('Consumo em OP')
    expect(rows[0]!.text()).toContain('OP-2026-091')
    expect(rows[0]!.text()).toContain('−2 L')
    expect(rows[0]!.text()).toContain('5,5 L')
    expect(rows[1]!.text()).toContain('+9,5 L')
  })

  it('shows "Lote não encontrado" for a lot of another company', async () => {
    // case 16
    vi.mocked(productionService.getLot).mockRejectedValue(new ApiError(404, 'LOT_NOT_FOUND', 'Lote não encontrado.'))
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Lote não encontrado.')
  })
})

describe('LotDetailView without stock (Production 21)', () => {
  it.each(['admin', 'stockist'] as const)('shows SALDO ATUAL in kg to %s', async (role) => {
    // case 23
    await mountView(role)

    expect(wrapper!.get('[data-part="lot-balance"]').text()).toContain('Saldo atual')
  })

  it('gives the cook portions and validity, never the kg', async () => {
    // case 23 (D03, D04)
    vi.mocked(productionService.getLot).mockResolvedValue(LOT_FOR_COOK)
    await mountView('cook')

    expect(wrapper!.find('[data-part="lot-balance"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="lot-portions"]').text()).toBe('3 de 4 porções de 2 L')
    expect(wrapper!.find('[data-part="lot-yield"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="lot-summary"]').text()).toContain('Validade')
  })

  it('shows the newest reading of each label', async () => {
    // case 24
    vi.mocked(productionService.listLotLabelUses).mockResolvedValue([
      labelUse({ lot: { ...labelUse().lot, id: LOT_ID }, actor_name: 'Ana Souza', used_at: '2026-11-03T18:00:00Z' }),
      labelUse({ id: '9e8d7c6b-5a4f-4e3d-8c2b-1a0f9e8d7c02', actor_name: 'Bruno Lima', used_at: '2026-11-03T19:00:00Z' }),
    ])
    await mountView()

    expect(labelRows()[1]!.get('[data-part="last-use"]').text()).toBe('Bruno Lima')
    expect(labelRows()[2]!.get('[data-part="last-use"]').text()).toBe('—')
  })

  it('reads a label through the bridge with the lot and the portion', async () => {
    // case 25
    host = registerLabelReadingHost()
    await mountView()

    menuItem(await rowMenu('Porção 2 de 4'), 'Ler esta etiqueta')!.click()
    await flushPromises()

    expect(host.pending.value?.request).toEqual({ lotId: LOT_ID, portionNumber: 2 })
    host.settle({ status: 'closed', changed: true })
    await flushPromises()
    expect(productionService.getLot).toHaveBeenCalledTimes(2)
  })

  it('has no "Ler esta etiqueta" without a reading host', async () => {
    await mountView()

    expect(menuItem(await rowMenu('Porção 2 de 4'), 'Ler esta etiqueta')).toBeUndefined()
  })

  it('reverses an old reading with the password and the reason; a wrong password stays on its field (Production 23 §10.5)', async () => {
    // case 10
    const old = labelUse({ can_reverse: true, used_at: '2026-11-01T10:00:00Z' })
    vi.mocked(productionService.listLotLabelUses).mockResolvedValue([old])
    const reverse = vi
      .spyOn(productionService, 'reverseReading')
      .mockRejectedValueOnce(new ApiError(401, 'INVALID_PASSWORD', 'Senha incorreta.'))
      .mockResolvedValueOnce({ ...old, reversed: true, can_reverse: false })
    await mountView()

    menuItem(await rowMenu('Porção 2 de 4'), 'Estornar leitura')!.click()
    await flushPromises()
    const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog().textContent).toContain('Estorno da leitura pelo admin')
    expect(dialog().querySelector('[data-part="consequence"]')!.textContent).toBe('A etiqueta volta ao estoque e a baixa é desfeita.')

    const area = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    area.value = 'A porção voltou para a geladeira'
    area.dispatchEvent(new Event('input'))
    const password = dialog().querySelector<HTMLInputElement>('input[name="password"]')!
    password.value = 'errada-123'
    password.dispatchEvent(new Event('input'))
    await flushPromises()
    const confirm = () => [...dialog().querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Estornar leitura')!
    confirm().click()
    await flushPromises()

    expect(reverse).toHaveBeenCalledWith(old.id, { password: 'errada-123', reason: 'A porção voltou para a geladeira' })
    expect(dialog().textContent).toContain('Senha incorreta.')
    expect(dialog().querySelector<HTMLInputElement>('input[name="password"]')!.value).toBe('')

    const again = dialog().querySelector<HTMLInputElement>('input[name="password"]')!
    again.value = 'certa-123'
    again.dispatchEvent(new Event('input'))
    await flushPromises()
    confirm().click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(wrapper!.text()).toContain('Leitura estornada. A etiqueta voltou ao estoque.')
  })

  it('has no "Estornar leitura" for the stockist', async () => {
    vi.mocked(productionService.listLotLabelUses).mockResolvedValue([labelUse({ can_reverse: true })])
    await mountView('stockist')

    expect(menuItem(await rowMenu('Porção 2 de 4'), 'Estornar leitura')).toBeUndefined()
  })

  it('shows a reversed reading with the "Estornada" seal', async () => {
    vi.mocked(productionService.listLotLabelUses).mockResolvedValue([labelUse({ reversed: true, can_reverse: false })])
    await mountView()

    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Estornada')
  })

  it('highlights the portion of the QR link and writes nothing when it opens', async () => {
    // case 27
    host = registerLabelReadingHost()
    const written = [
      vi.spyOn(productionService, 'registerLabelPrints'),
      vi.spyOn(productionService, 'reverseReading'),
      vi.spyOn(productionService, 'discardLot'),
    ]
    await mountView('cook', '?p=3&q=2')

    const card = wrapper!.get('[data-part="qr-portion"]')
    expect(card.text()).toContain('Porção 3 de 4')
    expect(card.text()).toContain('Guardada')
    expect(card.get('[data-part="qr-no-write"]').text()).toBe('Abrir este link não tira nada do estoque.')
    expect(labelRows()[2]!.find('[data-part="highlighted-label"]').exists()).toBe(true)
    for (const spy of written) expect(spy).not.toHaveBeenCalled()
    expect(host.pending.value).toBeNull()

    await card.findAll('button').find((node) => node.text() === 'Ler etiqueta')!.trigger('click')
    expect(host.pending.value?.request).toEqual({ lotId: LOT_ID, portionNumber: 3 })
  })

  it('opens the reading on the scan from the header, with no request (Production 21 Revisão 5)', async () => {
    host = registerLabelReadingHost()
    await mountView()

    const header = wrapper!.get('[data-part="lot-header"]')
    await header.findAll('button').find((node) => node.text() === 'Ler etiqueta')!.trigger('click')
    expect(host.pending.value).not.toBeNull()
    expect(host.pending.value?.request).toBeNull()
  })

  it('offers "Descartar vencido" on an expired lot and no loss by expiry', async () => {
    // case 28
    vi.mocked(productionService.getLot).mockResolvedValue({ ...LOT, status: 'expired' })
    await mountView()
    await wrapper!.get('button[aria-label="Mais ações do lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()

    expect(document.body.textContent).toContain('Descartar vencido')
    expect(document.body.textContent).not.toContain('Registrar perda por validade')
  })
})
