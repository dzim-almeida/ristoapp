import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mockService, openList } from '../test-support/test-list'
import PricesListView from './PricesListView.vue'

let service: ReturnType<typeof mockService>
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
  service = mockService()
})
afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('PricesListView', () => {
  it('shows each price before and now, up or down', async () => {
    // case 10
    const { rows, texts, wrapper } = await openList(PricesListView, '/painel/precos')

    expect(texts('thead th')).toEqual(['Insumo', 'Antes', 'Agora', 'Variação', 'Comprado', 'Diferença paga, ordem decrescente'])
    // What was bought is under the name for a tablet, and in its own column from there on
    expect(rows()[0]).toEqual(['Filé mignon84 kg no período', 'R$ 62,00/kg', 'R$ 67,00/kg', '+8,1%', '84 kg', 'R$ 420,00 a mais'])
    expect(rows().at(-1)).toEqual(['Arroz agulhinha90 kg no período', 'R$ 6,40/kgem 12/09', 'R$ 6,10/kg', '−4,7%', '90 kg', 'R$ 27,00 a menos'])
    expect(wrapper.findAll('.text-danger-text').map((each) => each.text())).toContain('+8,1%')
    expect(wrapper.findAll('.text-success-text').map((each) => each.text())).toEqual(['−4,7%'])
  })

  it('asks only the prices that went down', async () => {
    await openList(PricesListView, '/painel/precos?direcao=baixas')

    expect(service.getPrices).toHaveBeenCalledWith(null, { search: '', sort: '-difference', page: 1, pageSize: 20, direction: 'down' })
  })
})
