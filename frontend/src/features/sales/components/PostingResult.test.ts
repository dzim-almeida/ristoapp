import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import { OVERLAP, postingDetail } from '../fixtures'
import { salesService } from '../service'
import type { LaunchResult } from '../types'
import PostingResult from './PostingResult.vue'

let wrapper: VueWrapper | undefined
let router: Router
let queryClient: QueryClient
const stub = { render: () => null }

function result(changes: Partial<LaunchResult> = {}): LaunchResult {
  const { reversal: _reversal, ...posting } = postingDetail()
  return {
    posting: { ...posting, code: 'VD-2026-012', period_start: '2026-12-21', period_end: '2026-12-30' },
    missingValue: 0,
    overlaps: [],
    hiddenOverlaps: 0,
    costless: [],
    skipped: [],
    ...changes,
  }
}

async function mountResult(data: LaunchResult) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas/novo', component: stub },
      { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub },
      { path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: stub },
    ],
  })
  await router.push('/vendas/novo')
  queryClient = new QueryClient()
  const events: string[] = []
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PostingResult, { result: data, onAgain: () => events.push('again') })) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return events
}

const title = () => wrapper!.get('h2').text()
const text = () => wrapper!.get('[data-part="result-text"]').text().replace(/\s+/g, ' ')
const points = () => wrapper!.findAll('[data-part="points"] > li').map((point) => point.text())
const button = (label: string) => wrapper!.findAll('button').find((node) => node.text() === label)!

const overlap = (n: number) => ({ ...OVERLAP, posting_id: `1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e${n}0`, code: `VD-2026-00${n}`, period_start: '2026-12-21', period_end: '2026-12-22' })

beforeEach(() => {
  window.scrollTo = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('PostingResult', () => {
  it('says what was posted, with the saved figures, and takes the focus', async () => {
    // Sales 38 · case 01
    await mountResult(result())

    expect(title()).toBe('Vendas de 21/12 a 30/12 lançadas')
    expect(text()).toBe('Lançamento VD-2026-012: R$ 18.478,00 de faturamento e R$ 18.432,50 de consumo esperado. O estoque não mudou.')
    expect(document.activeElement).toBe(wrapper!.get('h2').element)
    expect(wrapper!.find('[data-part="pending"]').exists()).toBe(false)
  })

  it('speaks of one day and of a posting without revenue', async () => {
    // Sales 38 · case 01
    const data = result()
    data.posting = {
      ...data.posting,
      period_start: '2026-12-30',
      coverage: { ...data.posting.coverage, revenue: { covered: '0.00', total: '0.00', percent: null } },
    }
    await mountResult(data)

    expect(title()).toBe('Vendas de 30/12 lançadas')
    expect(text()).toBe('Lançamento VD-2026-012, sem faturamento, com R$ 18.432,50 de consumo esperado. O estoque não mudou.')
  })

  it('posts another period or opens the posting', async () => {
    // Sales 38 · case 01
    const events = await mountResult(result())

    await button('Lançar outro período').trigger('click')
    expect(events).toEqual(['again'])
    await button('Ver lançamento').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.postingId).toBe(result().posting.id)
  })

  it('lists what is left to solve, in the plural', async () => {
    // Sales 38 · case 02
    await mountResult(
      result({
        missingValue: 2,
        overlaps: [overlap(1)],
        costless: [{ id: 'a', name: 'Alho' }, { id: 'b', name: 'Sal' }],
        skipped: [
          { line: 2, code: '1', name: 'A', reason: 'INVALID_QUANTITY', value: 'x', ambiguous: false },
          { line: 3, code: '2', name: 'B', reason: 'INVALID_QUANTITY', value: 'x', ambiguous: false },
        ],
      }),
    )

    expect(wrapper!.get('[data-part="pending"]').text()).toContain('As vendas já estão lançadas. Estes pontos deixam o faturamento e o consumo certos.')
    const [value, repeated, cost, lines] = points()
    expect(value).toContain('O faturamento está sem 2 produtos')
    expect(value).toContain('Confirme se eles são vendidos sem valor.')
    expect(repeated).toContain('21/12 e 22/12 também estão no lançamento VD-2026-001')
    expect(repeated).toContain('Se for a mesma venda, cancele um dos dois.')
    expect(cost).toContain('2 insumos estão sem custo')
    expect(cost).toContain('Alho e Sal. O consumo deles entrou como zero.')
    expect(cost).not.toContain('Abrir insumo')
    expect(lines).toContain('2 linhas do relatório não foram lidas')
    expect(lines).toContain('Corrija o arquivo, cancele este lançamento e envie de novo.')
    expect(lines).toContain('Ver linhas')
  })

  it('lists them in the singular, with the item to open', async () => {
    // Sales 38 · case 02
    await mountResult(
      result({
        missingValue: 1,
        overlaps: [{ ...overlap(1), period_start: '2026-12-21', period_end: '2026-12-21' }],
        costless: [{ id: 'a1', name: 'Alho' }],
        skipped: [{ line: 2, code: '1', name: 'A', reason: 'INVALID_QUANTITY', value: 'x', ambiguous: false }],
      }),
    )

    const [value, repeated, cost, lines] = points()
    expect(value).toContain('O faturamento está sem 1 produto')
    expect(value).toContain('Confirme se ele é vendido sem valor.')
    expect(repeated).toContain('21/12 também está no lançamento VD-2026-001')
    expect(cost).toContain('1 insumo está sem custo')
    expect(cost).toContain('Alho. O consumo dele entrou como zero.')
    const link = wrapper!.findAll('a').find((node) => node.text().startsWith('Abrir insumo'))!
    expect([link.attributes('href'), link.attributes('target')]).toEqual(['/estoque/insumos/a1', '_blank'])
    expect(lines).toContain('1 linha do relatório não foi lida')
  })

  it('shows three repeated pairs and says how many are left', async () => {
    // Sales 38 · case 02
    await mountResult(result({ overlaps: [1, 2, 3, 4, 5].map(overlap), hiddenOverlaps: 2 }))

    expect(points()).toHaveLength(4)
    expect(points()[3]).toBe('e mais 4. Veja no lançamento.')
  })

  it('confirms the revenue and a pair here, moving the focus on', async () => {
    // Sales 38 · case 03
    const value = vi.spyOn(salesService, 'confirmValue').mockResolvedValue(postingDetail())
    const pair = vi.spyOn(salesService, 'confirmOverlap').mockResolvedValue(postingDetail())
    const data = result({ missingValue: 2, overlaps: [overlap(1)] })
    await mountResult(data)
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    await button('O faturamento está certo').trigger('click')
    await flushPromises()
    expect(value).toHaveBeenCalledWith(data.posting.id)
    expect(points()).toHaveLength(1)
    expect(wrapper!.get('[data-part="solved"]').text()).toBe('Faturamento confirmado.')
    expect(document.activeElement).toBe(wrapper!.get('[data-part="points"] > li').element)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    await button('São vendas diferentes').trigger('click')
    await flushPromises()
    expect(pair).toHaveBeenCalledWith(data.posting.id, [overlap(1).posting_id])
    expect(wrapper!.find('[data-part="pending"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="solved"]').text()).toBe('Confirmado: são vendas diferentes.')
    expect(document.activeElement).toBe(wrapper!.get('h2').element)
  })

  it.each([
    [new ApiError(503, 'SERVICE_UNAVAILABLE', 'x'), 'Não foi possível confirmar. Tente de novo.'],
    [new ApiError(409, 'POSTING_ALREADY_REVERSED', 'x'), 'O lançamento mudou. Os dados foram atualizados.'],
  ])('keeps the point with the message when confirming fails (%s)', async (failure, message) => {
    // Sales 38 · case 04
    vi.spyOn(salesService, 'confirmValue').mockRejectedValue(failure)
    await mountResult(result({ missingValue: 2 }))

    await button('O faturamento está certo').trigger('click')
    await flushPromises()

    expect(points()).toHaveLength(1)
    expect(points()[0]).toContain(message)
    expect(wrapper!.find('[data-part="solved"]').exists()).toBe(false)
  })
})
