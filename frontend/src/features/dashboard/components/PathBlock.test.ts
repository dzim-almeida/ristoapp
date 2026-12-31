import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import type { Cmv } from '../types'
import PathBlock from './PathBlock.vue'

const show = ({ path, sales }: Pick<Cmv, 'path' | 'sales'>) => mount(PathBlock, { props: { path: path!, sales } })

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('PathBlock', () => {
  it('shows the total, the flow for the eyes only and the list', () => {
    // case 06
    const wrapper = show(NOVEMBER_CMV)

    expect(wrapper.get('h3').text()).toBe('CMV do período por caminho')
    expect(wrapper.get('header').text()).toContain('R$ 43.100')
    expect(wrapper.get('[data-part="flow"]').attributes('aria-hidden')).toBe('true')
    expect(wrapper.findAll('[data-part="band"]')).toHaveLength(4)
    expect(wrapper.find('[data-part="share-bar"]').exists()).toBe(false)
    expect(wrapper.findAll('li').map((line) => line.text())).toEqual([
      'VendasInsumos que vão direto ao prato e itens de revenda, pelas fichasR$ 29.600',
      'ProduçãoPreparos da cozinha que saíram do estoqueR$ 9.300',
      'Perdas registradasCom ou sem causa informadaR$ 1.500',
      'Não explicadoO resto: porção maior, ficha desatualizada ou saída não registradaR$ 2.700',
    ])
  })

  it('becomes a bar with squares on a phone', () => {
    mockScreenWidth(390)
    const wrapper = show(NOVEMBER_CMV_WITHOUT_SALES)

    expect(wrapper.find('[data-part="flow"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="share-bar"]').findAll('[data-part="share"]')).toHaveLength(3)
    expect(wrapper.findAll('li [data-part="square"]')).toHaveLength(4)
    expect(wrapper.get('li [data-part="square"]').classes()).toContain('bg-border')
  })

  it('has no band for the sales that were not posted', () => {
    // case 07
    const wrapper = show({ ...NOVEMBER_CMV_WITHOUT_SALES, sales: { ...NOVEMBER_CMV_WITHOUT_SALES.sales!, status: 'never_posted' } })
    const lines = wrapper.findAll('li')

    expect(lines[0]!.text()).toContain('Não lançadas')
    expect(lines[0]!.text()).not.toContain('R$')
    expect(lines.at(-1)!.text()).toContain('Saída sem registro')
    expect(wrapper.findAll('[data-part="band"]')).toHaveLength(3)
    expect(wrapper.findAll('pattern')).toHaveLength(1)
  })
})
