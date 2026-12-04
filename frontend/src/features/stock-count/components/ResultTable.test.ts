import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'
import { registerStockAdjustmentHost } from '@/shared/composables/useStockAdjustment'

import { ITEM_LOTS, RESULT_ITEMS } from '../fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-screen'
import { testRouter } from '../test-utils'
import type { ResultItem } from '../types'
import { resultAlerts } from '../utils'
import CauseSelect from './CauseSelect.vue'
import ResultTable from './ResultTable.vue'

const EXECUTION_ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.restoreAllMocks()
})

function mountTable(items: ResultItem[] = RESULT_ITEMS, review = true) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ResultTable, { executionId: EXECUTION_ID, items, review, alertsOf: (item: ResultItem) => (item.id === RESULT_ITEMS[2]!.id ? [{ tone: 'danger' as const, text: 'Recontagem pendente' }] : resultAlerts(item)) })) },
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return wrapper
}
const rows = () => wrapper!.findAll('tbody tr')
const headers = () => wrapper!.findAll('thead th')

describe('ResultTable', () => {
  it('shows the rows of the frame', () => {
    // Stock-Count 11 · case 11
    mountTable()
    expect(headers().map((th) => th.text())).toEqual(['Insumos / Grupo', 'Esperado', 'Físico', 'Diferença', 'Valor est.', 'Causa', 'Alertas', 'Ações'])
    const first = rows()[0]!
    expect(first.get('[data-part="item-name"]').text()).toBe('Cerveja Long Neck 355 ml')
    // The difference and its percent only in their own column (user, 2026-11-26)
    expect(first.find('[data-part="difference-badge"]').exists()).toBe(false)
    expect(first.get('[data-part="item-detail"]').text()).toBe('Bebidas do Salão')
    expect(first.findAll('td')[3]!.text()).toBe('−7 un−14,58%')
    expect(first.get('[data-part="expected"]').text()).toBe('48 un')
    expect(first.get('[data-part="physical"]').text()).toBe('41 un')
    expect(first.get('[data-part="value"]').text()).toBe('−R$ 87,50')
    expect(first.findComponent(CauseSelect).props('cause')).toBe('unidentified')
    expect(rows()[2]!.get('[data-part="item-alerts"]').text()).toBe('Recontagem pendente')
    // No divergence: "igual" and no select
    const equal = rows()[3]!
    expect(equal.text()).toContain('igual')
    expect(equal.findComponent(CauseSelect).exists()).toBe(false)
  })

  it('reads the lots of a semi-prepared item when its row opens', async () => {
    // Stock-Count 11 · case 12
    const lots = vi.spyOn(stockCountService, 'getItemLots').mockResolvedValue(ITEM_LOTS)
    mountTable()
    expect(lots).not.toHaveBeenCalled()

    await rows()[4]!.get('[data-part="toggle-lots"]').trigger('click')
    await flushPromises()
    expect(lots).toHaveBeenCalledWith(EXECUTION_ID, RESULT_ITEMS[4]!.id)
    const band = wrapper!.get('[data-part="item-lots"]')
    expect(band.text()).toContain('Lotes de Molho de Pimenta Artesanal (2)')
    expect(band.text()).toContain('só leitura, sem comparação com o físico')
    expect(band.findAll('[data-part="lot"]').map((lot) => lot.text())).toEqual(['L-0231Validade 02/12/20261,500 kg', 'L-0229Validade 30/11/20260,800 kg'])
  })

  it('writes "sem custo" and "—" for the percent of an item with nothing expected', () => {
    // Stock-Count 11 · case 13
    mountTable()
    const semi = rows()[4]!
    expect(semi.get('[data-part="value"]').text()).toBe('sem custo')
    expect(semi.findAll('td')[3]!.text()).toBe('+2,3 kg—')
  })

  it('leaves "Esperado" and "Valor est." on wide screens only', () => {
    // Stock-Count 11 · case 45 (the detail drawer of the tablet is not built: see the revision)
    mountTable()
    expect(headers()[1]!.classes()).toEqual(expect.arrayContaining(['hidden', 'lg:table-cell']))
    expect(headers()[4]!.classes()).toEqual(expect.arrayContaining(['hidden', 'lg:table-cell']))
  })

  it('never writes a negative value without its sign', () => {
    // Stock-Count 11 · case 46
    mountTable()
    for (const node of wrapper!.findAll('[data-part="signed-value"]')) {
      const text = node.text()
      if (node.classes().includes('text-danger-text')) expect(text.startsWith('−')).toBe(true)
      expect(text).not.toMatch(/^-/)
    }
  })

  it('draws no value column for the stockist, who gets no value', () => {
    mountTable(RESULT_ITEMS.map(({ estimated_value: _value, cost_missing: _cost, ...item }) => item), false)
    expect(headers().map((th) => th.text())).toEqual(['Insumos / Grupo', 'Esperado', 'Físico', 'Diferença', 'Causa', 'Alertas'])
  })
})

describe('ResultTable on phones and tablets (Stock-Count 13)', () => {
  afterEach(() => {
    wrapper?.unmount()
    wrapper = undefined
    document.body.innerHTML = ''
    vi.unstubAllGlobals()
  })
  const cards = () => wrapper!.findAll('[data-part="card"]')

  async function mountWith(props: Record<string, unknown>) {
    const router = testRouter()
    router.addRoute({ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } })
    await router.push('/contagem')
    const events: Record<string, unknown[]> = {}
    const on = (name: string) => (...args: unknown[]) => ((events[name] ??= []).push(args))
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(ResultTable, {
              executionId: EXECUTION_ID,
              items: RESULT_ITEMS,
              alertsOf: (item: ResultItem) => (item.id === RESULT_ITEMS[2]!.id ? [{ tone: 'danger' as const, text: 'Recontagem pendente' }] : resultAlerts(item)),
              onRecount: on('recount'),
              onCause: on('cause'),
              ...props,
            }),
          ),
      },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()
    return events
  }

  it('turns each item of the review into a card with the difference first', async () => {
    // Stock-Count 13 · case 22
    mockScreenWidth(390)
    await mountWith({ review: true })

    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards()).toHaveLength(RESULT_ITEMS.length)
    const first = cards()[0]!
    expect(first.get('[data-part="item-name"]').text()).toBe('Cerveja Long Neck 355 ml')
    expect(first.get('[data-part="item-detail"]').text()).toBe('Bebidas do Salão')
    expect(first.get('[data-part="difference"]').text()).toBe('−7 un')
    expect(first.text()).toContain('−14,58%')
    expect(first.get('[data-part="expected"]').text()).toBe('48 un')
    expect(first.get('[data-part="physical"]').text()).toBe('41 un')
    expect(first.get('[data-part="value"]').text()).toBe('−R$ 87,50')
    expect(first.findComponent(CauseSelect).props('cause')).toBe('unidentified')
    expect(first.find('[data-part="item-menu"]').exists()).toBe(true)
    expect(cards()[2]!.get('[data-part="item-alerts"]').text()).toBe('Recontagem pendente')
  })

  it('gives the stockist cards without value, money nor cause', async () => {
    // Stock-Count 13 · case 23
    mockScreenWidth(390)
    await mountWith({ items: RESULT_ITEMS.map(({ estimated_value: _value, cost_missing: _cost, ...item }) => item), review: false, showCause: false })

    expect(cards()).toHaveLength(RESULT_ITEMS.length)
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Valor est.')
    expect(wrapper!.text()).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('Causa')
    expect(cards()[0]!.get('[data-part="expected"]').text()).toBe('48 un')
  })

  it('puts "Ajustar estoque" as a button with text on the card of a divergent item of a completed count', async () => {
    // Stock-Count 13 · case 24
    mockScreenWidth(390)
    const host = registerStockAdjustmentHost()
    const adjusted: unknown[] = []
    await mountWith({ review: false, adjustCode: 'CT-0031', onAdjust: (item: unknown) => adjusted.push(item) })

    const button = cards()[0]!.get('[data-part="adjust-stock"]')
    expect(button.text()).toBe('Ajustar estoque')
    expect(button.attributes('aria-label')).toBe('Ajustar estoque de Cerveja Long Neck 355 ml')
    // Stock-Count 14 §6.3: a button that asks the view for the panel, not a link
    expect(button.element.tagName).toBe('BUTTON')
    await button.trigger('click')
    expect(adjusted).toEqual([RESULT_ITEMS[0]])
    host.unregister()
  })

  it('opens the detail of an item of the review in a drawer on a tablet', async () => {
    // Stock-Count 13 · case 25
    mockScreenWidth(768)
    const events = await mountWith({ review: true })

    const name = wrapper!.findAll('tbody tr')[0]!.get('[data-part="item-name"]')
    expect(name.element.tagName).toBe('BUTTON')
    // The actions of the item live in the drawer: the table fits 768 px
    expect(headers().map((th) => th.text())).not.toContain('Ações')
    expect(wrapper!.find('[data-part="item-menu"]').exists()).toBe(false)
    await name.trigger('click')
    await flushPromises()
    const drawer = document.querySelector('[role="dialog"]')!
    expect(drawer.textContent).toContain('Cerveja Long Neck 355 ml')
    expect(drawer.querySelector('[data-part="expected"]')!.textContent).toBe('48 un')
    expect(drawer.querySelector('[data-part="physical"]')!.textContent).toBe('41 un')
    expect(drawer.querySelector('[data-part="value"]')!.textContent).toBe('−R$ 87,50')

    const recount = [...drawer.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Pedir recontagem')!
    recount.click()
    await flushPromises()
    expect(events.recount).toEqual([[RESULT_ITEMS[0]]])
    expect(document.querySelector('[data-part="item-drawer"]')).toBeNull()
  })

  it('keeps the name as text on a desktop', async () => {
    // Stock-Count 13 · case 25
    mockScreenWidth(1280)
    await mountWith({ review: true })

    expect(wrapper!.findAll('tbody tr')[0]!.get('[data-part="item-name"]').element.tagName).toBe('SPAN')
  })
})
