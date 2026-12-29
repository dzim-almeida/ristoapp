import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { executionDetail } from '../test-support/fixtures'
import ExecutionHeaderCard from './ExecutionHeaderCard.vue'

describe('ExecutionHeaderCard', () => {
  it('calls an ad hoc count of every item "Completa"', () => {
    // Stock-Count 37 · case 16
    const wrapper = mount(ExecutionHeaderCard, {
      props: { execution: executionDetail({ origin: 'ad_hoc', scope: 'all', routine: null }), now: new Date('2026-12-14T12:00:00Z') },
    })

    expect(wrapper.text()).toContain('Contagem avulsa')
    expect(wrapper.text()).toContain('Completa')
    expect(wrapper.text()).not.toContain('Todos os insumos')
  })

  it('labels the responsible of the count, since each card shows its own (Stock-Count 58 · case 17)', () => {
    const wrapper = mount(ExecutionHeaderCard, { props: { execution: executionDetail(), now: new Date('2026-12-14T12:00:00Z') } })
    const labels = wrapper.findAll('dt').map((term) => term.text())
    expect(labels).toContain('Responsável da contagem')
    expect(labels).not.toContain('Responsável')
  })
})
