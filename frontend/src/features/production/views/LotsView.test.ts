import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { LOTS, LOTS_SUMMARY, page, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import LotsView from './LotsView.vue'

const CATEGORY = '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'

let wrapper: VueWrapper | undefined
let router: Router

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
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('LotsView', () => {
  it('marks the current tab and links the three sections', async () => {
    // case 1
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const tabs = wrapper!.get('nav[aria-label="Seções de Produções"]')
    const current = tabs.get('[aria-current="page"]')
    expect(current.text()).toBe('Lotes e Validade')
    expect(tabs.findAll('a').map((link) => link.attributes('href'))).toEqual(['/producao', '/producao/lotes'])
    // Separação comes with Production 09 (D1)
    expect(tabs.get('[aria-disabled="true"]').text()).toBe('Separação')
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

  it('reads and writes the filters in the URL and shows "Exibindo N lotes"', async () => {
    // case 3
    const list = vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView(`/producao/lotes?situacao=vencido&categoria=${CATEGORY}&busca=molho`)

    expect(list).toHaveBeenLastCalledWith({ search: 'molho', status: 'expired', categoryId: CATEGORY, page: 1 })
    expect(wrapper!.get('[data-part="count"]').text()).toBe('Exibindo 3 lotes')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 3 de 3 lotes')

    const status = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por situação')!
    status.vm.$emit('update:modelValue', 'expiring')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ situacao: 'vence-em-breve', categoria: CATEGORY, busca: 'molho' })
  })

  it('shows the alert of the expired lots and filters them; and the alert of balance without lot', async () => {
    // case 4
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue({ ...LOTS_SUMMARY, unlotted_items_count: 1 })
    await mountView()

    const alert = wrapper!.get('[data-part="expired-alert"]')
    expect(alert.text()).toContain('2 lotes vencidos ainda têm saldo')
    await alert.get('button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ situacao: 'vencido' })
    expect(wrapper!.get('[data-part="unlotted-alert"]').text()).toContain('1 insumo semi-preparado tem saldo sem lote')
  })

  it('hides the alerts when there is nothing to tell', async () => {
    // case 4
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue({ ...LOTS_SUMMARY, expired_with_balance_count: 0 })
    await mountView()

    expect(wrapper!.find('[data-part="expired-alert"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="unlotted-alert"]').exists()).toBe(false)
  })

  it('shows the three summary cards', async () => {
    // case 5
    vi.spyOn(productionService, 'listLots').mockResolvedValue(page(LOTS))
    await mountView()

    const cards = wrapper!.findAll('[data-part="lots-summary"] > li')
    expect(cards.map((card) => card.text())).toEqual(['Lotes válidos7', 'Vencem em 24 h2', 'Vencidos com saldo2'])
  })
})
