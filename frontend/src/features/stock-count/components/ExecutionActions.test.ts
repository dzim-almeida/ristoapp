import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import type { ExecutionStatus } from '../types'
import ExecutionActions from './ExecutionActions.vue'

const labels = (isAdmin: boolean, status: ExecutionStatus = 'in_progress') =>
  mount(ExecutionActions, { props: { execution: { code: 'CT-0031', status }, isAdmin } })
    .findAll('button')
    .map((button) => button.text())

describe('ExecutionActions', () => {
  it('shows the actions of each role on the screen, and nothing once concluded (pending item 6)', () => {
    // Stock-Count 56 · case 28: only the admin assigns and cancels
    expect(labels(true)).toEqual(['Atribuir contagem', 'Cancelar contagem'])
    expect(labels(false)).toEqual([])
    expect(labels(true, 'completed')).toEqual([])
  })

  it('emits the clicked action', async () => {
    const wrapper = mount(ExecutionActions, { props: { execution: { code: 'CT-0031', status: 'in_progress' }, isAdmin: true } })
    await wrapper.get('[data-part="assign-action"]').trigger('click')
    await wrapper.get('[data-part="cancel-action"]').trigger('click')
    expect(wrapper.emitted('assign')).toHaveLength(1)
    expect(wrapper.emitted('cancel')).toHaveLength(1)
  })
})
