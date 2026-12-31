import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { NOVEMBER_PURCHASES } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Suppliers } from '../utils'
import SuppliersBlock from './SuppliersBlock.vue'

const SUPPLIERS = NOVEMBER_PURCHASES.suppliers!

function show(suppliers: Suppliers = SUPPLIERS, routes: string[] = Object.values(ROUTES)) {
  return mount(SuppliersBlock, { props: { suppliers, period: { period: 'last_cycle' } }, global: { plugins: [testRouter(routes)] } })
}

describe('SuppliersBlock', () => {
  it('shows the ring, and the legend in the same order, with links only to the suppliers', () => {
    // case 08
    const wrapper = show()

    expect(wrapper.findAll('li').map((row) => row.text())).toEqual([
      'Boi BomR$ 17.20039,6%', 'Distribuidora NorteR$ 7.60017,5%', 'Hortifrúti SerraR$ 6.80015,7%', 'Laticínios ValeR$ 5.10011,8%',
      'Casa dos GrãosR$ 2.6006,0%', 'Outros 3R$ 2.2005,1%', 'Sem fornecedorR$ 1.9004,4%',
    ]) // prettier-ignore
    expect(wrapper.findAll('[data-part="slice"]').map((slice) => slice.classes()[0])).toEqual([
      'fill-chart-sky', 'fill-chart-forest', 'fill-chart-amber', 'fill-chart-indigo', 'fill-chart-mint', 'fill-chart-slate', 'fill-chart-silver',
    ]) // prettier-ignore
    expect(wrapper.findAll('li a')).toHaveLength(5)
    const links = wrapper.findAllComponents(RouterLink)
    expect(links[0]!.props('to')).toEqual({ name: 'compras-fornecedor', params: { supplierId: SUPPLIERS.rows[0]!.supplier!.id } })
    expect(links.at(-1)!.props('to')).toEqual({ name: 'painel-fornecedores', query: { periodo: 'ultimo-ciclo' } })
  })

  it('names one more supplier in the singular, and leaves out what does not exist', () => {
    const wrapper = show({ ...SUPPLIERS, others: { ...SUPPLIERS.others!, suppliers: 1 }, without_supplier: null })

    expect(wrapper.findAll('li').at(-1)!.text()).toContain('Outro fornecedor')
  })

  it('says how much was paid over the lowest price, only when it was', () => {
    // case 09
    const box = (value: string | null) => show({ ...SUPPLIERS, overpaid_value: value }).find('[data-part="overpaid"]')

    expect(box('120.00').text()).toMatch(/^Pago acima do menor preço: R\$ 120Laticínios Vale cobrou/)
    expect(box('0.00').exists()).toBe(false)
    expect(box(null).exists()).toBe(false)
  })

  it('says when nothing was bought, without the ring and the footer', () => {
    // case 10
    const wrapper = show({ ...SUPPLIERS, total: '0.00', rows: [], others: null, without_supplier: null, overpaid_value: null })

    expect(wrapper.text()).toContain('Nenhuma compra recebida no período.')
    expect(wrapper.find('svg').exists()).toBe(false)
    expect(wrapper.find('footer').exists()).toBe(false)
  })
})
