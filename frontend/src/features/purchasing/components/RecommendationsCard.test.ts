import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { RECOMMENDATION_COLUMNS } from '../constants'
import { recommendation, recommendations, SUPPLIER_REF } from '../purchase.fixtures'
import { purchaseService } from '../service'
import RecommendationsCard from './RecommendationsCard.vue'

let wrapper: VueWrapper | undefined
let card: VueWrapper

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountCard(props: Record<string, unknown> = {}) {
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RecommendationsCard, { lineItemIds: [], ...props })) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  card = wrapper.findComponent(RecommendationsCard)
  await flushPromises()
}

const rows = () => document.querySelectorAll('li[data-key]')
const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label)

describe('RecommendationsCard (Purchasing 07 §9.1)', () => {
  it('shows the first 4 and "Ver todas as 6"; the click shows 6 and "Mostrar menos"', async () => {
    // case 9
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(6))
    await mountCard()
    expect(rows()).toHaveLength(4)
    expect(button('Ver todas as 6')).toBeTruthy()

    button('Ver todas as 6')!.click()
    await flushPromises()
    expect(rows()).toHaveLength(6)

    button('Mostrar menos')!.click()
    await flushPromises()
    expect(rows()).toHaveLength(4)
  })

  it('shows stock, daily use and the right badge on a row', async () => {
    // case 10
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(
      recommendations(2, {
        items: [recommendation(1), recommendation(2, { reasons: ['below_min'], coverage_days: '9.0', min_stock: '5.000' })],
      }),
    )
    await mountCard()

    const [first, second] = [...rows()]
    expect(first!.querySelector('[data-part="stock"]')!.textContent).toContain('12,50 kg')
    expect(first!.querySelector('[data-part="daily"]')!.textContent).toContain('3,70 kg/dia')
    expect(first!.querySelector('[data-part="badge"]')!.textContent).toContain('Acaba em ~3 dias')
    expect(second!.querySelector('[data-part="badge"]')!.textContent).toContain('Abaixo do mínimo')
    expect(second!.querySelector('[data-part="badge"]')!.textContent).toContain('mínimo 5,00 kg')
  })

  it('writes the unit "un" whole and the others with two decimals', async () => {
    const unit = { ...recommendation(1).item, unit: 'un', base_unit: 'un' } as const
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(
      recommendations(1, { items: [recommendation(1, { item: unit, projected_balance: '5.658', daily_consumption: '11.432' })] }),
    )
    await mountCard()

    const row = rows()[0]!
    expect(row.querySelector('[data-part="stock"]')!.textContent).toContain('6 un')
    expect(row.querySelector('[data-part="daily"]')!.textContent).toContain('11 un/dia')
  })

  it('names the columns once, over rows that share the same fixed columns', async () => {
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(2))
    await mountCard()

    const header = document.querySelector('[data-part="columns"]')!
    expect([...header.querySelectorAll('span')].map((each) => each.textContent)).toEqual(['Insumo', 'Estoque', 'Uso médio', 'Previsão', ''])
    const grids = [header, ...[...rows()].map((row) => row.firstElementChild!)]
    for (const grid of grids) expect(grid.className).toContain(RECOMMENDATION_COLUMNS)
  })

  it('keeps the name under each value on a phone, without the header', async () => {
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(1))
    await mountCard({ phone: true })

    expect(document.querySelector('[data-part="columns"]')).toBeNull()
    expect(rows()[0]!.querySelector('[data-part="stock"] p:last-child')!.className).not.toContain('sr-only')
  })

  it('uses the brand color in a soft tone, not the amber', async () => {
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(1))
    await mountCard()

    const section = document.querySelector('section')!
    expect(section.className).toContain('bg-primary-soft/40')
    expect(section.className).not.toContain('amber')
  })

  it('emits the line with the suggested supplier when "Incluir" is clicked', async () => {
    // case 11
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(1))
    await mountCard()

    document.querySelector<HTMLButtonElement>('button[aria-label="Incluir Insumo 1 na compra"]')!.click()
    await flushPromises()

    expect(card.emitted('include')?.[0]?.[0]).toMatchObject({ quantity: '', supplierId: SUPPLIER_REF.id, packages: null })
  })

  it('hides the items already in the purchase and discounts the number', async () => {
    // case 12
    const all = recommendations(3)
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(all)
    await mountCard({ lineItemIds: [all.items[0]!.item.id] })

    expect(rows()).toHaveLength(2)
    expect(document.querySelector('h2')!.parentElement!.textContent).toContain('2')
    expect(document.body.textContent).not.toContain('Insumo 1')
  })

  it('shows the sentence of the two counts, with no list, when there is no consumption base', async () => {
    // case 13
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(0, { consumption_base: 'none' }))
    await mountCard()

    expect(document.body.textContent).toContain('As sugestões aparecem depois de duas contagens validadas do estoque.')
    expect(rows()).toHaveLength(0)
  })

  it('shows "nenhum insumo" and "todas incluídas"', async () => {
    // case 14
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(0))
    await mountCard()
    expect(document.body.textContent).toContain('Nenhum insumo precisa de compra agora.')
    wrapper!.unmount()

    const all = recommendations(2)
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(all)
    await mountCard({ lineItemIds: all.items.map((each) => each.item.id) })
    expect(document.body.textContent).toContain('Todas as sugestões já estão na compra.')
  })

  it('shows the error with "Tentar novamente", which reads again', async () => {
    // case 15
    const read = vi.spyOn(purchaseService, 'getRecommendations').mockRejectedValueOnce(new ApiError(500, 'INTERNAL_ERROR', 'Algo deu errado.'))
    read.mockResolvedValue(recommendations(1))
    await mountCard()
    expect(document.body.textContent).toContain('Algo deu errado.')

    button('Tentar novamente')!.click()
    await flushPromises()

    expect(read).toHaveBeenCalledTimes(2)
    expect(rows()).toHaveLength(1)
  })

  it('disables "Incluir" with the hint when the purchase has 100 lines', async () => {
    // case 16
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(1))
    await mountCard({ lineItemIds: Array.from({ length: 100 }, (_, index) => `x${index}`) })

    expect(document.querySelector<HTMLButtonElement>('button[aria-label="Incluir Insumo 1 na compra"]')!.disabled).toBe(true)
    expect(document.body.textContent).toContain('Limite de 100 insumos por compra.')
  })
})
