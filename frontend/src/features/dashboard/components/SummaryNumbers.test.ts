import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { NOVEMBER_CMV } from '../test-support/fixtures'
import type { Cmv } from '../types'
import SummaryNumbers from './SummaryNumbers.vue'

const show = (summary?: Partial<Cmv['summary']>) =>
  mount(SummaryNumbers, { props: { summary: summary && { ...NOVEMBER_CMV.summary, ...summary } } })
    .findAll('li')
    .map((card) => [card.get('dt').text(), card.get('dd').text()])

describe('SummaryNumbers', () => {
  it('shows the four numbers, and drops the ones that do not exist', () => {
    // case 10
    expect(show({})).toEqual([
      ['CMV do período', 'R$ 43.100'],
      ['Estoque contado', 'R$ 20.500'],
      ['Compras recebidas', 'R$ 43.400'],
      ['Perdas registradas', 'R$ 1.500'],
    ])
    expect(show({ cmv: null }).map(([label]) => label)).toEqual(['Estoque contado', 'Compras recebidas', 'Perdas registradas'])
    expect(show({ cmv: null, stock_value: null }).map(([label]) => label)).toEqual(['Compras recebidas', 'Perdas registradas'])
  })

  it('keeps the four labels while loading', () => {
    expect(show()).toEqual([['CMV do período', ''], ['Estoque contado', ''], ['Compras recebidas', ''], ['Perdas registradas', '']])
  })
})
