import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { NOVEMBER_CMV, NOVEMBER_PERIODS, OPEN_PERIODS } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Cmv, SelectedPeriod } from '../types'
import LossesBlock from './LossesBlock.vue'

type Losses = NonNullable<Cmv['losses']>
const LOSSES = NOVEMBER_CMV.losses!

function show(losses: Losses = LOSSES, selected: SelectedPeriod = NOVEMBER_PERIODS.selected, routes: string[] = Object.values(ROUTES)) {
  return mount(LossesBlock, { props: { losses, selected }, global: { plugins: [testRouter(routes)] } })
}

describe('LossesBlock', () => {
  it('shows the total and each cause, in the order of the API', () => {
    // case 08
    const wrapper = show()

    expect(wrapper.get('header').text()).toBe('Perdas por causaPerdas registradas no períodoR$ 1.5006 causas')
    expect(wrapper.findAll('[data-part="share"]')).toHaveLength(6)
    expect(wrapper.findAll('li').map((cause) => cause.text())).toEqual([
      'EstragouR$ 520', 'Erro de preparoR$ 340', 'Sem causa informadaR$ 220', 'Queda ou quebraR$ 210', 'OutroR$ 130', 'ContaminaçãoR$ 80',
    ]) // prettier-ignore
    expect(wrapper.text()).toContain('Cores identificam causas, não gravidade.')
  })

  it('writes one cause in the singular', () => {
    expect(show({ total: '520.00', causes: [LOSSES.causes[0]!] }).get('header').text()).toMatch(/1 causa$/)
  })

  it('names an expired item, and a cause it does not know', () => {
    // case 09
    const wrapper = show({ total: '30.00', causes: [{ cause: 'expired', value: '20.00' }, { cause: 'stolen_by_aliens', value: '10.00' }] }) // prettier-ignore

    expect(wrapper.findAll('li').map((cause) => cause.text())).toEqual(['VencidaR$ 20', 'Outra causaR$ 10'])
    expect(wrapper.findAll('[data-part="share"]')[1]!.classes()).toContain('bg-chart-gray')
  })

  it('leads to the losses of the same days', () => {
    // case 10
    const target = (wrapper: ReturnType<typeof show>) => wrapper.getComponent(RouterLink).props('to')

    expect(show().get('a').text()).toBe('Ver perdas em Movimentações ›')
    expect(target(show())).toEqual({
      name: 'movimentacoes', query: { tipo: 'descarte', periodo: 'personalizado', de: '2026-10-26', ate: '2026-12-03' },
    }) // prettier-ignore

    const noCount: SelectedPeriod = { ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null }
    expect(target(show(LOSSES, noCount))).toMatchObject({ query: { de: '2000-01-01', ate: '2026-12-31' } })
    expect(show(LOSSES, NOVEMBER_PERIODS.selected, []).find('a').exists()).toBe(false)
  })

  it('says when there was no loss, without the bar', () => {
    // case 11
    const wrapper = show({ total: '0.00', causes: [] })

    expect(wrapper.text()).toContain('Nenhuma perda registrada no período.')
    expect(wrapper.get('header').text()).toMatch(/R\$ 0$/)
    expect(wrapper.find('[data-part="share-bar"]').exists()).toBe(false)
    expect(wrapper.find('a').exists()).toBe(true)
    expect(wrapper.text()).not.toContain('Cores identificam')
  })
})
