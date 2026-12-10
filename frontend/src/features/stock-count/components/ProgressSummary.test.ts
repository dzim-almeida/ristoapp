import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseProgress } from '@/shared/components'

import { executionInProgress } from '../test-support/fixtures'
import ProgressSummary from './ProgressSummary.vue'

describe('ProgressSummary', () => {
  it('shows 6 of 15 with the bar, the pending and the excluded only when there are some (E02n, 2A)', () => {
    // Stock-Count 10 · case 22; Stock-Count 32 §10.8
    const execution = executionInProgress()
    const wrapper = mount(ProgressSummary, { props: { progress: execution.progress, groups: execution.groups, lastSavedAt: execution.last_saved_at } })

    expect(wrapper.get('[data-part="counted"]').text()).toBe('6')
    expect(wrapper.get('[data-part="detail"]').text()).toBe('de 15 insumos contados')
    expect(wrapper.get('[data-part="last-saved"]').text()).toBe('Salvo automaticamente às 07:48')
    const bar = wrapper.getComponent(BaseProgress)
    expect(bar.props()).toMatchObject({ value: 6, max: 15, label: 'Progresso da contagem: 6 de 15 insumos' })
    expect(wrapper.findAll('[data-part="counters"] li').map((item) => item.text())).toEqual(['8 pendentes', '1 excluído'])
    expect(wrapper.get('[data-part="shared"]').text()).toBe('1 insumo está em mais de um grupo e conta uma vez no total.')
  })

  it('has two counters only when nothing is excluded, and no label or pot counter (Stock-Count 32 D2A)', () => {
    // Stock-Count 32 §10.8: "Excluídos" só aparece quando excluded > 0; saem "Etiquetas lidas" e "Potes pesados"
    const wrapper = mount(ProgressSummary, { props: { progress: { total: 148, counted: 96, pending: 52, excluded: 0 }, groups: [] } })
    expect(wrapper.get('[data-part="counted"]').text()).toBe('96')
    expect(wrapper.findAll('[data-part="counters"] li').map((item) => item.text())).toEqual(['52 pendentes'])
    expect(wrapper.find('[data-part="labels-read"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="pots-weighed"]').exists()).toBe(false)
  })

  it('offers "Continuar em {categoria}" to the next category still open, and emits it (case 07c)', async () => {
    // Stock-Count 32 §16 · case 07c
    const wrapper = mount(ProgressSummary, { props: { progress: { total: 148, counted: 96, pending: 52, excluded: 0 }, groups: [], nextGroup: 'Laticínios' } })
    const button = wrapper.get('[data-part="continue"]')
    expect(button.text()).toBe('Continuar em Laticínios')
    await button.trigger('click')
    expect(wrapper.emitted('continue')).toHaveLength(1)
  })
})
