import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CONTEXT_8_CYCLES, CONTEXT_NO_CYCLE } from '../fixtures'

import DashboardHeader from './DashboardHeader.vue'

describe('DashboardHeader', () => {
  it('shows the title, the subtitle, the two pills and the last cycle with 8 cycles', () => {
    // Dashboard 07 §12, case 9 (position from the browser clock: built in local time)
    const context = { ...CONTEXT_8_CYCLES, generated_at: new Date(2026, 11, 7, 9, 40).toISOString() }
    const wrapper = mount(DashboardHeader, { props: { context, status: 'ready' } })

    expect(wrapper.find('h1').text()).toBe('Visão Geral da Empresa')
    expect(wrapper.text()).toContain('Custos, estoque, produção e vendas do restaurante.')
    expect(wrapper.text()).toContain('Posição de 07/12/2026, 09:40')
    expect(wrapper.text()).toContain('Últimos 8 ciclos')
    expect(wrapper.text()).toContain('Último ciclo fechado: 23/11 a 29/11/2026')
  })

  it('with no cycle: "Nenhuma contagem completa" and "Sem ciclo fechado"', () => {
    // Dashboard 07 §12, case 10
    const wrapper = mount(DashboardHeader, { props: { context: CONTEXT_NO_CYCLE, status: 'ready' } })

    expect(wrapper.text()).toContain('Nenhuma contagem completa')
    expect(wrapper.text()).toContain('Sem ciclo fechado')
  })

  it('with one cycle: "Último ciclo"', () => {
    const wrapper = mount(DashboardHeader, { props: { context: { ...CONTEXT_8_CYCLES, cycles: CONTEXT_8_CYCLES.cycles.slice(0, 1) }, status: 'ready' } })

    expect(wrapper.text()).toContain('Último ciclo')
    expect(wrapper.text()).not.toContain('Últimos 1')
  })

  it('while loading: skeletons in the pills, the title always there', () => {
    // Dashboard 07 §12, case 11
    const wrapper = mount(DashboardHeader, { props: { status: 'pending' } })

    expect(wrapper.find('h1').exists()).toBe(true)
    expect(wrapper.text()).not.toContain('Posição de')
  })

  it('with an error on the context: the error line, the title still there', () => {
    const wrapper = mount(DashboardHeader, { props: { status: 'error' } })

    expect(wrapper.find('h1').exists()).toBe(true)
    expect(wrapper.text()).toContain('Não foi possível carregar o último ciclo.')
  })
})
