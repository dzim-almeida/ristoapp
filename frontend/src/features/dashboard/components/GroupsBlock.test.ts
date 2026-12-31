import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { MEAT_ITEMS, NOVEMBER_CMV } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Cmv, PeriodChoice } from '../types'
import GroupsBlock from './GroupsBlock.vue'

type Groups = NonNullable<Cmv['groups']>
const GROUPS = NOVEMBER_CMV.groups!
const NOVEMBER: PeriodChoice = { period: 'month', month: '2026-11' }

function show(groups: Groups = GROUPS, routes: string[] = Object.values(ROUTES)) {
  return mount(GroupsBlock, {
    props: { groups, period: NOVEMBER },
    global: { plugins: [testRouter(routes), [VueQueryPlugin, { queryClient: new QueryClient() }]] },
  })
}
const lines = (wrapper: ReturnType<typeof show>) => wrapper.findAll('[data-part="line"]').map((line) => line.text().replaceAll('\u00a0', ' '))
const withRow = (index: number, changes: Partial<Groups['rows'][number]>): Groups => ({
  ...GROUPS,
  rows: GROUPS.rows.map((row, at) => (at === index ? { ...row, ...changes } : row)),
})

beforeEach(() => {
  vi.spyOn(dashboardService, 'getItems').mockResolvedValue(MEAT_ITEMS)
})

describe('GroupsBlock', () => {
  it('shows each group with its account, the total and what is out of the CMV', () => {
    const wrapper = show()

    expect(wrapper.get('h3').text()).toBe('Grupos e insumos')
    expect(wrapper.findAll('[role="columnheader"]').map((cell) => cell.text())).toEqual(['Grupo', 'Saída e estoque final', 'CMV', '% do CMV'])
    const shown = lines(wrapper)
    expect(shown[0]).toBe('CarnesEstoque inicial R$ 7.700 + compras R$ 19.400 · estoque final R$ 7.400R$ 19.70045,7%')
    expect(shown[5]).toBe(
      'PreparosEstoque inicial R$ 1.300 + produzido R$ 9.100 − saiu R$ 9.300 · estoque final R$ 1.100No CMV entra só a variação do estoque.R$ 2000,5%',
    )
    expect(shown.slice(6)).toEqual([
      'TotalEstoque inicial R$ 20.200 + compras R$ 43.400 − estoque final R$ 20.500R$ 43.100100%',
      'LimpezaFora do CMV. Só as compras: R$ 2.300——',
    ])
  })

  it('sums the smaller groups before the preparations', () => {
    // case 04
    const small = { ...GROUPS.rows[4]!, group: { ...GROUPS.rows[4]!.group, id: '00000000-0000-4000-8000-000000000090', name: 'Congelados' }, in_block: false }
    const rows = [...GROUPS.rows.slice(0, 5), small, GROUPS.rows[5]!]
    const wrapper = show({ ...GROUPS, rows, others: { groups: 5, cmv: '28600.00', cmv_percent: '13.2' } })

    expect(lines(wrapper).slice(4, 7)).toEqual([
      expect.stringMatching(/^Secos/),
      'Outros 5 gruposDe menor CMVR$ 28.60013,2%',
      expect.stringMatching(/^Preparos/),
    ])
    expect(wrapper.text()).not.toContain('Congelados')
  })

  it('names one group out of the CMV, counts several, and has no line without them', () => {
    // case 05
    const [cleaning] = GROUPS.outside as [Groups['outside'][number]]
    const three = show({ ...GROUPS, outside: [cleaning, cleaning, cleaning], outside_purchases_value: '6800.00' })

    expect(lines(three).at(-1)).toBe('3 gruposFora do CMV. Só as compras: R$ 6.800——')
    expect(lines(show({ ...GROUPS, outside: [], outside_purchases_value: '0.00' })).at(-1)).toMatch(/^Total/)
  })

  it('warns of a negative CMV, but not in the preparations', () => {
    // case 06
    const notice = 'Contou mais do que deveria haver. Revise a contagem.'

    const negative = lines(show(withRow(3, { cmv: '-400.00', cmv_percent: '-1.1' })))[3]
    expect(negative).toContain(notice)
    expect(negative).toMatch(/−R\$ 400−1,1%$/)
    expect(show(withRow(5, { cmv: '-400.00' })).text()).not.toContain(notice)
  })

  it('leads to every group and item, with the period', () => {
    const link = show().getComponent(RouterLink)
    expect(link.text()).toBe('Ver todos os grupos e insumos ›')
    expect(link.props('to')).toEqual({ name: 'painel-insumos', query: { periodo: 'mes', mes: '2026-11' } })

    expect(show(GROUPS, []).find('a').exists()).toBe(false)
  })
})
