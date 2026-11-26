import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseProgress } from '@/shared/components'

import { executionInProgress } from '../fixtures'
import ProgressSummary from './ProgressSummary.vue'

describe('ProgressSummary', () => {
  it('shows 6 of 15 with 1 excluded, the bar, the counters and the shared items', () => {
    // Stock-Count 10 · case 22
    const execution = executionInProgress()
    const wrapper = mount(ProgressSummary, { props: { progress: execution.progress, groups: execution.groups, lastSavedAt: execution.last_saved_at } })

    expect(wrapper.get('[data-part="counted"]').text()).toBe('6')
    expect(wrapper.get('[data-part="detail"]').text()).toBe('de 15 insumos contados · 1 excluído')
    expect(wrapper.get('[data-part="last-saved"]').text()).toBe('Salvo automaticamente às 07:48')
    const bar = wrapper.getComponent(BaseProgress)
    expect(bar.props()).toMatchObject({ value: 6, max: 15, label: 'Progresso da contagem: 6 de 15 insumos' })
    expect(wrapper.findAll('[data-part="counters"] li').map((item) => item.text())).toEqual(['6 Contados', '8 Pendentes', '1 Excluídos'])
    expect(wrapper.get('[data-part="shared"]').text()).toBe('1 insumo está em mais de um grupo e conta uma vez no total.')
  })
})
