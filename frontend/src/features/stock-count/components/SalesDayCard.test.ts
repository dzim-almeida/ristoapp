import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { SALES_DAY } from '../test-support/fixtures'
import SalesDayCard from './SalesDayCard.vue'

let wrapper: VueWrapper | undefined
afterEach(() => wrapper?.unmount())

const text = () => wrapper!.text().replace(/\s+/g, ' ')

describe('SalesDayCard (Stock-Count 61 · case 11)', () => {
  it('shows the confirmed day with "Corrigir"', async () => {
    wrapper = mount(SalesDayCard, { props: { salesDay: { ...SALES_DAY, confirmed: '2026-11-24' } } })
    expect(text()).toContain('Último dia de vendas incluído')
    expect(wrapper.get('[data-part="sales-day-value"]').text()).toBe('Ter 24/11/2026')
    await wrapper.get('button').trigger('click')
    expect(wrapper.get('button').text()).toBe('Corrigir')
    expect(wrapper.emitted('edit')).toHaveLength(1)
  })

  it('asks for the day not confirmed yet', async () => {
    wrapper = mount(SalesDayCard, { props: { salesDay: SALES_DAY } })
    expect(text()).toContain('Dia de vendas não confirmado')
    expect(text()).toContain('O CMV % deste ciclo e do próximo não aparece até você confirmar.')
    expect(wrapper.get('button').text()).toBe('Confirmar dia')
    await wrapper.get('button').trigger('click')
    expect(wrapper.emitted('edit')).toHaveLength(1)
  })
})
