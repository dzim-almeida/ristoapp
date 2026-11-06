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

import { LOT, LOT_ID, LOT_INPUTS, LOT_LABELS, LOT_MOVEMENTS, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import LotDetailView from './LotDetailView.vue'

let wrapper: VueWrapper | undefined
let router: Router
let print: ReturnType<typeof vi.fn>

async function mountView(role: Role = 'admin', query = '') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role },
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
  vi.spyOn(productionService, 'listLotInputs').mockResolvedValue(LOT_INPUTS)
  vi.spyOn(productionService, 'listLotMovements').mockResolvedValue(LOT_MOVEMENTS)
  print = vi.fn()
  vi.stubGlobal('print', print)
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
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
    expect(summary).toContain('de 9,5 L produzidos')
    expect(summary).toContain('Guardado 3,5 L · Separado 2 L')
    expect(summary).toContain('Refrigerado')
    expect(summary).toContain('até 4 °C · prazo de 3 dias')
    expect(summary).toContain('4 × 2 L')
    expect(summary).toContain('+ restante de 1,5 L · 5 etiquetas')
    expect(wrapper!.get('[data-part="lot-qr"]').attributes('data-value')).toBe(`${window.location.origin}/l/${LOT_ID}`)
    expect(button('Copiar código')).toBeDefined()
  })

  it('lists the inputs with the source lot of the semi-prepared item and "Sem lote" of the raw one', async () => {
    // case 7
    await mountView()

    const rows = wrapper!.get('[aria-labelledby="lot-inputs-title"]').findAll('tbody tr')
    expect(rows[0]!.text()).toContain('Tomate Pelado')
    expect(rows[0]!.text()).toContain('Sem lote')
    expect(rows[1]!.text()).toContain('Semi-preparado')
    expect(rows[1]!.text()).toContain('OP-2026-082')
    expect(rows[1]!.text()).toContain('Sem lote · 0,5 L')
  })

  it('lists the labels with their status, last print and count', async () => {
    // case 8
    await mountView()

    const rows = labelRows()
    expect(rows).toHaveLength(5)
    expect(rows[0]!.text()).toContain('Usada')
    expect(rows[2]!.text()).toContain('Junior Ferreira · 2 impressões')
    expect(rows[3]!.text()).toContain('Separada')
    expect(rows[4]!.text()).toContain('Nunca impressa')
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

    const printUsed = labelRows()[0]!.get('button')
    expect(printUsed.attributes('aria-label')).toBe('Porção 1 de 4: Esta porção não está mais no estoque.')
    expect(printUsed.attributes('aria-disabled') ?? printUsed.attributes('disabled')).toBeDefined()
  })

  it('shows LOT_EXPIRED and prints nothing', async () => {
    // case 11
    const message = 'Este lote venceu. Descarte-o em vez de imprimir.'
    vi.spyOn(productionService, 'registerLabelPrints').mockRejectedValue(new ApiError(409, 'LOT_EXPIRED', message))
    await mountView()

    await labelRows()[1]!.get('button').trigger('click')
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

  it('discards an expired lot; a valid one has no discard', async () => {
    // case 13
    await mountView()
    await wrapper!.get('button[aria-label="Mais ações do lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(document.body.textContent).not.toContain('Descartar lote')
    wrapper!.unmount()

    vi.mocked(productionService.getLot).mockResolvedValue({ ...LOT, status: 'expired', balance: '3.000' })
    const discard = vi.spyOn(productionService, 'discardLot').mockResolvedValue({ ...LOT, status: 'depleted', balance: '0.000' })
    await mountView()
    await wrapper!.get('button[aria-label="Mais ações do lote"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Descartar lote'))!.click()
    await flushPromises()

    const dialog = document.querySelector('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Lançar perda de 3 L com o motivo "Validade vencida"?')
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Descartar lote')!.click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(LOT_ID)
    expect(wrapper!.text()).toContain('Lote OP-2026-084 descartado.')
  })

  it.each([
    ['admin', true],
    ['stockist', true],
    ['cook', false],
  ] as const)('shows "Registrar Saída" and "Ver em Movimentações" to %s: %s', async (role, shown) => {
    // case 14
    await mountView(role)

    expect(button('Registrar Saída') !== undefined).toBe(shown)
    expect(wrapper!.find('[data-part="movements-link"]').exists()).toBe(shown)
    if (!shown) return
    await button('Registrar Saída')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('movimentacoes')
    expect(router.currentRoute.value.query).toEqual({ novo: 'saida', insumo: LOT.item.id, lote: LOT_ID })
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
