import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { ITEM_LOTS, RESULT_ITEMS } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import type { ResultItem } from '../types'
import { resultAlerts } from '../utils'
import ResultTable from './ResultTable.vue'

const EXECUTION_ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.restoreAllMocks()
})

function mountTable(items: ResultItem[] = RESULT_ITEMS, review = true, canExclude = true) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ResultTable, { executionId: EXECUTION_ID, items, review, canExclude, alertsOf: (item: ResultItem) => (item.id === RESULT_ITEMS[2]!.id ? [{ tone: 'danger' as const, text: 'Recontagem pendente' }] : resultAlerts(item)) })) },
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
    // Stock-Count 32 D7 and D8: no cause column; "Estoque atual" in place of "Esperado"
    expect(headers().map((th) => th.text())).toEqual(['Insumos / Grupo', 'Estoque atual', 'Físico', 'Diferença', 'Valor est.', 'Alertas', 'Ações'])
    const first = rows()[0]!
    expect(first.get('[data-part="item-name"]').text()).toBe('Cerveja Long Neck 355 ml')
    // The difference and its percent only in their own column (user, 2026-11-26)
    expect(first.find('[data-part="difference-badge"]').exists()).toBe(false)
    expect(first.get('[data-part="item-detail"]').text()).toBe('Bebidas do Salão')
    expect(first.findAll('td')[3]!.text()).toBe('−7 un')
    expect(first.get('[data-part="expected"]').text()).toBe('48 un')
    expect(first.get('[data-part="physical"]').text()).toBe('41 un')
    expect(first.get('[data-part="value"]').text()).toBe('−R$ 87,50')
    expect(first.find('[data-part="cause"]').exists()).toBe(false)
    expect(rows()[2]!.get('[data-part="item-alerts"]').text()).toBe('Recontagem pendente')
    // No divergence: "igual" and no select
    const equal = rows()[3]!
    expect(equal.text()).toContain('igual')
    expect(equal.find('[data-part="cause"]').exists()).toBe(false)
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

  it('writes "sem custo" for an item with nothing expected, and no percent in the difference (pending item 14)', () => {
    // Stock-Count 11 · case 13
    mountTable()
    const semi = rows()[4]!
    expect(semi.get('[data-part="value"]').text()).toBe('sem custo')
    expect(semi.findAll('td')[3]!.text()).toBe('+2,3 kg')
  })

  it('leaves "Estoque atual" and "Valor est." on wide screens only', () => {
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
    expect(headers().map((th) => th.text())).toEqual(['Insumos / Grupo', 'Estoque atual', 'Físico', 'Diferença', 'Alertas'])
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
    expect(first.text()).not.toContain('%')
    expect(first.get('[data-part="expected"]').text()).toBe('48 un')
    expect(first.get('[data-part="physical"]').text()).toBe('41 un')
    expect(first.get('[data-part="value"]').text()).toBe('−R$ 87,50')
    expect(first.find('[data-part="cause"]').exists()).toBe(false)
    expect(first.find('[data-part="item-menu"]').exists()).toBe(true)
    expect(cards()[2]!.get('[data-part="item-alerts"]').text()).toBe('Recontagem pendente')
  })

  it('gives the stockist cards without value, money nor cause', async () => {
    // Stock-Count 13 · case 23
    mockScreenWidth(390)
    await mountWith({ items: RESULT_ITEMS.map(({ estimated_value: _value, cost_missing: _cost, ...item }) => item), review: false })

    expect(cards()).toHaveLength(RESULT_ITEMS.length)
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Valor est.')
    expect(wrapper!.text()).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('Causa')
    expect(cards()[0]!.get('[data-part="expected"]').text()).toBe('48 un')
  })

  it('has no "Ajustar estoque" and no cause: the result keeps the seals of the row and the menu of the item', async () => {
    // Stock-Count 20 · case 4; Stock-Count 32 D7
    const items = [{ ...RESULT_ITEMS[0]!, cause: 'breakage' as const }, { ...RESULT_ITEMS[1]!, surplus_status: 'accepted' as const }]
    await mountWith({ items, review: false, itemMenu: true })
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="cause"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Quebra')
    expect(rows()[1]!.get('[data-part="item-alerts"]').text()).toContain('Sobra aceita')
    expect(wrapper!.findAll('[data-part="item-menu"]')).toHaveLength(2)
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

    const recount = [...drawer.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Marcar para recontagem')!
    recount.click()
    await flushPromises()
    expect(events.recount).toEqual([[RESULT_ITEMS[0]]])
    expect(document.querySelector('[data-part="item-drawer"]')).toBeNull()
  })

  it('tightens the cell padding from 640 to 767 px, where the five columns were 6 to 16 px wider than the screen', async () => {
    // Responsive review 2026-12-14: a phone held sideways got a sideways scroll for a few pixels
    mockScreenWidth(667)
    mountTable()
    await flushPromises()

    const cells = [...wrapper!.findAll('thead th'), ...wrapper!.findAll('tbody tr')[0]!.findAll('td')]
    expect(cells.length).toBeGreaterThan(0)
    expect(cells.every((cell) => cell.classes().includes('px-2!'))).toBe(true)
  })

  it('keeps the usual padding from 768 px', async () => {
    // Responsive review 2026-12-14
    mockScreenWidth(768)
    mountTable()
    await flushPromises()

    expect(wrapper!.findAll('thead th').some((cell) => cell.classes().includes('px-2!'))).toBe(false)
  })

  it('keeps the name as text on a desktop', async () => {
    // Stock-Count 13 · case 25
    mockScreenWidth(1280)
    await mountWith({ review: true })

    expect(wrapper!.findAll('tbody tr')[0]!.get('[data-part="item-name"]').element.tagName).toBe('SPAN')
  })

  it('disables "Excluir item" when it is the last item of the count (pending item 13)', async () => {
    mountTable(RESULT_ITEMS, true, false)
    await rows()[0]!.get('[data-part="item-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const exclude = document.querySelector<HTMLElement>('[data-part="exclude-item"]')!
    expect(exclude.textContent).toContain('último da contagem')
    expect(exclude.getAttribute('aria-disabled') === 'true' || exclude.hasAttribute('data-disabled')).toBe(true)
    wrapper!.unmount()
    document.body.innerHTML = ''
  })
})
