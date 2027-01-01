import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ALL_SUPPLIERS } from '../test-support/fixtures'
import { mockService, openList } from '../test-support/test-list'
import SuppliersListView from './SuppliersListView.vue'

let service: ReturnType<typeof mockService>
beforeEach(() => {
  service = mockService()
})
afterEach(() => {
  vi.restoreAllMocks()
})

const DAIRY = ALL_SUPPLIERS.data[3]!

describe('SuppliersListView', () => {
  it('says how much was paid over the lowest price, or why it cannot', async () => {
    // case 11
    const { rows, texts } = await openList(SuppliersListView, '/painel/fornecedores')

    expect(texts('thead th')).toEqual(['Fornecedor', 'Comprado, ordem decrescente', '% das compras', 'Pago acima do menor preço'])
    expect(rows()[0]).toEqual(['Boi Bom', 'R$ 17.200', '39,6%', 'Sem comparação'])
    expect(rows()[1]!.at(-1)).toBe('R$ 0')
    expect(rows()[3]!.at(-1)).toBe('R$ 120')
    expect(rows().at(-1)).toEqual(['Sem fornecedor', 'R$ 1.900', '4,4%', '—'])
  })

  it('opens the items of who charged more', async () => {
    const { wrapper, texts } = await openList(SuppliersListView, '/painel/fornecedores')
    const toggle = wrapper.get('button[aria-label="Ver insumos de Laticínios Vale, pago acima do menor preço: R$ 120"]')
    expect(toggle.attributes('aria-expanded')).toBe('false')

    await toggle.trigger('click')

    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(texts('[data-part="expanded"] li')).toEqual(['Muçarela: R$ 39,00/kg, contra R$ 36,00/kg de Distribuidora NorteR$ 120,00 a mais'])
  })

  it('counts the items that do not fit', async () => {
    const data = [{ ...DAIRY, overpaid_items_total: 10 }]
    service.getSuppliers.mockResolvedValue({ ...ALL_SUPPLIERS, data })
    const { wrapper, texts } = await openList(SuppliersListView, '/painel/fornecedores')

    await wrapper.get('tbody button').trigger('click')

    expect(texts('[data-part="expanded"]')[0]).toContain('e mais 9 insumos')
  })
})
