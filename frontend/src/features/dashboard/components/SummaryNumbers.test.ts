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

  it('puts four numbers two by two until they fit in a row, and a long amount until the computer', () => {
    const classes = (summary: Partial<Cmv['summary']>) =>
      mount(SummaryNumbers, { props: { summary: { ...NOVEMBER_CMV.summary, ...summary } } }).get('ul').classes()

    expect(classes({})).toEqual(expect.arrayContaining(['grid-cols-2', 'md:grid-flow-col']))
    expect(classes({})).not.toContain('sm:grid-flow-col')
    expect(classes({ purchases_value: '2223725.00' })).toContain('lg:grid-flow-col')
    expect(classes({ purchases_value: '2223725.00' })).not.toContain('md:grid-flow-col')
    // Three fit in a row earlier
    expect(classes({ cmv: null })).toContain('sm:grid-flow-col')
  })

  it('says how much of the revenue the CMV was, only when it is known', () => {
    const captions = (cmvPercent: string | null) =>
      mount(SummaryNumbers, { props: { summary: NOVEMBER_CMV.summary, cmvPercent } }).findAll('[data-part="caption"]').map((each) => each.text())

    expect(captions('32.0')).toEqual(['32,0% do faturamento'])
    expect(captions(null)).toEqual([])
  })

  it('keeps the four labels while loading', () => {
    expect(show()).toEqual([['CMV do período', ''], ['Estoque contado', ''], ['Compras recebidas', ''], ['Perdas registradas', '']])
  })
})
