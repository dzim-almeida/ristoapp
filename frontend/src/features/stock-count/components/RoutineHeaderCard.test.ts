import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseProgress } from '@/shared/components'

import { execution, executionDetail, routineDetail } from '../fixtures'
import RoutineHeaderCard from './RoutineHeaderCard.vue'

describe('RoutineHeaderCard', () => {
  it('shows the open execution with its progress', () => {
    // Stock-Count 09 · case 19
    const open = execution()
    const wrapper = mount(RoutineHeaderCard, {
      props: {
        routine: routineDetail({ open_execution: { id: open.id, code: 'CT-0031', status: 'in_progress' } }),
        execution: executionDetail({ progress: { total: 15, counted: 6, pending: 9, excluded: 0 } }),
      },
    })

    expect(wrapper.get('[data-part="code"]').text()).toBe('CT-0031')
    expect(wrapper.get('[data-part="occurrence"]').text()).toContain('Em andamento')
    expect(wrapper.get('[data-part="day"]').text()).toBe('Ter 24/11 · 08:30')
    expect(wrapper.get('[data-part="progress"]').text()).toBe('6 de 15 insumos · 40%')
    const bar = wrapper.getComponent(BaseProgress)
    expect(bar.props('value')).toBe(40)
    expect(bar.props('label')).toBe('Progresso da contagem CT-0031: 6 de 15 insumos · 40%')
  })

  it('shows the configuration of the routine', () => {
    const wrapper = mount(RoutineHeaderCard, { props: { routine: routineDetail(), execution: null } })

    expect(wrapper.get('[data-part="recurrence"]').text()).toBe('Semanal · Ter · 08:30')
    expect(wrapper.get('[data-part="next"]').text()).toBe('Próxima: Ter 01/12')
    expect(wrapper.get('[data-part="responsible"]').text()).toBe('Marcos Silva')
    expect(wrapper.get('[data-part="modality"]').text()).toBe('Cega')
    expect(wrapper.get('[data-part="groups"]').text()).toBe('2 grupos · 30 insumos')
    // Without an open execution the band shows the date to start
    expect(wrapper.find('[data-part="code"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="occurrence"]').text()).toContain('Programada')
  })

  it('hides the band of a paused routine', () => {
    const wrapper = mount(RoutineHeaderCard, { props: { routine: routineDetail({ status: 'paused' }), execution: null } })

    expect(wrapper.find('[data-part="occurrence"]').exists()).toBe(false)
  })
})
